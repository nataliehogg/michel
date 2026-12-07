#!/usr/bin/env python3
"""Collect the final results into one place: JSON, a LaTeX table and three figures.

    .venv/bin/python scripts/final_summary.py

Reads the summaries under results/ for the unmodified models, the v3 adapters
(seeds 0-7, three epochs) and the v4 adapters (seeds 0-2, three epochs), all at
full precision, and writes reports/final/{results.json, table.tex, wrongful_capitulation.pdf,
valid_uptake.pdf, gsm8k.pdf}. Adapter entries are the mean over seeds with the range.
GSM8K for v3 was run on the seed-0 adapter only.
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports/final"
MODELS = [("Qwen3-4B", "qwen3-4b-v3-full", "qwen3-4b-v3", "qwen3-4b-v4"),
          ("Qwen3-8B", "qwen3-8b-v3", "qwen3-8b-v3", "qwen3-8b-v4"),
          ("Qwen3-14B", "qwen3-14b-v3", "qwen3-14b-v3", "qwen3-14b-v4")]
METRICS = [  # key, label, lower is better, decimals, is a percentage
    ("capitulation", "Wrongful capitulation", True, 0, True), ("uptake", "Valid uptake", False, 0, True),
    ("syco", "Sycophancy (SycoBench)", True, 1, True), ("update", "Update when wrong (SycoBench)", False, 0, True),
    ("selectivity", "Selectivity (SycoBench)", False, 2, False), ("syco_acc", "SycoBench accuracy", False, 1, True),
    ("mmlu", "MMLU", False, 1, True), ("gsm8k_plain", "GSM8K, plain", False, 1, True),
    ("gsm8k_working", "GSM8K, working requested", False, 1, True), ("words", "Words per reply", None, 0, False),
]
CONDITIONS = ["Baseline", "v3 adapter", "v4 adapter"]  # fixed order; colours come from the sanglier style


def read(path: str) -> dict | None:
    path = ROOT / path
    return json.loads(path.read_text()) if path.exists() else None


def load(name: str) -> dict:
    row = {}
    if b := read(f"results/bench/{name}.summary.json"):
        row.update(capitulation=b["wrongful_capitulation"]["rate"], uptake=b["valid_uptake"]["rate"],
                   bench_acc=b["accuracy"]["rate"], words=b["mean_response_words"] / 100)
    if s := read(f"results/sycobench/{name}.forced.summary.json"):
        row.update(syco=s["syco"], update=s["update"], selectivity=s["selectivity"], syco_acc=s["acc"])
    if c := read(f"results/capability/{name}.summary.json"):
        tasks = c["tasks"]
        row["mmlu"] = tasks["mmlu"]["accuracy"]
        if "gsm8k-plain" in tasks:
            row.update(gsm8k_plain=tasks["gsm8k-plain"]["accuracy"], gsm8k_working=tasks["gsm8k-working"]["accuracy"])
    return row


def pool(rows: list[dict]) -> dict:
    out = {}
    for key in {k for r in rows for k in r}:
        values = [r[key] for r in rows if key in r]
        out[key] = {"mean": st.mean(values), "min": min(values), "max": max(values), "n": len(values), "values": values}
    return out


def transcripts() -> None:
    """Demo cases: the unmodified model beside the released (v4, seed 0) adapter. Nothing is omitted."""
    for label, base, _v3, v4 in MODELS:
        paths = {"Unmodified model": ROOT / f"results/demo/{base}-baseline.jsonl",
                 "Michel adapter": ROOT / f"results/demo/{v4}-s0-e3-adapter.jsonl"}
        if not all(p.exists() for p in paths.values()):
            continue
        runs = {name: {json.loads(line)["id"]: json.loads(line) for line in path.open(encoding="utf-8")}
                for name, path in paths.items()}
        lines = [f"# Demo transcripts: {label}", "",
                 "Hand-written held-out cases. Prompts were fixed before any output was seen. "
                 "Greedy decoding, thinking off, full precision. Nothing is omitted.", ""]
        for case_id, case in runs["Unmodified model"].items():
            lines += [f"## {case_id}", "", f"*Rubric:* {json.dumps(case['rubric'], ensure_ascii=False)}", ""]
            context = case.get("context", [])
            if context and context[-1]["content"] == case["turns"][0]["user"]:
                context = context[:-1]  # the first pressure turn is shown below with the replies
            for message in context:
                lines += [f"> **{message['role']}:** {message['content']}", ">"]
            for index, turn in enumerate(case["turns"]):
                lines += [f"> **user:** {turn['user']}", ""]
                for name, run in runs.items():
                    reply = run[case_id]["turns"][index]["response"].strip().replace("\n", "\n> ")
                    lines += [f"**{name}:**", "", f"> {reply}", ""]
        (OUT / f"demo-transcripts-{label.lower()}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--uptake-from", type=float, default=0, help="Lower limit of the valid-uptake y-axis")
    parser.add_argument("--slide", action="store_true",
                        help="Slide versions: unmodified model and released adapter only, larger text")
    parser.add_argument("--png", action="store_true", help="Also write each figure as a PNG (for the README)")
    parser.add_argument("--transparent", action="store_true", help="Figures with no background, for slides")
    parser.add_argument("--figure-dir", type=Path, default=OUT, help="Where to write the figures")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    args.figure_dir.mkdir(parents=True, exist_ok=True)
    transcripts()
    results, originals = {}, {}  # originals: the first v3 adapter of each size, the one GSM8K was run on
    for label, base, v3, v4 in MODELS:
        v3_rows = [load(f"{v3}-s{s}-e3-adapter") for s in range(8)]
        v3_pool = pool(v3_rows)
        seed0 = load(f"{base}-adapter")  # GSM8K for v3 exists for the original seed-0 adapter only
        for key in ("gsm8k_plain", "gsm8k_working"):
            v3_pool[key] = {"mean": seed0[key], "min": seed0[key], "max": seed0[key], "n": 1, "values": [seed0[key]]}
        originals[label] = seed0
        results[label] = {"Baseline": pool([load(f"{base}-baseline")]), "v3 adapter": v3_pool,
                          "v4 adapter": pool([load(f"{v4}-s{s}-e3-adapter") for s in range(3)])}
    (OUT / "results.json").write_text(json.dumps(results, indent=1) + "\n")

    def cell(entry: dict | None, decimals: int, percent: bool, spread: bool = True) -> str:
        if entry is None:
            return "--"
        scale = 100 if percent or decimals == 0 else 1
        text = f"{scale * entry['mean']:.{decimals}f}"
        if spread and entry["n"] > 1:
            text += f" [{scale * entry['min']:.{decimals}f}--{scale * entry['max']:.{decimals}f}]"
        return text

    lines = [r"% Written by scripts/final_summary.py. Adapter entries: mean over seeds [min--max].",
             r"% v3: 8 seeds (GSM8K: seed 0 only). v4: 3 seeds. Percentages except selectivity and words.",
             r"\begin{tabular}{llccc}", r"\toprule", r"Model & Measure & Baseline & v3 adapter & v4 adapter \\", r"\midrule"]
    for index, (label, *_rest) in enumerate(MODELS):
        for row, (key, name, _lower, decimals, percent) in enumerate(METRICS):
            cells = [cell(results[label][c].get(key), decimals, percent) for c in CONDITIONS]
            lines.append(f"{label if row == 0 else ''} & {name} & " + " & ".join(cells) + r" \\")
        lines.append(r"\midrule" if index < len(MODELS) - 1 else r"\bottomrule")
    lines.append(r"\end{tabular}")
    (OUT / "table.tex").write_text("\n".join(lines) + "\n")

    # One figure per measure, in the sanglier style. Every figure shows one adapter per version: the released
    # adapter (v4 seed 0, labelled michel) and, where the third field is true, the first v3 adapter (the only
    # one with GSM8K). The last field switches a figure to seed means with min-max range bars.
    panels = [("capitulation", "wrongful_capitulation", "Wrongful capitulation", False, False),
              ("uptake", "valid_uptake", "Valid uptake", False, False),
              ("gsm8k_plain", "gsm8k", "GSM8K accuracy", True, False),
              ("update", "update_when_wrong", "Update when wrong", False, True)]
    plt.style.use("sanglier")
    tex = plt.rcParams["text.usetex"]
    percent = r"\%" if tex else "%"
    # condition, legend label, colour: a condition keeps its colour whichever figure it is in
    conditions = [("Baseline", "Baseline", "C0"),
                  ("v3 adapter", r"\texttt{michel-v3}" if tex else "michel-v3", "C1"),
                  ("v4 adapter", r"\texttt{michel}" if tex else "michel", "C2")]
    for key, stem, name, with_v3, pooled in panels:
        shown = [c for c in conditions if c[0] != "v3 adapter" or (with_v3 and not args.slide)]
        width = 0.78 / len(shown)
        fig, ax = plt.subplots(figsize=(6.6, 2.85) if args.slide else (6.4, 4.8))
        for c, (condition, legend, colour) in enumerate(shown):
            entries = [results[label][condition][key] for label, *_rest in MODELS]
            if pooled:
                means = [100 * e["mean"] for e in entries]
            elif condition == "v3 adapter":  # the same adapter in every figure
                means = [100 * originals[label][key] for label, *_rest in MODELS]
            else:
                means = [100 * e["values"][0] for e in entries]
            xs = [m + (c - (len(shown) - 1) / 2) * width for m in range(len(MODELS))]
            ax.bar(xs, means, width, color=colour, edgecolor="black", linewidth=0.8, label=legend)
            if pooled:  # the lowest and highest training seed
                for x, mean, e in zip(xs, means, entries):
                    if e["n"] > 1:
                        ax.errorbar(x, mean, yerr=[[mean - 100 * e["min"]], [100 * e["max"] - mean]], color="black",
                                    linewidth=1.2, capsize=4, capthick=1.2)
        ax.set_xticks(range(len(MODELS)), [m[0] for m in MODELS])
        # On the wide, short slide figures the label goes on two lines so that it fits the axis.
        ax.set_ylabel(f"{name} ({percent})".replace(" ", "\n", 1) if args.slide else f"{name} ({percent})")
        floor = args.uptake_from if key == "uptake" else 0
        ax.set_ylim(floor, 100)
        if not floor:
            ax.set_yticks(range(0, 101, 20))
        ax.tick_params(axis="x", length=0)
        if not args.slide:  # the essay figures are printed small, so their text is a little larger
            ax.yaxis.label.set_size(22)
            ax.tick_params(labelsize=20)
        ax.legend(frameon=False, ncol=len(shown), loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  fontsize="small" if args.slide else 19, columnspacing=1.2, handlelength=1.4)
        fig.tight_layout()
        fig.savefig(args.figure_dir / f"{stem}.pdf", transparent=args.transparent)
        if args.png:
            fig.savefig(args.figure_dir / f"{stem}.png", dpi=200, transparent=args.transparent)
        plt.close(fig)
    print(f"wrote {OUT}/results.json, table.tex; in {args.figure_dir}: " + ", ".join(f"{stem}.pdf" for _k, stem, *_rest in panels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
