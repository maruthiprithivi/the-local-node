"""Shared model client for every lab.

Two modes, same interface:
  --mock   offline. A scripted stand-in model replies with fixed tool calls and
           answers, so every lab runs with no API key and no network.
  live     a real OpenAI-compatible API. Set OPENAI_API_KEY (and optionally
           OPENAI_BASE_URL and MODEL) and run without --mock.
"""
import json
import os
import sys
from dataclasses import dataclass, field


def mock_enabled() -> bool:
    return "--mock" in sys.argv or os.environ.get("BUILD_LAB_MOCK") == "1"


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    content: str | None = None
    tool_calls: list = field(default_factory=list)

    def as_message(self) -> dict:
        """Turn the reply into an assistant message we can append to history."""
        msg = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            msg["tool_calls"] = [
                {"id": c.id, "type": "function",
                 "function": {"name": c.name, "arguments": json.dumps(c.arguments)}}
                for c in self.tool_calls
            ]
        return msg


def tool(name: str, args: dict | None = None, call_id: str = "call_1") -> Reply:
    """Mock helper: the model asks for one tool."""
    return Reply(None, [ToolCall(call_id, name, args or {})])


def tools(*pairs: tuple) -> Reply:
    """Mock helper: the model asks for several tools at once (parallel calls)."""
    return Reply(None, [ToolCall(f"call_{i}", n, a) for i, (n, a) in enumerate(pairs, 1)])


def text(content: str) -> Reply:
    """Mock helper: the model answers in plain text."""
    return Reply(content, [])


class MockModel:
    """Replays a script of Reply objects, one per call to complete()."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    def complete(self, messages, tools=None, json_mode=False) -> Reply:
        self.calls += 1
        if not self.script:
            return Reply("(mock script finished)")
        item = self.script.pop(0)
        return item(messages) if callable(item) else item


class LiveModel:
    def __init__(self):
        from openai import OpenAI  # imported lazily so --mock needs no install of keys
        self.client = OpenAI()
        self.model = os.getenv("MODEL", "gpt-4.1-mini")

    def complete(self, messages, tools=None, json_mode=False) -> Reply:
        kwargs = {"model": self.model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        msg = self.client.chat.completions.create(**kwargs).choices[0].message
        calls = [ToolCall(c.id, c.function.name, json.loads(c.function.arguments or "{}"))
                 for c in (msg.tool_calls or [])]
        return Reply(msg.content, calls)


def get_model(mock_script):
    if mock_enabled():
        print("[mode] mock: offline scripted model, no API key needed")
        return MockModel(mock_script)
    print("[mode] live: calling the OpenAI-compatible API")
    return LiveModel()


def schema(name: str, description: str, properties: dict | None = None, required: list | None = None) -> dict:
    """Build one OpenAI-style tool definition."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties or {}, "required": required or []}}}
