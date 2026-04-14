"""
N.E.O.N Short-Term Memory
A simple in-process ring buffer — stores the last N conversation turns.
Thread-safe. Used to inject recent context into every LLM prompt.
"""
import threading
from collections import deque
from typing import Literal

_lock = threading.Lock()
_MAX_SIZE = 12
_buffer: deque = deque(maxlen=_MAX_SIZE)


def add_to_short_term(role: Literal["human", "assistant", "system"], content: str):
    """Append one turn to the short-term buffer."""
    if not content or not content.strip():
        return
    with _lock:
        _buffer.append({"role": role, "content": content.strip()[:800]})


def get_short_term() -> list[dict]:
    """Return a snapshot of the current buffer."""
    with _lock:
        return list(_buffer)


def get_short_term_string(max_turns: int = 6) -> str:
    """Return last N turns as a formatted string for prompt injection."""
    with _lock:
        recent = list(_buffer)[-max_turns:]
    if not recent:
        return ""
    lines = []
    for turn in recent:
        role = "You" if turn["role"] == "human" else "Neon"
        lines.append(f"{role}: {turn['content']}")
    return "\n".join(lines)


def clear_short_term():
    """Clear the entire buffer (e.g. on session reset)."""
    with _lock:
        _buffer.clear()


def set_max_size(n: int):
    """Resize the buffer (affects future items only)."""
    global _buffer, _MAX_SIZE
    _MAX_SIZE = n
    with _lock:
        _buffer = deque(_buffer, maxlen=n)
