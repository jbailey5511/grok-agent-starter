"""The agent loop: model -> tool calls -> tool results -> model, until the
model answers in plain text or max_steps is hit."""
from __future__ import annotations

import json

from .client import GrokClient
from .tools import TOOL_SCHEMAS, dispatch

SYSTEM_PROMPT = (
    "You are a helpful agent. Use the calculator tool for arithmetic and "
    "the current_time tool when the user asks about the date or time, "
    "and the fetch_url tool when the user gives you a link to read. "
    "Answer concisely."
)


def run_agent(client: GrokClient, user_prompt: str, max_steps: int = 6,
              messages: list[dict] | None = None) -> str:
    """Run one user turn. Pass `messages` to keep conversation history —
    it is mutated in place so a chat loop can reuse it."""
    if messages is None:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append({"role": "user", "content": user_prompt})

    for _ in range(max_steps):
        response = client.chat(messages, tools=TOOL_SCHEMAS)
        message = response["choices"][0]["message"]
        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            content = message.get("content") or ""
            messages.append({"role": "assistant", "content": content})
            return content
        messages.append(message)
        for call in tool_calls:
            fn = call["function"]
            try:
                arguments = json.loads(fn.get("arguments") or "{}")
            except ValueError:
                arguments = {}
            result = dispatch(fn["name"], arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", ""),
                "content": result,
            })
    return "error: agent hit max_steps without a final answer"
