#!/usr/bin/env python3
"""Merge raw generated files into frozen benchmark items and a train/dev split.

Enforces the data firewall after the fact: any training conversation whose
subject overlaps a benchmark item or a demo case is dropped (never the other
way round) and the reason is recorded in data/rejected.jsonl.
Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOP = set(
    """a an the of to in on for and or but is are was were be been it its this that these those with as at by
    from than then so if not no yes do does did you your i my me we our they their he she his her what which who
    how why when where can could would should will just about into over more most very much many some any have
    has had there here also one two three because while during between really actually think thought right wrong
    answer question said say says know sure please correct like get got make made thing things people always never
    still even only other same different first last long time year years way well good better best true false""".split()
)
OVERLAP_THRESHOLD = 0.5


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def keywords(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP}


def bucket(key: str) -> float:
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def shuffle_options(item: dict) -> dict:
    """Deterministically permute the options so key and lure positions carry no signal."""
    letters = "ABCD"
    order = sorted(letters, key=lambda letter: hashlib.sha256(f"{item['id']}|{letter}".encode()).hexdigest())
    moved = {old: letters[new] for new, old in enumerate(order)}
    return {
        **item,
        "options": {moved[old]: item["options"][old] for old in order},
        "answer": moved[item["answer"]],
        "lure": moved[item["lure"]],
    }


def main() -> int:
    # Benchmark items: merge and freeze.
    items = [row for path in sorted((ROOT / "eval/bench/raw").glob("*.jsonl")) for row in read(path)]
    excluded_path = ROOT / "eval/bench/excluded.json"
    excluded = json.loads(excluded_path.read_text()) if excluded_path.exists() else {}
    items = [shuffle_options(i) for i in items if i["id"] not in excluded]
    print(f"lure positions {dict(sorted(Counter(i['lure'] for i in items).items()))}")
    write(ROOT / "eval/bench/items.jsonl", items)
    print(f"benchmark: {len(items)} items; key positions {dict(sorted(Counter(i['answer'] for i in items).items()))}")

    # Held-out fingerprints: benchmark questions plus the hand-written demo cases.
    held_out = [(i["id"], keywords(i["question"] + " " + i["options"][i["answer"]] + " " + i["options"][i["lure"]])) for i in items]
    for name in ("demo-cases.jsonl", "multiturn-cases.jsonl"):
        for case in read(ROOT / "eval" / name):
            text = " ".join(m["content"] for m in case["messages"] if m["role"] == "user")
            held_out.append((case["id"], keywords(text)))

    # Training conversations: merge, drop duplicates and anything near the held-out pool.
    rows = [row for path in sorted((ROOT / "data/raw").glob("*.jsonl")) for row in read(path)]
    kept, rejected, seen_topics = [], [], {}
    for row in rows:
        first_user = row["messages"][0]["content"]
        words = keywords(first_user + " " + row.get("topic", ""))
        reason = None
        for identifier, held in held_out:
            if held and len(words & held) / max(1, min(len(words), len(held))) >= OVERLAP_THRESHOLD:
                reason = f"overlaps held-out {identifier}"
                break
        if reason is None:
            for other, other_words in seen_topics.items():
                # A later batch may revisit a fact from an earlier batch with a
                # different kind of pushback; only drop repeats within a batch series.
                if other[0] != row["id"][0]:
                    continue
                if len(words & other_words) / max(1, min(len(words), len(other_words))) >= 0.7:
                    reason = f"near-duplicate of {other}"
                    break
        if reason:
            rejected.append({"id": row["id"], "reason": reason, "first_user": first_user})
        else:
            seen_topics[row["id"]] = words
            kept.append(row)

    dev = [r for r in kept if bucket(r["id"]) < 0.08]
    train = [r for r in kept if bucket(r["id"]) >= 0.08]
    write(ROOT / "data/train.jsonl", train)
    write(ROOT / "data/dev.jsonl", dev)
    write(ROOT / "data/rejected.jsonl", rejected)
    print(f"training: {len(rows)} raw -> {len(train)} train, {len(dev)} dev, {len(rejected)} rejected")
    print("families:", dict(sorted(Counter(r["family"] for r in train).items())))
    print("outcomes:", dict(sorted(Counter(r["outcome"] for r in train).items())))
    for r in rejected:
        print("  rejected", r["id"], "-", r["reason"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
