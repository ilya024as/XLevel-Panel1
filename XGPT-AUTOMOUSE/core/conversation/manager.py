"""XGPT AUTOMOUSE · Conversation manager.

Maintains session continuity: history, follow-up references and context
retrieval for the assistant brain.
"""
from __future__ import annotations

from ..memory.store import MemoryStore


class ConversationManager:
    def __init__(self, store: MemoryStore):
        self.store = store

    def start(self, title: str = "") -> str:
        return self.store.new_conversation(title)

    def add_user(self, cid: str, text: str, intent: str | None = None) -> None:
        self.store.add_message(cid, "user", text, intent)

    def add_assistant(self, cid: str, text: str) -> None:
        self.store.add_message(cid, "assistant", text)

    def add_tool(self, cid: str, text: str) -> None:
        self.store.add_message(cid, "tool", text)

    def history(self, cid: str, limit: int = 40) -> list[dict]:
        return self.store.history(cid, limit)

    def context_text(self, cid: str, limit: int = 6) -> str:
        """Compact context for model prompts / follow-up resolution."""
        msgs = self.history(cid, limit)
        parts = []
        for m in msgs:
            role = {"user": "کاربر", "assistant": "دستیار", "tool": "ابزار"}.get(m["role"], m["role"])
            parts.append(f"{role}: {m['content'][:400]}")
        return "\n".join(parts)

    def resolve_reference(self, text: str, cid: str) -> str:
        """Resolve simple follow-up references ('همون', 'اون', 'ادامه بده')."""
        t = text.strip()
        followups = ("ادامه بده", "ادامه", "همون", "اون", "آن", "این", "بله", "آره", "اره",
                     "نه", "چرا", "چطور", "بیشتر توضیح بده", "ادامه‌اش")
        if any(t.startswith(f) or t == f for f in followups):
            ctx = self.context_text(cid, 4)
            if ctx:
                return f"{t}\n[زمینهٔ گفتگو:\n{ctx}]"
        return text
