"""Aggregate SSE into the same documents as non-streamed answers."""

import json
from collections.abc import Callable, Iterable, Iterator
from time import monotonic

from .formats import Obj

type Emit = Callable[[str], None]


def _events(lines: Iterable[str], deadline: float) -> Iterator[Obj]:
    pending: list[str] = []
    for line in lines:
        if monotonic() > deadline:
            raise TimeoutError
        if line.startswith("data:"):
            pending.append(line[5:].lstrip())
        elif not line and pending:
            data = "\n".join(pending)
            if data == "[DONE]":
                return
            event = json.loads(data)
            if "error" in event:
                raise ValueError
            yield event
            pending.clear()


def _chat(events: Iterator[Obj], emit: Emit) -> Obj:
    document: Obj = {}
    calls: dict[int, Obj] = {}
    text = ""
    stop = None
    for event in events:
        if event.get("usage"):
            document["usage"] = event["usage"]
        if not event.get("choices"):
            continue
        choice = event["choices"][0]
        stop = choice.get("finish_reason") or stop
        delta = choice.get("delta") or {}
        content = delta.get("content") or ""
        if isinstance(content, list):
            content = "".join(p["text"] for p in content if p["type"] == "text")
        if content:
            text += content
            emit(content)
        for t in delta.get("tool_calls") or []:
            call = calls.setdefault(t.get("index", 0), {"function": {"name": "", "arguments": ""}})
            if t.get("id"):
                call["id"] = t["id"]
            for field in ("name", "arguments"):
                call["function"][field] += (t.get("function") or {}).get(field) or ""
    msg = {"content": text, "tool_calls": [calls[i] for i in sorted(calls)]}
    document["choices"] = [{"finish_reason": stop, "message": msg}]
    return document


def _messages(events: Iterator[Obj], emit: Emit) -> Obj:
    doc: Obj = {}
    fragments: dict[int, str] = {}
    for event in events:
        kind = event["type"]
        i = event.get("index", 0)
        if kind == "message_start":
            doc = event["message"]
        elif kind == "content_block_start":
            doc["content"].append(event["content_block"])
        elif kind == "content_block_delta":
            delta = event["delta"]
            if delta["type"] == "input_json_delta":
                fragments[i] = fragments.get(i, "") + delta["partial_json"]
            else:
                for key in ("text", "thinking", "signature"):
                    if key in delta:
                        block = doc["content"][i]
                        block[key] = block.get(key, "") + delta[key]
                        if key == "text":
                            emit(delta[key])
        elif kind == "content_block_stop" and fragments.get(i):
            doc["content"][i]["input"] = json.loads(fragments[i])
        elif kind == "message_delta":
            doc.update(event["delta"])
            doc["usage"].update(event.get("usage", {}))
        elif kind == "message_stop":
            return doc
    raise ValueError


def _gemini(events: Iterator[Obj], emit: Emit) -> Obj:
    doc: Obj = {}
    parts: list[Obj] = []
    candidate: Obj = {}
    for event in events:
        if "usageMetadata" in event:
            doc["usageMetadata"] = event["usageMetadata"]
        for item in event.get("candidates", []):
            if "finishReason" in item:
                candidate["finishReason"] = item["finishReason"]
            for part in item.get("content", {}).get("parts", []):
                parts.append(part)
                if "text" in part and not part.get("thought"):
                    emit(part["text"])
    candidate["content"] = {"parts": parts}
    doc["candidates"] = [candidate]
    return doc


def collect(protocol: str, lines: Iterable[str], deadline: float, emit: Emit) -> Obj:
    events = _events(lines, deadline)
    if protocol == "messages":
        return _messages(events, emit)
    if protocol == "chat":
        return _chat(events, emit)
    if protocol == "gemini":
        return _gemini(events, emit)
    for event in events:
        if event["type"] == "response.output_text.delta":
            emit(event["delta"])
        if event["type"] == "response.completed":
            response: Obj = event["response"]
            return response
    raise ValueError
