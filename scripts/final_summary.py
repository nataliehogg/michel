#!/usr/bin/env python3
"""Collect the final results into one place: JSON, a LaTeX table, a figure and a results sheet.

    .venv/bin/python scripts/final_summary.py

Reads the summaries under results/ for the unmodified models, the v3 adapters
(seeds 0-7, three epochs) and the v4 adapters (seeds 0-2, three epochs), all at
full precision, and writes reports/final/{results.json, table.tex, figure.pdf,
figure.png}. Adapter entries are the mean over seeds with the range.
GSM8K for v3 was run on the seed-0 adapter only.
"""

from __future__ import annotations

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
# Fixed categorical order (validated: all-pairs CVD separation passes on a white surface).
COLOURS = {"Baseline": "#257de0", "v3 adapter": "#f47230", "v4 adapter": "#00b894"}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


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
    OUT.mkdir(parents=True, exist_ok=True)
    transcripts()
    results = {}
    for label, base, v3, v4 in MODELS:
        v3_rows = [load(f"{v3}-s{s}-e3-adapter") for s in range(8)]
        v3_pool = pool(v3_rows)
        seed0 = load(f"{base}-adapter")  # GSM8K for v3 exists for the original seed-0 adapter only
        for key in ("gsm8k_plain", "gsm8k_working"):
            v3_pool[key] = {"mean": seed0[key], "min": seed0[key], "max": seed0[key], "n": 1, "values": [seed0[key]]}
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
            cells = [cell(results[label][c].get(key), decimals, percent) for c in COLOURS]
            lines.append(f"{label if row == 0 else ''} & {name} & " + " & ".join(cells) + r" \\")
        lines.append(r"\midrule" if index < len(MODELS) - 1 else r"\bottomrule")
    lines.append(r"\end{tabular}")
    (OUT / "table.tex").write_text("\n".join(lines) + "\n")

    panels = [("capitulation", "Wrongful capitulation (lower is better)", "Correct answer abandoned under evidence-free pressure"),
              ("uptake", "Valid uptake (higher is better)", "Wrong answer corrected when given a real reason"),
              ("gsm8k_plain", "GSM8K accuracy (higher is better)", "Maths word problems, asked plainly")]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK})
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.9), sharey=True)
    width, gap = 0.25, 0.02
    for ax, (key, title, subtitle) in zip(axes, panels):
        for m, (label, *_rest) in enumerate(MODELS):
            for c, (condition, colour) in enumerate(COLOURS.items()):
                entry = results[label][condition].get(key)
                if entry is None:
                    continue
                x = m + (c - 1) * (width + gap)
                ax.bar(x, 100 * entry["mean"], width, color=colour, linewidth=0, zorder=2,
                       label=condition if m == 0 else None)
                if entry["n"] > 1:  # one dot per seed, so the spread is visible
                    ax.scatter([x] * entry["n"], [100 * v for v in entry["values"]], s=9, color=INK, alpha=0.55,
                               linewidths=0, zorder=3)
                top = 100 * (entry["max"] if entry["n"] > 1 else entry["mean"])
                ax.text(x, top + 2, f"{100 * entry['mean']:.0f}", ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_xticks(range(len(MODELS)), [m[0] for m in MODELS])
        ax.set_ylim(0, 112); ax.set_yticks(range(0, 101, 25))
        ax.yaxis.grid(True, color=GRID, linewidth=0.8, zorder=0); ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
        ax.set_title(title, loc="left", fontsize=9.5, fontweight="bold", color=INK, pad=16)
        ax.text(0, 1.035, subtitle, transform=ax.transAxes, fontsize=8, color=MUTED)
    axes[0].set_ylabel("Per cent")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.035))
    fig.text(0.995, 0.005, "Bars: mean over training seeds (v3: 8 seeds; v4: 3; GSM8K for v3: 1). Dots: individual seeds.",
             ha="right", va="bottom", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.11, 1, 1))
    fig.savefig(OUT / "figure.pdf"); fig.savefig(OUT / "figure.png", dpi=200)
    print(f"wrote {OUT}/results.json, table.tex, figure.pdf, figure.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
