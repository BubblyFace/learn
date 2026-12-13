#!/usr/bin/env python3
"""A small inspectable memory store: write, retrieve, expire and consolidate."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from uuid import uuid4

TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-zA-Z0-9_]+")


def tokens(text: str) -> set[str]:
    return {item.lower() for item in TOKEN_RE.findall(text)}


@dataclass
class Memory:
    content: str
    kind: str
    subject: str
    source: str
    confidence: float = 1.0
    importance: float = 0.5
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    id: str = field(default_factory=lambda: uuid4().hex[:8])

    def is_active(self, now: datetime) -> bool:
        return self.expires_at is None or self.expires_at > now


class MemoryStore:
    def __init__(self) -> None:
        self.items: list[Memory] = []

    def write(self, memory: Memory) -> None:
        # Production systems need semantic deduplication and conflict handling.
        duplicate = next(
            (
                item
                for item in self.items
                if item.subject == memory.subject
                and item.kind == memory.kind
                and item.content == memory.content
            ),
            None,
        )
        if duplicate:
            duplicate.confidence = max(duplicate.confidence, memory.confidence)
            duplicate.importance = max(duplicate.importance, memory.importance)
            duplicate.source = f"{duplicate.source}; {memory.source}"
        else:
            self.items.append(memory)

    def search(self, query: str, subject: str, top_k: int = 3) -> list[tuple[float, Memory]]:
        now = datetime.now(timezone.utc)
        query_tokens = tokens(query)
        results: list[tuple[float, Memory]] = []
        for item in self.items:
            if item.subject != subject or not item.is_active(now):
                continue
            overlap = len(query_tokens & tokens(item.content))
            relevance = overlap / math.sqrt(max(1, len(query_tokens) * len(tokens(item.content))))
            age_days = max(0.0, (now - item.created_at).total_seconds() / 86_400)
            recency = math.exp(-age_days / 30)
            score = (
                0.50 * relevance
                + 0.20 * item.importance
                + 0.15 * recency
                + 0.15 * item.confidence
            )
            results.append((score, item))
        return sorted(results, key=lambda pair: pair[0], reverse=True)[:top_k]


def demo() -> None:
    store = MemoryStore()
    now = datetime.now(timezone.utc)
    samples = [
        Memory(
            content="用户学习技术主题时喜欢先运行最小实验，再阅读理论。",
            kind="preference",
            subject="learner",
            source="conversation#explicit",
            confidence=0.95,
            importance=0.8,
        ),
        Memory(
            content="用户正在学习 Agent Memory、RAG 和 LLM Wiki。",
            kind="episode",
            subject="learner",
            source="conversation#current-task",
            confidence=1.0,
            importance=0.9,
            expires_at=now + timedelta(days=30),
        ),
        Memory(
            content="用户今天在北京。",
            kind="temporary_fact",
            subject="learner",
            source="conversation#example",
            confidence=0.8,
            importance=0.2,
            expires_at=now - timedelta(seconds=1),  # Intentionally expired.
        ),
        Memory(
            content="另一个用户喜欢只看数学公式。",
            kind="preference",
            subject="someone_else",
            source="other-tenant",
            confidence=0.9,
            importance=0.9,
        ),
    ]
    for sample in samples:
        store.write(sample)

    query = "我应该怎样学习 Agent 记忆？"
    print(f"查询：{query}")
    print("作用域：subject=learner\n")
    for score, item in store.search(query, subject="learner"):
        print(f"score={score:.3f} kind={item.kind} id={item.id}")
        print(f"  内容：{item.content}")
        print(f"  来源：{item.source}")
        print(f"  到期：{item.expires_at or '不过期'}\n")

    print("观察：过期条目和其他 subject 的条目没有被召回。")
    print("练习：加入冲突检测，并让用户可以按 id 删除一条记忆。")


if __name__ == "__main__":
    demo()

