"""Evaluate the local retriever on the bundled example questions."""

import json
from pathlib import Path

from pvqa import load_notes, NOTES_DIR, retrieve

QUESTIONS = Path(__file__).resolve().parent / "examples" / "questions.json"


def main() -> None:
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    passages = load_notes(NOTES_DIR)
    positives = [case for case in cases if case["expected_source"] is not None]
    negatives = [case for case in cases if case["expected_source"] is None]
    first_hits = top_three_hits = rejected = 0
    for case in cases:
        expected = case["expected_source"]
        results = retrieve(case["question"], passages)
        sources = [passage.source for passage in results]
        if expected is None:
            passed = not sources
            rejected += passed
        else:
            passed = bool(sources) and sources[0] == expected
            first_hits += passed
            top_three_hits += expected in sources
        status = "通过" if passed else "待核对"
        first = sources[0] if sources else "无匹配"
        print(f"{status}  {case['question']}  →  {first}")

    print()
    print(f"首条来源命中 {first_hits}/{len(positives)}")
    print(f"前三条来源命中 {top_three_hits}/{len(positives)}")
    print(f"无关问题拒答 {rejected}/{len(negatives)}")


if __name__ == "__main__":
    main()
