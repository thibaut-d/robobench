"""Stateless HTTP adapters for model-only experiments."""

import math
import os
import tomllib
from pathlib import Path
from time import monotonic
from typing import Literal
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field

from .formats import Obj, Reply, decode, encode
from .streaming import Emit, collect

__all__ = ["Provider", "ProviderError", "Reply", "load"]


class ProviderError(RuntimeError):
    def __init__(self, message: str, *, retryable: bool = False, retry_after: float | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.retry_after = retry_after


class _Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    provider: str = Field(pattern=r"^[a-zA-Z0-9._-]+$")
    protocol: Literal["chat", "messages", "responses", "gemini"]
    model: str = Field(pattern=r"^[a-zA-Z0-9./:_-]+$")
    base_url: str
    key_env: str | None = Field(default=None, pattern=r"^[A-Z][A-Z_0-9]*$")
    max_tokens: int = Field(default=4096, gt=0)
    stream: bool = False
    input_usd_per_million: float | None = Field(default=None, ge=0)
    output_usd_per_million: float | None = Field(default=None, ge=0)


def _headers(protocol: str, key_env: str | None) -> dict[str, str]:
    if not key_env:
        return {}
    key = os.getenv(key_env)
    if not key:
        raise ProviderError(f"Clé absente dans {key_env}")
    if protocol == "messages":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    if protocol == "gemini":
        return {"x-goog-api-key": key}
    return {"Authorization": f"Bearer {key}"}


def _status(response: httpx.Response) -> None:
    if response.is_success:
        return
    code = response.status_code
    delay = response.headers.get("retry-after", "")
    retry_after = None
    if delay.isdecimal() and len(delay) < 10:
        retry_after = float(delay)
    # Never include the request, body or untrusted provider error text.
    raise ProviderError(
        f"HTTP {code}",
        retryable=code in (408, 429, 500, 502, 503, 504, 529),
        retry_after=retry_after,
    )


def _meter(reply: Reply, cfg: Obj) -> None:
    a, b = reply.input_tokens, reply.output_tokens
    for value in (a, b):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError
    i, o = cfg["input_usd_per_million"], cfg["output_usd_per_million"]
    if i is not None and o is not None and a is not None and b is not None:
        reply.cost_usd = (a * i + b * o) / 1_000_000


class Provider:
    def __init__(self, profile: _Profile, *, transport: httpx.BaseTransport | None = None):
        url = httpx.URL(profile.base_url)
        if not url.host or url.userinfo or url.query or url.fragment:
            raise ProviderError("URL invalide")
        local = url.host in ("127.0.0.1", "::1") and profile.key_env is None
        if url.scheme != "https" and not (local and url.scheme == "http"):
            raise ProviderError("HTTPS requis hors connexion locale sans clé")
        self._settings = profile.model_dump(exclude={"base_url", "key_env"}) | {"local": local}
        self._url = str(url).rstrip("/")
        self._key_env = profile.key_env
        self._transport = transport

    @property
    def settings(self) -> Obj:
        return self._settings.copy()

    def metadata(self) -> Obj:
        """Check model visibility via GET only, without inference."""
        cfg = self.settings
        model: str = cfg["model"]
        path = "/models"
        listing = cfg["protocol"] == "chat" and cfg["provider"] != "mistral"
        if not listing:
            path += "/" + quote(model, safe="")
        try:
            with httpx.Client(
                timeout=10, transport=self._transport, trust_env=False, follow_redirects=False
            ) as client:
                response = client.get(
                    self._url + path, headers=_headers(cfg["protocol"], self._key_env)
                )
                _status(response)
                data = response.json()
            if listing:
                data = next((row for row in data["data"] if row.get("id") == model), None)
                if data is None:
                    raise ProviderError("Identifiant absent de la liste de modèles reçue")
            resolved = data.get("id") or data["name"]
            return {
                "model": model,
                "resolved": resolved,
                "capabilities": data.get("capabilities"),
                "methods": data.get("supportedGenerationMethods"),
            }
        except (ValueError, KeyError, TypeError, AttributeError, httpx.HTTPError):
            raise ProviderError("Catalogue inaccessible ou réponse mal formée") from None

    def complete(
        self,
        messages: list[Obj],
        tools: list[Obj],
        *,
        timeout: float = 60,
        on_text: Emit | None = None,
    ) -> Reply:
        cfg = self.settings
        if on_text:
            cfg["stream"] = True
        if timeout <= 0 or not math.isfinite(timeout):
            raise ProviderError("Délai invalide")
        protocol = cfg["protocol"]
        deadline = monotonic() + timeout
        try:
            path, body = encode(cfg, messages, tools)
            headers = _headers(protocol, self._key_env)
            with (
                httpx.Client(
                    timeout=timeout,
                    transport=self._transport,
                    trust_env=False,
                    follow_redirects=False,
                ) as client,
                client.stream(
                    "POST", f"{self._url}/{path}", json=body, headers=headers
                ) as response,
            ):
                _status(response)
                if cfg["stream"]:
                    data = collect(
                        protocol, response.iter_lines(), deadline, on_text or (lambda _: None)
                    )
                else:
                    response.read()
                    data = response.json()
                if monotonic() > deadline:
                    raise TimeoutError
            reply = decode(protocol, data)
            _meter(reply, cfg)
            return reply
        except (httpx.TimeoutException, TimeoutError):
            raise ProviderError("Délai API dépassé", retryable=True) from None
        except httpx.TransportError:
            raise ProviderError("Erreur réseau API", retryable=True) from None
        except (ValueError, TypeError, KeyError, AttributeError, IndexError, httpx.HTTPError):
            raise ProviderError("Format API invalide ou génération incomplète") from None


def load(path: Path, name: str, *, transport: httpx.BaseTransport | None = None) -> Provider:
    try:
        with path.open("rb") as file:
            table = tomllib.load(file)[name]
        return Provider(_Profile.model_validate(table), transport=transport)
    except (ValueError, KeyError, httpx.InvalidURL):
        raise ProviderError("Profil de modèle inconnu ou invalide") from None
