"""Protocol tests with a deliberate software double. No simulator claims."""

import asyncio
import base64
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

from robobench.api import Robot, catalog, validate
from robobench.ipc import Client, Engine, RobotError, Server

PIXEL = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class Double:
    def __init__(self):
        self.started = threading.Event()
        self.stopped = threading.Event()

    def step(self):
        time.sleep(0.001)

    def execute(self, name, args, cancelled):
        if name == "observe":
            return {"image": PIXEL, "width": 1, "height": 1}
        if name == "stop":
            assert not cancelled()
            self.stopped.set()
        if name == "rotate":
            self.started.set()
            while not cancelled():
                self.step()
        if name == "open_gripper":
            raise ValueError("/World/Secret")
        return {"ok": True}


@pytest.fixture
def live():
    backend = Double()
    engine = Engine(backend, "B", "unit")
    end = threading.Event()

    def loop():
        while not end.is_set():
            engine.tick()

    with Server(engine, 0) as server:
        server.start()
        th = threading.Thread(target=loop, daemon=True)
        th.start()
        try:
            yield backend, server.server_address[1]
        finally:
            end.set()
            th.join(2)
            server.shutdown()


def test_access(live):
    _, port = live
    with pytest.raises(RobotError, match="DENIED"):
        Client(port, "wrong").call("get_robot_state", {})
    robot = Robot(Client(port, "unit"))
    with pytest.raises(RobotError, match="INVALID"):
        robot.get_lidar()
    with pytest.raises(RobotError, match="CONTROL_FAILED: ValueError") as e:
        robot.open_gripper()
    assert "Secret" not in str(e.value)
    assert robot.get_depth_at_pixel("mast", 2, 3)["ok"]


def test_emergency_stop(live):
    backend, port = live
    robot = Robot(Client(port, "unit", 2))
    with ThreadPoolExecutor() as pool:
        future = pool.submit(robot.rotate, 0.4)
        assert backend.started.wait(1)
        with pytest.raises(RobotError, match="BUSY"):
            robot.move_forward(0.1)
        robot.stop()
        with pytest.raises(RobotError, match="CANCELLED"):
            future.result()
        assert backend.stopped.is_set()


def test_timeout_stops_motion(live, monkeypatch):
    backend, port = live
    # Expire the deadline only after rotation starts. A slow TCP handshake can
    # otherwise expire a real 100 ms request before the engine sees it.
    clock = SimpleNamespace(monotonic=lambda: 1.0 if backend.started.is_set() else 0.0)
    monkeypatch.setattr("robobench.ipc.time", clock)
    with pytest.raises(RobotError, match="CANCELLED"):
        Robot(Client(port, "unit", 0.5)).rotate(0.4)
    assert backend.started.is_set()
    assert backend.stopped.wait(1)


def test_expired_request_never_starts(live):
    backend, port = live
    with pytest.raises(RobotError, match="TIMEOUT"):
        Robot(Client(port, "unit", 0.0)).rotate(0.4)
    assert not backend.started.is_set()


def test_mcp_stdio(live):
    _, port = live

    async def verify():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "robobench.cli", "mcp", "--level", "B", "--port", str(port)],
            env={"ROBOBENCH_TOKEN": "unit"},
        )
        async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
            await session.initialize()
            assert [x.name for x in (await session.list_tools()).tools] == [
                t["name"] for t in catalog("B")
            ]
            result = await session.call_tool("observe", {"camera": "mast"})
            assert not result.isError and result.structuredContent == {"width": 1, "height": 1}
            image = result.content[1]
            assert isinstance(image, types.ImageContent) and image.mimeType == "image/png"
            assert base64.b64decode(image.data).startswith(b"\x89PNG")
            error = await session.call_tool("observe", {"camera": "truth"})
            assert error.isError and "error" in error.structuredContent

    asyncio.run(verify())


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("observe", {"camera": "world"}),
        ("get_lidar", {"id": "red1"}),
        ("get_depth_at_pixel", {"camera": "mast", "u": True, "v": 0}),
        ("move_arm", dict(x=0.1, y=0.2, z=0.6, orientation=[1, 1, 1, 1], frame="robot")),
        ("move_forward", {"distance": float("nan")}),
        ("move_backward", {"distance": -1}),
        ("rotate", {"angle": float("inf")}),
        ("snapshot", {}),
    ],
)
def test_bad_calls(name, args):
    with pytest.raises(ValueError):
        validate(name, args, "C")


def test_level_catalog():
    tools = [{t["name"] for t in catalog(level)} for level in "ABC"]
    assert tools[1] - tools[0] == {"get_depth_at_pixel"}
    assert tools[2] - tools[1] == {"get_point_in_robot_frame", "get_lidar"}
    assert all(callable(getattr(Robot, name)) for name in tools[-1])
