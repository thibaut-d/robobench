"""Wire examples only. All requests terminate at httpx.MockTransport."""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from robobench.api import catalog
from robobench.providers import ProviderError, load

type Data = dict[str, Any]
CONFIG = Path(__file__).resolve().parents[1] / "config/models.toml"
TASK: list[Data] = [
    {"role": "system", "content": "Agent"},
    {"role": "user", "content": "Inspecter", "image": "cG5n"},
]
CALL = {"name": "observe", "arguments": {"camera": "mast"}, "id": "abc123xyz"}
FUNC = {"name": "observe", "arguments": json.dumps(CALL["arguments"])}
USAGE = {"input_tokens": 11, "output_tokens": 5}
CHAT = {
    "choices": [
        {
            "finish_reason": "tool_calls",
            "message": {"tool_calls": [{"id": CALL["id"], "function": FUNC}]},
        }
    ]
}
RESPONSES = {
    "status": "completed",
    "output": [
        {"type": "reasoning", "encrypted_content": "opaque"},
        {"type": "function_call", "call_id": CALL["id"], **FUNC},
    ],
    "usage": USAGE,
}
MESSAGES = {
    "stop_reason": "tool_use",
    "content": [
        {"type": "tool_use", "id": CALL["id"], "name": CALL["name"], "input": CALL["arguments"]}
    ],
    "usage": USAGE,
}
GEMINI = {
    "candidates": [
        {
            "content": {
                "parts": [
                    {
                        "thoughtSignature": "opaque",
                        "functionCall": {
                            "name": "observe",
                            "args": CALL["arguments"],
                            "id": CALL["id"],
                        },
                    }
                ]
            },
            "finishReason": "STOP",
        }
    ],
    "usageMetadata": {"promptTokenCount": 11, "candidatesTokenCount": 3, "thoughtsTokenCount": 2},
}


@pytest.fixture(autouse=True)
def fake_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY"]:
        monkeypatch.setenv(key, "fake-test-key")


@pytest.mark.parametrize(
    ("name", "path", "response"),
    [
        ("local", "/chat/completions", CHAT),
        ("mistral", "/chat/completions", CHAT),
        ("nano", "/chat/completions", CHAT),
        ("flash", "/chat/completions", CHAT),
        ("claude", "/messages", MESSAGES),
        ("gemini", ":generateContent", GEMINI),
        ("astra", "/responses", RESPONSES),
        ("astra62", "/responses", RESPONSES),
        ("sol", "/responses", RESPONSES),
    ],
)
def test_multimodal_interop(name: str, path: str, response: Data) -> None:
    queries: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path.endswith(path)
        assert ("fake-test-key" in " ".join(req.headers.values())) == (name != "local")
        queries.append(req.content.decode("utf8"))
        return httpx.Response(200, json=response)

    provider = load(CONFIG, name, transport=httpx.MockTransport(handler))
    assert "fake-test-key" not in repr(provider.settings)
    assert provider.settings["local"] == (name == "local")
    reply = provider.complete(TASK, catalog("A"))
    assert reply.calls == [CALL]
    assert reply.cost_usd is None
    if response is CHAT:
        assert reply.input_tokens is reply.output_tokens is None
    else:
        assert (reply.input_tokens, reply.output_tokens) == (11, 5)
    history = TASK + [
        {"role": "assistant", "content": reply.text, "calls": reply.calls, "replay": reply.replay},
        {
            "role": "tool",
            "name": "observe",
            "call_id": CALL["id"],
            "content": "ok",
            "image": "bmV4dA==",
        },
    ]
    provider.complete(history, catalog("A"))
    assert "cG5n" in queries[0] and "observe" in queries[0]
    assert "bmV4dA==" in queries[1] and queries[1].count("abc123xyz") == (
        3 if response is CHAT else 2
    )
    if response is GEMINI or response is RESPONSES:
        assert "opaque" in queries[1]


def test_retry_after_no_secret_leak() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"retry-after": "5"}, text="sensitive data")

    provider = load(CONFIG, "sol", transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderError) as error:
        provider.complete(TASK, [])
    assert str(error.value) == "HTTP 429"
    assert error.value.retryable and error.value.retry_after == 5


def test_pricing(tmp_path: Path) -> None:
    path = tmp_path / "test.toml"
    path.write_text(
        '[sample]\nprovider="example"\nprotocol="chat"\nmodel="demo"\n'
        'base_url="https://example.invalid/v1"\n'
        "input_usd_per_million=2.0\noutput_usd_per_million=10.0\n"
    )
    data = CHAT | {"usage": {"prompt_tokens": 500, "completion_tokens": 1000}}
    provider = load(
        path, "sample", transport=httpx.MockTransport(lambda req: httpx.Response(200, json=data))
    )
    assert provider.complete(TASK, []).cost_usd == pytest.approx(0.011)


@pytest.mark.parametrize(
    ("profile", "events"),
    [
        (
            "local",
            [
                {"choices": [{"delta": {"content": "yes"}}]},
                {
                    "choices": [
                        {
                            "delta": {
                                "tool_calls": [
                                    {
                                        "index": 0,
                                        "id": "abc123xyz",
                                        "function": {"name": "observe", "arguments": '{"camera":'},
                                    }
                                ]
                            }
                        }
                    ]
                },
                {
                    "choices": [
                        {
                            "delta": {
                                "tool_calls": [{"index": 0, "function": {"arguments": '"mast"}'}}]
                            },
                            "finish_reason": "tool_calls",
                        }
                    ]
                },
                {"choices": [], "usage": {"prompt_tokens": 11, "completion_tokens": 5}},
            ],
        ),
        (
            "astra",
            [
                {"type": "response.output_text.delta", "delta": "yes"},
                {"type": "response.completed", "response": RESPONSES},
            ],
        ),
        (
            "gemini",
            [
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [{"thought": True, "text": "private"}, {"text": "yes"}]
                            }
                        }
                    ]
                },
                GEMINI,
            ],
        ),
        (
            "claude",
            [
                {
                    "type": "message_start",
                    "message": {"content": [], "usage": {"input_tokens": 11}},
                },
                {
                    "type": "content_block_start",
                    "index": 0,
                    "content_block": {"type": "text", "text": ""},
                },
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": "yes"},
                },
                {"type": "content_block_stop", "index": 0},
                {
                    "type": "content_block_start",
                    "index": 1,
                    "content_block": {
                        "type": "tool_use",
                        "id": CALL["id"],
                        "name": "observe",
                        "input": {},
                    },
                },
                {
                    "type": "content_block_delta",
                    "index": 1,
                    "delta": {"type": "input_json_delta", "partial_json": FUNC["arguments"]},
                },
                {"type": "content_block_stop", "index": 1},
                {
                    "type": "message_delta",
                    "delta": {"stop_reason": "tool_use"},
                    "usage": {"output_tokens": 5},
                },
                {"type": "message_stop"},
            ],
        ),
    ],
)
def test_stream(profile: str, events: list[Data]) -> None:
    sse = "".join("data: " + json.dumps(event) + "\n\n" for event in events)
    provider = load(
        CONFIG, profile, transport=httpx.MockTransport(lambda req: httpx.Response(200, text=sse))
    )
    output: list[str] = []
    reply = provider.complete(TASK, catalog("A"), on_text=output.append)
    assert output == ["yes"]
    assert reply.calls == [CALL]
    assert (reply.input_tokens, reply.output_tokens) == (11, 5)


def test_partial_stream_rejected() -> None:
    def broken(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"ok"}}]}\n\n')

    with pytest.raises(ProviderError):
        load(CONFIG, "local", transport=httpx.MockTransport(broken)).complete(
            TASK, [], on_text=print
        )


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1.example.org",
        "http://example.org",
        "https://example.org?token=forbidden",
        "https://user:forbidden@example.org",
    ],
)
def test_refuse_unsafe_profiles(tmp_path: Path, url: str) -> None:
    path = tmp_path / "profiles.toml"
    path.write_text(f'[test]\nmodel="test"\nprovider="sample"\nprotocol="chat"\nbase_url="{url}"')
    with pytest.raises(ProviderError) as error:
        load(path, "test")
    assert "forbidden" not in str(error.value)


@pytest.mark.parametrize(
    ("name", "path", "response"),
    [
        ("local", "/v1/models", {"data": [{"id": "local-vision"}]}),
        ("claude", "/v1/models/claude-sonnet-5-5", {"id": "claude-sonnet-5-5"}),
        ("astra", "/v1/models/gpt-6.3-astra", {"id": "gpt-6.3-astra"}),
        ("mistral", "/v1/models/mistral-large-4-0", {"id": "mistral-large-4-0"}),
        ("gemini", "/v1beta/models/gemini-3.8-flash", {"name": "models/gemini-3.8-flash"}),
    ],
)
def test_model_metadata(name: str, path: str, response: Data) -> None:
    def get_only(req: httpx.Request) -> httpx.Response:
        assert req.method == "GET" and not req.content
        assert req.url.path == path
        return httpx.Response(200, json=response)

    metadata = load(CONFIG, name, transport=httpx.MockTransport(get_only)).metadata()
    assert metadata["model"] in metadata["resolved"]
    assert metadata["capabilities"] is None


@pytest.mark.parametrize("arguments", ['{"distance": NaN}', "null", "[]", '{"x":1e999}'])
def test_non_object_and_nonfinite_arguments_rejected(arguments: str) -> None:
    data = {
        "status": "completed",
        "output": [
            {
                "type": "function_call",
                "call_id": "c",
                "name": "move_forward",
                "arguments": arguments,
            }
        ],
    }
    provider = load(
        CONFIG, "sol", transport=httpx.MockTransport(lambda req: httpx.Response(200, json=data))
    )
    with pytest.raises(ProviderError):
        provider.complete(TASK, catalog("A"))


def test_missing_key_blocks_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY")
    provider = load(
        CONFIG, "astra", transport=httpx.MockTransport(lambda req: pytest.fail("Unexpected HTTP"))
    )
    with pytest.raises(ProviderError, match="OPENAI_API_KEY"):
        provider.complete(TASK, catalog("A"))
