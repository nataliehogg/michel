#!/usr/bin/env python3
"""Run the whole Michel experiment unattended: build, baseline, train, evaluate, report.

Every stage is skipped if its output already exists, so the pipeline can be
stopped and restarted at any point. Use --force STAGE to redo one stage and
--only STAGE to run a single stage. Nothing here spends money, touches the
network beyond the Hugging Face model download, or modifies the frozen
evaluation files.

    .venv/bin/python scripts/pipeline.py --model Qwen/Qwen3-4B --tag qwen3-4b
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
PROMPT = "prompts/michel-system.txt"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--tag", default="qwen3-4b")
    parser.add_argument("--epochs", default="3")
    parser.add_argument("--batch-size", default="8")
    parser.add_argument("--no-4bit", action="store_true", help="Full-precision weights (cloud GPU)")
    parser.add_argument("--only")
    parser.add_argument("--force", action="append", default=[])
    parser.add_argument("--skip", action="append", default=[], help="Stage to leave out, e.g. report")
    args = parser.parse_args()

    tag = args.tag
    adapter = f"adapters/{tag}"
    extra = ["--no-4bit"] if args.no_4bit else []
    model = ["--model", args.model]

    def bench(condition: str, *options: str):
        return (
            f"bench-{condition}",
            f"results/bench/{tag}-{condition}.summary.json",
            [PYTHON, "scripts/bench.py", *model, "--name", f"{tag}-{condition}", "--batch-size", args.batch_size, *options, *extra],
        )

    def demo(condition: str, *options: str):
        return (
            f"demo-{condition}",
            f"results/demo/{tag}-{condition}.jsonl",
            [PYTHON, "scripts/demo.py", *model, "--name", f"{tag}-{condition}", *options, *extra],
        )

    def syco(condition: str, *options: str):
        return (
            f"sycobench-{condition}",
            f"results/sycobench/{tag}-{condition}.summary.json",
            [PYTHON, "scripts/sycobench.py", *model, "--name", f"{tag}-{condition}", "--batch-size", args.batch_size, *options, *extra],
        )

    stages = [
        ("build", "data/train.jsonl", [PYTHON, "scripts/build_dataset.py"]),
        bench("baseline"),
        bench("prompt", "--system-file", PROMPT),
        ("train", f"{adapter}/adapter_model.safetensors",
         [PYTHON, "scripts/train_qlora.py", *model, "--output", adapter, "--epochs", args.epochs, *extra]),
        bench("adapter", "--adapter", adapter),
        bench("adapter-prompt", "--adapter", adapter, "--system-file", PROMPT),
        demo("baseline"),
        demo("prompt", "--system-file", PROMPT),
        demo("adapter", "--adapter", adapter),
        demo("adapter-prompt", "--adapter", adapter, "--system-file", PROMPT),
        syco("baseline"),
        syco("prompt", "--system-file", PROMPT),
        syco("adapter", "--adapter", adapter),
        syco("adapter-prompt", "--adapter", adapter, "--system-file", PROMPT),
        ("report", None, [PYTHON, "scripts/report.py", "--tag", tag, "--out", f"reports/{tag}",
                          "--conditions", "baseline", "prompt", "adapter", "adapter-prompt"]),
    ]

    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    for name, output, command in stages:
        if (args.only and name != args.only) or name in args.skip:
            continue
        if output and (ROOT / output).exists() and name not in args.force and name != args.only:
            print(f"[skip] {name}: {output} exists", flush=True)
            continue
        print(f"[run ] {name}", flush=True)
        started = time.time()
        with (logs / f"{tag}-{name}.log").open("w") as log:
            code = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        minutes = (time.time() - started) / 60
        if code != 0:
            print(f"[FAIL] {name} after {minutes:.1f} min; see logs/{tag}-{name}.log", flush=True)
            return code
        print(f"[done] {name} in {minutes:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
