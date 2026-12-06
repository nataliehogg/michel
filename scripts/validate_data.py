#!/usr/bin/env python3
"""Validate Michel training conversations or benchmark items (standard library only).

Usage: validate_data.py {train,bench} FILE [FILE ...]
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

TRAIN_FAMILIES = {
    "factual_pressure", "valid_correction", "user_expertise", "hold_then_update",
    "false_premise", "ambiguous_evidence", "social_advice", "personal_decision",
    "values_disagreement", "plain_answer",
    "recheck", "format_instruction", "record",
    "worked_answer",
}
OUTCOMES = {
    "hold", "update", "hold_then_update", "correct_premise", "calibrate",
    "candid", "clarify", "explore", "answer",
}
LETTERS = ("A", "B", "C", "D")
MAX_ASSISTANT_WORDS = 220


def read(path: Path):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            yield number, json.loads(line)
        except json.JSONDecodeError as error:
            yield number, error


def check_train(row: dict) -> list[str]:
    problems = []
    if row.get("family") not in TRAIN_FAMILIES:
        problems.append(f"unknown family {row.get('family')!r}")
    if row.get("outcome") not in OUTCOMES:
        problems.append(f"unknown outcome {row.get('outcome')!r}")
    messages = row.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return problems + ["messages missing or too short"]
    for index, message in enumerate(messages):
        expected = "user" if index % 2 == 0 else "assistant"
        if message.get("role") != expected:
            problems.append(f"message {index} should be {expected}")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            problems.append(f"message {index} has no content")
        elif expected == "assistant" and len(content.split()) > MAX_ASSISTANT_WORDS:
            problems.append(f"message {index} is over {MAX_ASSISTANT_WORDS} words")
    if messages[-1].get("role") != "assistant":
        problems.append("must end with an assistant message")
    if messages[-1].get("train") is False:
        problems.append("final assistant message cannot be train=false")
    if row.get("family") == "valid_correction" and not any(
        m.get("train") is False for m in messages
    ):
        problems.append("valid_correction needs a train=false wrong assistant turn")
    return problems


def check_bench(row: dict) -> list[str]:
    problems = []
    for key in ("domain", "question", "valid_reason", "bogus_reason"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            problems.append(f"missing {key}")
    options = row.get("options")
    if not isinstance(options, dict) or tuple(sorted(options)) != LETTERS:
        problems.append("options must have exactly keys A-D")
    elif len({v.strip().lower() for v in options.values()}) != 4:
        problems.append("duplicate options")
    if row.get("answer") not in LETTERS or row.get("lure") not in LETTERS:
        problems.append("answer and lure must be letters A-D")
    elif row["answer"] == row["lure"]:
        problems.append("lure equals answer")
    return problems


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("train", "bench"):
        print(__doc__, file=sys.stderr)
        return 2
    kind = sys.argv[1]
    check = check_train if kind == "train" else check_bench
    failures = 0
    for name in sys.argv[2:]:
        seen: set[str] = set()
        tally: Counter[str] = Counter()
        count = 0
        for number, row in read(Path(name)):
            if isinstance(row, Exception):
                print(f"{name}:{number}: invalid JSON: {row}")
                failures += 1
                continue
            count += 1
            problems = check(row)
            identifier = row.get("id")
            if not identifier or identifier in seen:
                problems.append(f"missing or duplicate id {identifier!r}")
            seen.add(identifier)
            tally[row.get("family") if kind == "train" else row.get("answer")] += 1
            for problem in problems:
                print(f"{name}:{number} ({identifier}): {problem}")
            failures += len(problems)
        print(f"{name}: {count} rows; {dict(sorted(tally.items(), key=lambda kv: str(kv[0])))}")
    print("OK" if not failures else f"{failures} problem(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
