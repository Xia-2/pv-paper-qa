"""Search a small Chinese-language collection of solar energy notes."""

import argparse
from collections import Counter
from dataclasses import dataclass
from math import log
from pathlib import Path
import re
import unicodedata

from chat_api import ChatError, generated_answer

NOTES_DIR = Path(__file__).resolve().parent / "notes"
NO_EVIDENCE = "资料不足，未找到相关段落。"
TOKEN_PATTERN = re.compile(r"[a-z][a-z0-9]*|[0-9]+|[\u3400-\u9fff]+")
QUESTION_WORDS = {"什么", "怎么", "如何", "哪些", "为什", "否可", "是否", "可以", "有哪"}
GENERIC_TERMS = {"光伏", "功率", "预测"}


@dataclass(frozen=True)
class Passage:
    source: str
    title: str
    heading: str
    text: str


def load_notes(directory: Path) -> list[Passage]:
    """Read UTF-8 Markdown and split each file on level-two headings."""
    passages = []
    for path in sorted(directory.glob("*.md")):
        title, heading = path.stem, path.stem
        body = []
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("# ") and not body and heading == path.stem:
                title = heading = line[2:].strip()
            elif line.startswith("## "):
                if text := "\n".join(body).strip():
                    passages.append(Passage(path.name, title, heading, text))
                heading = line[3:].strip()
                body = []
            else:
                body.append(line)
        if text := "\n".join(body).strip():
            passages.append(Passage(path.name, title, heading, text))
    return passages


def terms(text: str) -> set[str]:
    """Keep English words and use overlapping bigrams for adjacent Han characters."""
    normalized = unicodedata.normalize("NFKC", text).casefold()
    result = set()
    for run in TOKEN_PATTERN.findall(normalized):
        if run.isascii() or len(run) == 1:
            result.add(run)
        else:
            result.update(run[i : i + 2] for i in range(len(run) - 1))
    return result - QUESTION_WORDS


def retrieve(question: str, passages: list[Passage], top_k: int = 3) -> list[Passage]:
    """Rank sections by matching terms, giving rare terms and section headings more weight."""
    query = terms(question)
    if not query or top_k < 1:
        return []

    headings = [terms(passage.heading) for passage in passages]
    documents = [
        heading | terms(passage.title) | terms(passage.text)
        for passage, heading in zip(passages, headings)
    ]
    frequencies = Counter(term for document in documents for term in query & document)
    weights = {
        term: 1 + log((len(passages) + 1) / (count + 1))
        for term, count in frequencies.items()
    }

    ranked = []
    for passage, heading, document in zip(passages, headings, documents):
        matches = query & document
        specific = matches - GENERIC_TERMS
        # A longer Chinese question needs multiple specific matches. A term such as MAE
        # or a short query such as "温度" can be useful on its own.
        if not specific:
            continue
        if len(query) > 3 and len(specific) < 2 and not any(t.isascii() for t in specific):
            continue
        score = sum(weights[t] * (1.7 if t in heading else 1.0) for t in sorted(matches))
        ranked.append((score, passage))

    ranked.sort(key=lambda entry: entry[0], reverse=True)
    return [passage for _, passage in ranked[:top_k]]


def main() -> int:
    parser = argparse.ArgumentParser(description="查询光伏资料，显示匹配段落及其出处。")
    parser.add_argument("question", help="输入要查询的问题")
    parser.add_argument("--notes", type=Path, default=NOTES_DIR, help="UTF-8 Markdown 资料目录")
    parser.add_argument("--top-k", type=int, default=3, help="最多展示的匹配段落数，默认 3")
    parser.add_argument("--answer", action="store_true", help="调用已配置的模型生成带引用的回答")
    args = parser.parse_args()
    if not args.question.strip():
        parser.error("请输入问题。")
    if args.top_k < 1:
        parser.error("--top-k 必须大于 0。")
    try:
        passages = load_notes(args.notes)
    except (OSError, UnicodeError):
        parser.error("资料读取失败，请确认文件可读且采用 UTF-8 编码。")
    if not passages:
        parser.error(f"资料目录中没有可用的 Markdown 内容：{args.notes}")

    matches = retrieve(args.question, passages, args.top_k)
    if not matches:
        print(NO_EVIDENCE)
        return 0

    exit_code = 0
    if args.answer:
        try:
            print(generated_answer(args.question, matches))
            print()
        except ChatError as error:
            print(f"生成回答失败：{error}")
            print()
            exit_code = 1
    for number, passage in enumerate(matches, 1):
        print(f"[{number}] {passage.source} · {passage.heading}")
        print(passage.text)
        print()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
