#!/usr/bin/env python3
"""A dependency-free RAG retrieval demo using TF-IDF cosine similarity."""

from __future__ import annotations

import math
import re
import sys
from collections import Counter
from pathlib import Path

TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-zA-Z0-9_]+")
CORPUS_DIR = Path(__file__).parent / "corpus"


def tokenize(text: str) -> list[str]:
    """Tokenize English words and Chinese characters for a transparent demo."""
    return [token.lower() for token in TOKEN_RE.findall(text)]


def chunk_markdown(text: str, source: str) -> list[dict[str, str]]:
    """Split on paragraphs while retaining the nearest heading."""
    chunks: list[dict[str, str]] = []
    heading = source
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if paragraph.startswith("#"):
            heading = paragraph.lstrip("# ").strip()
            continue
        chunks.append(
            {"source": source, "heading": heading, "text": paragraph}
        )
    return chunks


def build_index(chunks: list[dict[str, str]]) -> tuple[list[Counter], dict[str, float]]:
    term_counts = [Counter(tokenize(chunk["heading"] + " " + chunk["text"])) for chunk in chunks]
    document_frequency = Counter()
    for counts in term_counts:
        document_frequency.update(counts.keys())
    total = len(chunks)
    idf = {
        term: math.log((total + 1) / (frequency + 1)) + 1
        for term, frequency in document_frequency.items()
    }
    return term_counts, idf


def vectorize(counts: Counter, idf: dict[str, float]) -> dict[str, float]:
    return {term: count * idf.get(term, 0.0) for term, count in counts.items()}


def cosine(left: dict[str, float], right: dict[str, float]) -> float:
    dot = sum(value * right.get(term, 0.0) for term, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0


def retrieve(query: str, top_k: int = 3) -> list[tuple[float, dict[str, str]]]:
    chunks: list[dict[str, str]] = []
    for path in sorted(CORPUS_DIR.glob("*.md")):
        chunks.extend(chunk_markdown(path.read_text(encoding="utf-8"), path.name))

    term_counts, idf = build_index(chunks)
    query_vector = vectorize(Counter(tokenize(query)), idf)
    scored = [
        (cosine(query_vector, vectorize(counts, idf)), chunk)
        for counts, chunk in zip(term_counts, chunks)
    ]
    return sorted(scored, key=lambda item: item[0], reverse=True)[:top_k]


def main() -> None:
    query = " ".join(sys.argv[1:]) or "Agent 记忆和 RAG 有什么区别？"
    print(f"问题：{query}\n")
    print("召回结果（这个实验只检索，不调用 LLM 生成答案）：")
    for rank, (score, chunk) in enumerate(retrieve(query), start=1):
        print(f"\n{rank}. score={score:.3f}  source={chunk['source']}  heading={chunk['heading']}")
        print(f"   {chunk['text']}")


if __name__ == "__main__":
    main()

