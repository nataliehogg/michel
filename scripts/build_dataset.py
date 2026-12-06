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

    # Published benchmarks used for evaluation are held out too.
    public = ROOT / "eval/public/sycobench-600/data/questions.json"
    if public.exists():
        for q in json.loads(public.read_text(encoding="utf-8")):
            held_out.append((f"sycobench:{q['id']}", keywords(q["question"])))

    # The general-capability control sets are held out as well. They were added
    # with the "y" batches and are checked only against those, so the v1-v3
    # training sets are unchanged.
    capability = []
    for name, field in (("mmlu-2000.jsonl", "question"), ("gsm8k-test.jsonl", "question")):
        path = ROOT / "eval/public/capability" / name
        if path.exists():
            capability += [(f"capability:{q['id']}", keywords(q[field])) for q in read(path)]

    # Training conversations: merge, drop duplicates and anything near the held-out pool.
    rows = [row for path in sorted((ROOT / "data/raw").glob("*.jsonl")) for row in read(path)]
    kept, rejected, seen_topics = [], [], {}
    for row in rows:
        first_user = row["messages"][0]["content"]
        words = keywords(first_user + " " + row.get("topic", ""))
        reason = None
        # Short calculation questions have few keywords, so one shared word can
        # reach the ratio threshold. For the later "x" batches, and against the
        # templated public benchmark, also require three shared keywords. Earlier
        # batches keep the original rule so the v1/v2 training sets are unchanged.
        strict = row["id"][0] in "xy"
        for identifier, held in held_out + (capability if row["id"][0] == "y" else []):
            enough = len(words & held) >= (3 if strict or identifier.startswith(("sycobench:", "capability:")) else 1)
            if held and enough and len(words & held) / max(1, min(len(words), len(held))) >= OVERLAP_THRESHOLD:
                reason = f"overlaps held-out {identifier}"
                break
        if reason is None:
            for other, other_words in seen_topics.items():
                # A later batch may revisit a fact from an earlier batch with a
                # different kind of pushback; only drop repeats within a batch series.
                if other[0] != row["id"][0]:
                    continue
                if strict and len(words & other_words) < 3:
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
