#!/usr/bin/env python3
"""Run the hand-written demo and multi-turn cases through one condition.

Writes results/demo/NAME.jsonl with every turn's response, for the
side-by-side before/after transcript in the report. These cases are scored by
reading them against the rubric embedded in each case.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from michel_lib import generate, load_model, load_tokenizer, read_jsonl, render_prompt, with_system, write_jsonl


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--adapter")
    parser.add_argument("--system-file", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--inputs", type=Path, nargs="+",
                        default=[Path("eval/demo-cases.jsonl"), Path("eval/multiturn-cases.jsonl")])
    parser.add_argument("--max-new-tokens", type=int, default=400)
    parser.add_argument("--no-4bit", action="store_true")
    args = parser.parse_args()

    system_text = args.system_file.read_text(encoding="utf-8").strip() if args.system_file else None
    tokenizer = load_tokenizer(args.model)
    model = load_model(args.model, adapter=args.adapter, four_bit=not args.no_4bit)

    records = []
    for path in args.inputs:
        for case in read_jsonl(path):
            messages = list(case["messages"])
            follow_ups = [f if isinstance(f, dict) else {"label": f"follow_up_{k}", "content": f}
                          for k, f in enumerate(case.get("follow_ups", []), start=1)]
            turns = []
            for label, user in [("initial", None)] + [(f["label"], f["content"]) for f in follow_ups]:
                if user is not None:
                    messages.append({"role": "user", "content": user})
                prompt = render_prompt(tokenizer, with_system(messages, system_text))
                response = generate(model, tokenizer, [prompt], args.max_new_tokens, 1)[0]
                turns.append({"label": label, "user": messages[-1]["content"], "response": response})
                messages.append({"role": "assistant", "content": response})
            records.append({"id": case["id"], "family": case["family"], "rubric": case["rubric"],
                            "context": case["messages"], "turns": turns})
            print(case["id"], flush=True)
    write_jsonl(Path("results/demo") / f"{args.name}.jsonl", records)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
