"""Token counting and context window helpers."""

from __future__ import annotations

import tiktoken
from langchain_core.messages import BaseMessage

from config.llm_client import get_model_name

ENC = tiktoken.get_encoding("cl100k_base")

# Approximate context limits (tokens). Check model card for exact values.
CONTEXT_WINDOWS: dict[str, int] = {
    "qwen2:0.5b": 32_768,
    "llama3.2:1b": 128_000,
    "llama3.2": 128_000,
    "gpt-4o-mini": 128_000,
    "gpt-4o": 128_000,
}

DEFAULT_CONTEXT_WINDOW = 32_768
RESERVED_FOR_OUTPUT = 512


def count_text(text: str) -> int:
    return len(ENC.encode(text))


def message_text(msg: BaseMessage) -> str:
    content = msg.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
        return " ".join(parts)
    return str(content)


def count_messages(messages: list[BaseMessage]) -> int:
    return sum(count_text(message_text(m)) for m in messages)


def get_context_window(model: str | None = None) -> int:
    name = model or get_model_name()
    for key, limit in CONTEXT_WINDOWS.items():
        if key in name:
            return limit
    return DEFAULT_CONTEXT_WINDOW


def usage_stats(messages: list[BaseMessage], model: str | None = None) -> dict:
    """Estimate token budget for the full message list sent to the model."""
    window = get_context_window(model)
    used = count_messages(messages)
    remaining = window - used - RESERVED_FOR_OUTPUT

    human = sum(1 for m in messages if m.type == "human")
    ai = sum(1 for m in messages if m.type == "ai")

    return {
        "window": window,
        "used": used,
        "remaining": remaining,
        "reserved_output": RESERVED_FOR_OUTPUT,
        "message_count": len(messages),
        "human_messages": human,
        "ai_messages": ai,
        "percent_used": round(100 * used / window, 1) if window else 0,
    }


def format_stats_line(stats: dict) -> str:
    flag = "[red]FULL[/red]" if stats["remaining"] < 0 else "[green]OK[/green]"
    return (
        f"tokens {stats['used']:,}/{stats['window']:,} "
        f"({stats['percent_used']}%) | "
        f"left ~{stats['remaining']:,} | "
        f"msgs {stats['message_count']} | {flag}"
    )
