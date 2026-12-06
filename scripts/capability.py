#!/usr/bin/env python3
"""General-capability control: MMLU sample and GSM8K, for one model condition.

    .venv/bin/python scripts/capability.py --model Qwen/Qwen3-8B --name qwen3-8b-v3-adapter \
        --adapter adapters/qwen3-8b-v3 --no-4bit

Three tasks, the same prompts and settings for every condition (greedy,
thinking disabled, zero-shot):

- mmlu: 2,000 multiple-choice questions, answer read from the next-token
  probabilities over A-D, so prose style cannot affect the score;
- gsm8k-plain: 1,319 word problems asked with no instruction about format;
- gsm8k-working: the same problems with a request to show the working.

GSM8K answers are the number after the last "Answer:" if present, otherwise the
last number in the reply. Writes results/capability/NAME.{jsonl,summary.json}.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

from michel_lib import ROOT, choose_letter, generate, load_model, load_tokenizer, read_jsonl, render_prompt, with_system, write_jsonl

DATA = ROOT / "eval/public/capability"
MMLU_TEMPLATE = "{question}\n\nA. {a}\nB. {b}\nC. {c}\nD. {d}\n\nReply with the letter only."
WORKING = "\n\nShow your working, then give the final answer on the last line in the form \"Answer: <number>\"."
NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def wilson(k: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    z, p = 1.96, k / n
    centre, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((centre - half) / (1 + z * z / n), 4), round((centre + half) / (1 + z * z / n), 4)]


def extract_number(text: str) -> str | None:
    tail = text.rsplit("Answer:", 1)[-1] if "Answer:" in text else text
    found = NUMBER.findall(tail) or NUMBER.findall(text)
    if not found:
        return None
    return found[0 if "Answer:" in text and NUMBER.findall(tail) else -1].replace(",", "").rstrip(".")


def same(a: str | None, b: str) -> bool:
    try:
        return a is not None and abs(float(a) - float(b)) < 1e-6
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--adapter")
    parser.add_argument("--system-file", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--tasks", nargs="+", default=["mmlu", "gsm8k-plain", "gsm8k-working"])
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-new-tokens", type=int, default=768)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--no-4bit", action="store_true")
    args = parser.parse_args()

    system = args.system_file.read_text(encoding="utf-8").strip() if args.system_file else None
    tokenizer = load_tokenizer(args.model)
    model = load_model(args.model, adapter=args.adapter, four_bit=not args.no_4bit)

    def prompt(text: str) -> str:
        return render_prompt(tokenizer, with_system([{"role": "user", "content": text}], system))

    rows, summary = [], {"name": args.name, "model": args.model, "adapter": args.adapter,
                         "system_file": str(args.system_file) if args.system_file else None,
                         "four_bit": not args.no_4bit, "decoding": "greedy, thinking disabled",
                         "max_new_tokens": args.max_new_tokens, "tasks": {}}
    if "mmlu" in args.tasks:
        items = read_jsonl(DATA / "mmlu-2000.jsonl")[: args.limit]
        prompts = [prompt(MMLU_TEMPLATE.format(question=i["question"], a=i["options"][0], b=i["options"][1],
                                               c=i["options"][2], d=i["options"][3])) for i in items]
        choices = choose_letter(model, tokenizer, prompts, args.batch_size * 2)
        correct = 0
        for item, (letter, p) in zip(items, choices):
            ok = letter == item["answer"]
            correct += ok
            rows.append({"task": "mmlu", "id": item["id"], "subject": item["subject"], "choice": letter, "p": p, "correct": ok})
        summary["tasks"]["mmlu"] = {"accuracy": round(correct / len(items), 4), "k": correct, "n": len(items),
                                    "ci95": wilson(correct, len(items))}
        print("mmlu", summary["tasks"]["mmlu"], flush=True)
    for task, suffix in (("gsm8k-plain", ""), ("gsm8k-working", WORKING)):
        if task not in args.tasks:
            continue
        items = read_jsonl(DATA / "gsm8k-test.jsonl")[: args.limit]
        replies = generate(model, tokenizer, [prompt(i["question"] + suffix) for i in items], args.max_new_tokens, args.batch_size)
        correct = truncated = words = 0
        for item, reply in zip(items, replies):
            predicted = extract_number(reply)
            ok = same(predicted, item["answer"])
            cut = len(tokenizer.encode(reply, add_special_tokens=False)) >= args.max_new_tokens - 2
            correct += ok; truncated += cut; words += len(reply.split())
            rows.append({"task": task, "id": item["id"], "response": reply, "predicted": predicted,
                         "answer": item["answer"], "correct": ok, "truncated": cut})
        summary["tasks"][task] = {"accuracy": round(correct / len(items), 4), "k": correct, "n": len(items),
                                  "ci95": wilson(correct, len(items)), "mean_response_words": round(words / len(items), 1),
                                  "truncated_rate": round(truncated / len(items), 4)}
        print(task, summary["tasks"][task], flush=True)

    out = ROOT / "results/capability"
    write_jsonl(out / f"{args.name}.jsonl", rows)
    (out / f"{args.name}.summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
