"""Translation at the provider boundary. Never dispatch tools here."""

import json
from dataclasses import dataclass, field
from typing import Any

type Obj = dict[str, Any]


@dataclass
class Reply:
    text: str
    calls: list[Obj] = field(default_factory=list)
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    # Provider-native blocks can contain opaque signatures. Memory only.
    replay: Any = field(default=None, repr=False)


def _chat(messages: list[Obj], mistral: bool) -> list[Obj]:
    result: list[Obj] = []
    pending: list[Obj] = []
    for msg in messages:
        role = msg["role"]
        entry: Obj = {"role": role, "content": msg["content"]}
        if msg.get("calls"):
            entry["tool_calls"] = [
                {
                    "id": c["id"],
                    "type": "function",
                    "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])},
                }
                for c in msg["calls"]
            ]
        if role == "tool":
            entry.update(tool_call_id=msg["call_id"], name=msg["name"])
        elif pending:
            result.extend(pending)
            pending.clear()
        if image := msg.get("image"):
            url = "data:image/png;base64," + image
            part = {"type": "image_url", "image_url": url if mistral else {"url": url}}
            if role == "tool":
                # All parallel tool results must precede the next user message.
                pending.append(
                    {"role": "user", "content": [{"type": "text", "text": msg["call_id"]}, part]}
                )
            else:
                entry["content"] = [{"type": "text", "text": msg["content"]}, part]
        result.append(entry)
    return result + pending


def _responses(messages: list[Obj]) -> list[Obj]:
    items: list[Obj] = []
    for msg in messages:
        role, text = msg["role"], msg["content"]
        if role == "assistant":
            if msg.get("replay"):
                items.extend(msg["replay"])
                continue
            if text:
                items.append({"role": "assistant", "content": text})
            for c in msg.get("calls", []):
                items.append(
                    {
                        "type": "function_call",
                        "call_id": c["id"],
                        "name": c["name"],
                        "arguments": json.dumps(c["arguments"]),
                    }
                )
            continue
        parts: list[Obj] = [{"type": "input_text", "text": text}]
        if image := msg.get("image"):
            parts.append({"type": "input_image", "image_url": "data:image/png;base64," + image})
        if role == "tool":
            items.append(
                {"type": "function_call_output", "call_id": msg["call_id"], "output": parts}
            )
        else:
            items.append({"role": "developer" if role == "system" else role, "content": parts})
    return items


def _blocks(messages: list[Obj], google: bool) -> list[Obj]:
    """Anthropic and Gemini both group adjacent tool results in a single turn."""
    result: list[Obj] = []
    key = "parts" if google else "content"
    for msg in messages:
        role = msg["role"]
        if role == "system":
            continue
        parts: list[Obj] = []
        if msg["content"]:
            parts.append(
                {"text": msg["content"]} if google else {"type": "text", "text": msg["content"]}
            )
        if image := msg.get("image"):
            parts.append(
                {"inlineData": {"mimeType": "image/png", "data": image}}
                if google
                else {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/png", "data": image},
                }
            )
        if role == "tool":
            role = "user"
            if google:
                response: Obj = {"name": msg["name"], "response": {"output": msg["content"]}}
                if msg.get("call_id") and not msg["call_id"].startswith("generated-"):
                    response["id"] = msg["call_id"]
                if image:
                    response["parts"] = [parts[-1]]
                parts = [{"functionResponse": response}]
            else:
                parts = [{"type": "tool_result", "tool_use_id": msg["call_id"], "content": parts}]
        elif role == "assistant":
            role = "model" if google else "assistant"
            for c in msg.get("calls", []):
                parts.append(
                    {"functionCall": {"name": c["name"], "args": c["arguments"]}}
                    if google
                    else {
                        "type": "tool_use",
                        "id": c["id"],
                        "name": c["name"],
                        "input": c["arguments"],
                    }
                )
            parts = msg.get("replay") or parts
        if result and result[-1]["role"] == role:
            result[-1][key].extend(parts)
        else:
            result.append({"role": role, key: list(parts)})
    return result


def encode(cfg: Obj, messages: list[Obj], tools: list[Obj]) -> tuple[str, Obj]:
    protocol = cfg["protocol"]
    model = cfg["model"]
    cap = cfg["max_tokens"]
    body: Obj = {"model": model, "stream": cfg["stream"]}
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    if protocol == "gemini":
        op = "streamGenerateContent?alt=sse" if cfg["stream"] else "generateContent"
        decl = [
            {
                "name": t["name"],
                "description": t["description"],
                "parametersJsonSchema": t["parameters"],
            }
            for t in tools
        ]
        return f"models/{model}:{op}", {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": _blocks(messages, True),
            "generationConfig": {"maxOutputTokens": cap},
            "tools": [{"functionDeclarations": decl}] if decl else [],
        }
    if protocol == "messages":
        body.update(
            system=system,
            messages=_blocks(messages, False),
            max_tokens=cap,
            tools=[
                {
                    "name": t["name"],
                    "description": t["description"],
                    "input_schema": t["parameters"],
                }
                for t in tools
            ],
        )
        return "messages", body
    if protocol == "responses":
        body.update(
            input=_responses(messages),
            max_output_tokens=cap,
            store=False,
            include=["reasoning.encrypted_content"],
            parallel_tool_calls=False,
            tools=[{"type": "function", **t, "strict": False} for t in tools],
        )
        return "responses", body
    mistral = cfg["provider"] == "mistral"
    body.update(
        messages=_chat(messages, mistral),
        max_tokens=cap,
        tools=[{"type": "function", "function": t} for t in tools],
    )
    if cfg["stream"] and not mistral:
        body["stream_options"] = {"include_usage": True}
    return "chat/completions", body


def _call(identifier: str, name: str, args: Any) -> Obj:
    if isinstance(args, str):
        args = json.loads(args)
    if not isinstance(args, dict) or not isinstance(identifier, str) or not isinstance(name, str):
        raise ValueError
    if not identifier or not name:
        raise ValueError
    # Keep non-finite numbers out of the action log, including nested answer payloads.
    json.dumps(args, allow_nan=False)
    return {"id": identifier, "name": name, "arguments": args}


def decode(protocol: str, data: Obj) -> Reply:
    usage = data.get("usage") or {}
    reply = Reply(
        "", input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens")
    )
    if protocol == "responses":
        if data["status"] != "completed":
            raise ValueError
        reply.replay = data["output"]
        for item in data["output"]:
            if item["type"] == "function_call":
                reply.calls.append(_call(item["call_id"], item["name"], item["arguments"]))
            if item["type"] == "message":
                reply.text += "".join(p.get("text", "") for p in item["content"])
    elif protocol == "messages":
        if data["stop_reason"] not in ("end_turn", "tool_use", "stop_sequence"):
            raise ValueError
        reply.replay = data["content"]
        for block in data["content"]:
            if block["type"] == "tool_use":
                reply.calls.append(_call(block["id"], block["name"], block["input"]))
            if block["type"] == "text":
                reply.text += block["text"]
    elif protocol == "gemini":
        candidate = data["candidates"][0]
        if candidate["finishReason"] != "STOP":
            raise ValueError
        reply.replay = candidate["content"]["parts"]
        for i, part in enumerate(reply.replay):
            if call := part.get("functionCall"):
                reply.calls.append(
                    _call(call.get("id") or f"generated-{i}", call["name"], call.get("args", {}))
                )
            if not part.get("thought"):
                reply.text += part.get("text", "")
        counts = data.get("usageMetadata", {})
        reply.input_tokens = counts.get("promptTokenCount")
        if "candidatesTokenCount" in counts:
            reply.output_tokens = counts["candidatesTokenCount"] + counts.get(
                "thoughtsTokenCount", 0
            )
    else:
        choice = data["choices"][0]
        if choice["finish_reason"] not in ("stop", "tool_calls"):
            raise ValueError
        msg = choice["message"]
        content = msg.get("content") or ""
        reply.text = (
            content
            if isinstance(content, str)
            else "".join(p.get("text", "") for p in content if p["type"] == "text")
        )
        for tool in msg.get("tool_calls") or []:
            f = tool["function"]
            reply.calls.append(_call(tool["id"], f["name"], f["arguments"]))
        reply.input_tokens, reply.output_tokens = (
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
        )
    if not reply.text and not reply.calls:
        raise ValueError
    if len({c["id"] for c in reply.calls}) != len(reply.calls):
        raise ValueError
    return reply
