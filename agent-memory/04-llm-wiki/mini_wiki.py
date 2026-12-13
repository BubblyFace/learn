#!/usr/bin/env python3
"""Compile simple Markdown sources into a navigable mini wiki without an LLM."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE_DIR = ROOT / "sources"
WIKI_DIR = ROOT / "wiki"
INDEX_FILE = WIKI_DIR / "index.json"
TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-zA-Z0-9_]+")


def tokens(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_RE.findall(text)}


def build() -> None:
    WIKI_DIR.mkdir(exist_ok=True)
    pages = []
    source_paths = sorted(SOURCE_DIR.glob("*.md"))
    for path in source_paths:
        text = path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        title = title_match.group(1) if title_match else path.stem
        paragraphs = [
            part.strip()
            for part in re.split(r"\n\s*\n", text)
            if part.strip() and not part.strip().startswith("#")
        ]
        related = [other.stem for other in source_paths if other != path]
        compiled = (
            f"# {title}\n\n"
            f"> 自动编译时间：{datetime.now(timezone.utc).isoformat()}\n\n"
            f"## 综合笔记\n\n" + "\n\n".join(paragraphs) + "\n\n"
            f"## 相关页面\n\n"
            + "\n".join(f"- [[{name}]]" for name in related)
            + "\n\n## 来源\n\n"
            f"- `{path.relative_to(ROOT)}`\n"
        )
        output = WIKI_DIR / path.name
        output.write_text(compiled, encoding="utf-8")
        pages.append(
            {
                "slug": path.stem,
                "title": title,
                "path": str(output.relative_to(ROOT)),
                "source": str(path.relative_to(ROOT)),
                "text": compiled,
            }
        )
    INDEX_FILE.write_text(
        json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"已编译 {len(pages)} 个页面到 {WIKI_DIR}")
    print("打开 wiki/*.md，观察综合内容、链接和来源。")


def query(question: str) -> None:
    if not INDEX_FILE.exists():
        build()
    pages = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    query_tokens = tokens(question)
    ranked = sorted(
        pages,
        key=lambda page: len(query_tokens & tokens(page["text"])),
        reverse=True,
    )
    print(f"\n问题：{question}\n")
    for page in ranked[:2]:
        overlap = len(query_tokens & tokens(page["text"]))
        print(f"- match={overlap} page={page['path']} source={page['source']}")
        print(f"  {page['title']}")
    print("\n这个版本只是确定性编译器。下一步可让 LLM 提取主张、生成链接，")
    print("但必须保留原始来源，并为生成内容增加校验步骤。")


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "build"
    if command == "build":
        build()
    elif command == "query":
        query(" ".join(sys.argv[2:]) or "Agent Memory 和 RAG 有什么区别？")
    else:
        raise SystemExit("用法：mini_wiki.py build | mini_wiki.py query <问题>")


if __name__ == "__main__":
    main()

