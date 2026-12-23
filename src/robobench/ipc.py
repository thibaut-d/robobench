"""One JSON line per connection. Only Engine.tick touches the simulation."""

import hmac
import json
import math
import os
import socket
import socketserver
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from .api import Data, Level, validate

PORT = 48561
HOST = "127.0.0.1"
PUBLIC_ERRORS = {
    "Limite articulaire",
    "Base fixe",
    "Replier le bras avant déplacement",
    "Déplacement incomplet",
    "Base en mouvement",
    "Cible hors portée",
    "Écart de suivi excessif",
    "Cible non atteinte",
    "Posture non atteinte",
    "Contact inattendu, mouvement interrompu",
    "Inclinaison excessive",
    "Marge de stabilité statique insuffisante",
    "Caméra en préchauffage",
    "Pixel hors image",
    "Observer cette caméra avant de lire la profondeur",
    "Pas de mesure à ce pixel",
}


class Backend(Protocol):
    def execute(self, name: str, args: Data, cancelled: Callable[[], bool]) -> Data: ...
    def step(self) -> None: ...


class RobotError(RuntimeError):
    pass


def encode(payload: Data) -> bytes:
    return json.dumps(payload, allow_nan=False, separators=(",", ":")).encode() + b"\n"


class Client:
    def __init__(self, port: int = PORT, token: str | None = None, timeout: float = 45):
        self.port = port
        self.token = os.getenv("ROBOBENCH_TOKEN", "") if token is None else token
        self.timeout = timeout

    def call(self, name: str, args: Data) -> Data:
        request = dict(
            id=uuid.uuid4().hex,
            name=name,
            args=args,
            token=self.token,
            deadline=time.monotonic() + self.timeout,
        )
        try:
            with socket.create_connection((HOST, self.port), timeout=self.timeout + 1) as sock:
                sock.sendall(encode(request))
                with sock.makefile("rb") as stream:
                    response = json.loads(stream.readline(16 * 1024 * 1024))
        except (OSError, ValueError) as exc:
            raise RobotError("IPC_UNAVAILABLE") from exc
        if not isinstance(response, dict) or response.get("id") != request["id"]:
            raise RobotError("IPC_INVALID_RESPONSE")
        if "error" in response:
            raise RobotError(response["error"])
        if not isinstance(response.get("result"), dict):
            raise RobotError("IPC_INVALID_RESPONSE")
        return dict(response["result"])


@dataclass
class Job:
    name: str
    args: Data
    deadline: float
    cancel: threading.Event = field(default_factory=threading.Event)
    done: threading.Event = field(default_factory=threading.Event)
    response: Data = field(default_factory=dict)

    def cancelled(self) -> bool:
        return self.cancel.is_set() or time.monotonic() >= self.deadline


class Engine:
    def __init__(
        self,
        backend: Backend,
        level: Level,
        token: str,
        record: Callable[[str, Data, Data], None] | None = None,
        validator: Callable[[str, Data, Level], None] = validate,
    ):
        self.backend = backend
        self.level = level
        self.token = token
        self.record = record
        self.validator = validator
        self.lock = threading.Lock()
        self.active: Job | None = None
        self.stop: Job | None = None

    def submit(self, req: Data) -> Data:
        if not hmac.compare_digest(str(req.get("token", "")).encode(), self.token.encode()):
            return {"error": "DENIED"}
        name, args = req["name"], req["args"]
        try:
            self.validator(name, args, self.level)
        except ValueError as exc:
            return {"error": f"INVALID: {exc}"}
        deadline = float(req["deadline"])
        if not math.isfinite(deadline) or deadline <= time.monotonic():
            return {"error": "TIMEOUT"}
        job = Job(name, args, min(deadline, time.monotonic() + 90))
        with self.lock:
            if name == "stop":
                if self.active:
                    self.active.cancel.set()
                if self.stop:
                    job = self.stop
                else:
                    self.stop = job
            elif self.active or self.stop:
                return {"error": "BUSY"}
            else:
                self.active = job
        if not job.done.wait(max(0, job.deadline - time.monotonic())):
            job.cancel.set()
            return {"error": "TIMEOUT"}
        return job.response

    def tick(self) -> None:
        with self.lock:
            job = self.active or self.stop
        if job is None:
            self.backend.step()
            return
        try:
            if job.name != "stop" and job.cancelled():
                job.response = {"error": "CANCELLED"}
            else:
                data = self.backend.execute(
                    job.name, job.args, job.cancelled if job.name != "stop" else lambda: False
                )
                job.response = {"result": data}
                encode(job.response)
        except Exception as exc:
            # Never forward a traceback, prim path or backend state.
            detail = str(exc) if str(exc) in PUBLIC_ERRORS else type(exc).__name__
            job.response = {"error": "CONTROL_FAILED: " + detail}
        if job.cancelled() and job.name != "stop":
            job.response = {"error": "CANCELLED"}
        try:
            if "error" in job.response and job.name != "stop":
                self.backend.execute("stop", {}, lambda: False)
            if self.record:
                self.record(job.name, job.args, job.response)
        except Exception:
            job.response = {"error": "ENGINE_FAULT"}
            raise
        finally:
            with self.lock:
                if job is self.active:
                    self.active = None
                else:
                    self.stop = None
                job.done.set()


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"

    def __init__(self, engine: Engine, port: int = PORT):
        class Handler(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                self.connection.settimeout(5)
                try:
                    line = self.rfile.readline(32769)
                    if len(line) > 32768 or not line.endswith(b"\n"):
                        return
                    req = json.loads(line)
                    ident = req["id"]
                    response = engine.submit(req)
                    self.wfile.write(encode({"id": ident, **response}))
                except (
                    ValueError,
                    TypeError,
                    KeyError,
                    AttributeError,
                    OverflowError,
                    RecursionError,
                ):
                    self.wfile.write(encode({"error": "BAD_REQUEST"}))
                except OSError:
                    return

        super().__init__((HOST, port), Handler)

    def start(self) -> None:
        threading.Thread(
            target=self.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        ).start()
