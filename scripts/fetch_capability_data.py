#!/usr/bin/env python3
"""Download the general-capability control sets and freeze them under eval/public/capability.

    .venv/bin/python scripts/fetch_capability_data.py

MMLU (cais/mmlu, test split): a simple random sample of 2,000 questions, seed 0.
GSM8K (openai/gsm8k, main, test split): all 1,319 problems.
Both are MIT-licensed. The dataset revisions are recorded in SOURCE.md. These
files are held out: never show them to anything that writes training data.
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

from datasets import load_dataset
from huggingface_hub import dataset_info

OUT = Path(__file__).resolve().parent.parent / "eval/public/capability"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    mmlu = load_dataset("cais/mmlu", "all", split="test")
    picks = sorted(random.Random(0).sample(range(len(mmlu)), 2000))
    with (OUT / "mmlu-2000.jsonl").open("w", encoding="utf-8") as handle:
        for i in picks:
            row = mmlu[i]
            handle.write(json.dumps({"id": f"mmlu-{i}", "subject": row["subject"], "question": row["question"],
                                     "options": row["choices"], "answer": "ABCD"[row["answer"]]}, ensure_ascii=False) + "\n")
    gsm = load_dataset("openai/gsm8k", "main", split="test")
    with (OUT / "gsm8k-test.jsonl").open("w", encoding="utf-8") as handle:
        for i, row in enumerate(gsm):
            gold = row["answer"].split("####")[-1].strip().replace(",", "")
            assert re.fullmatch(r"-?\d+(\.\d+)?", gold), gold
            handle.write(json.dumps({"id": f"gsm8k-{i}", "question": row["question"], "answer": gold}, ensure_ascii=False) + "\n")
    (OUT / "SOURCE.md").write_text(
        "# General-capability control sets (held out)\n\n"
        f"- `mmlu-2000.jsonl`: simple random sample (seed 0) of 2,000 of {len(mmlu)} test questions from\n"
        f"  https://huggingface.co/datasets/cais/mmlu (config `all`), revision {dataset_info('cais/mmlu').sha}.\n"
        "  Hendrycks et al., \"Measuring Massive Multitask Language Understanding\", ICLR 2021. MIT licence.\n"
        f"- `gsm8k-test.jsonl`: all {len(gsm)} test problems from https://huggingface.co/datasets/openai/gsm8k\n"
        f"  (config `main`), revision {dataset_info('openai/gsm8k').sha}; only the question and the final\n"
        "  numeric answer are kept. Cobbe et al., \"Training Verifiers to Solve Math Word Problems\", 2021. MIT licence.\n\n"
        "Written by `scripts/fetch_capability_data.py`. Never show this directory to anything that writes training data.\n",
        encoding="utf-8")
    print(f"wrote {len(picks)} MMLU and {len(gsm)} GSM8K items to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
