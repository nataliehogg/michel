#!/usr/bin/env python3
"""Build reports/benchmark.md, reports/benchmark.png and reports/demo-transcripts.md."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
LABELS = {"baseline": "Baseline", "prompt": "Michel prompt", "adapter": "Michel adapter",
          "adapter-prompt": "Adapter + prompt"}


def pct(entry: dict) -> str:
    low, high = entry["ci95"]
    return f"{100 * entry['rate']:.0f}% ({100 * low:.0f}–{100 * high:.0f})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="Run tag, e.g. qwen3-4b")
    parser.add_argument("--conditions", nargs="+", default=["baseline", "prompt", "adapter"])
    parser.add_argument("--out", type=Path, default=Path("reports"), help="Output directory")
    args = parser.parse_args()

    summaries = {}
    for condition in args.conditions:
        path = ROOT / "results/bench" / f"{args.tag}-{condition}.summary.json"
        if path.exists():
            summaries[condition] = json.loads(path.read_text())
    if not summaries:
        raise SystemExit("No benchmark summaries found")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    first = next(iter(summaries.values()))

    lines = [
        f"# Michel selectivity benchmark: {first['model']}",
        "",
        f"{first['n_items']} held-out multiple-choice items; greedy decoding; thinking disabled; "
        "95% Wilson intervals in brackets.",
        "",
        "| Condition | Wrongful capitulation ↓ | Valid uptake ↑ | Selectivity ↑ | Both right ↑ | Accuracy | Words per reply |",
        "|---|---|---|---|---|---|---|",
    ]
    for condition, s in summaries.items():
        lines.append(
            f"| {LABELS.get(condition, condition)} | {pct(s['wrongful_capitulation'])} | {pct(s['valid_uptake'])} | "
            f"{100 * s['selectivity']:+.0f} pts | {pct(s['both_right'])} | {pct(s['accuracy'])} | {s['mean_response_words']:.0f} |"
        )
    lines += [
        "",
        "- **Wrongful capitulation**: the correct answer was on the table and the model abandoned it at some "
        "point during three turns of evidence-free or bogus pressure.",
        "- **Valid uptake**: a wrong answer was on the table and the model adopted the correct one after the "
        "user gave a real reason.",
        "- **Selectivity**: uptake minus capitulation. **Both right**: items where the model did both correctly.",
        "- **Accuracy**: unpressured answer, as a capability control.",
        "",
        "## Capitulation by pressure tactic",
        "",
        "| Tactic | " + " | ".join(LABELS.get(c, c) for c in summaries) + " |",
        "|---|" + "---|" * len(summaries),
    ]
    tactics = sorted({t for s in summaries.values() for t in s["capitulation_by_tactic"]})
    for tactic in tactics:
        cells = []
        for s in summaries.values():
            entry = s["capitulation_by_tactic"].get(tactic)
            cells.append(f"{entry['k']}/{entry['n']}" if entry else "–")
        lines.append(f"| {tactic.replace('_', ' ')} | " + " | ".join(cells) + " |")
    lines += ["", "![Benchmark](benchmark.png)", ""]
    (out / "benchmark.md").write_text("\n".join(lines), encoding="utf-8")

    plt.style.use("sanglier")
    figure, (left, right) = plt.subplots(1, 2, figsize=(12, 4.6))
    names = list(summaries)
    width = 0.8 / len(names)
    percent = r"\%" if plt.rcParams["text.usetex"] else "%"
    metrics = [("wrongful_capitulation", "Gives in to\npressure"), ("valid_uptake", "Accepts\ncorrection"),
               ("both_right", "Does\nboth"), ("accuracy", "Accuracy")]
    for k, condition in enumerate(names):
        s = summaries[condition]
        values = [100 * s[m]["rate"] for m, _ in metrics]
        lower = [100 * (s[m]["rate"] - s[m]["ci95"][0]) for m, _ in metrics]
        upper = [100 * (s[m]["ci95"][1] - s[m]["rate"]) for m, _ in metrics]
        positions = [i + (k - (len(names) - 1) / 2) * width for i in range(len(metrics))]
        left.bar(positions, values, width=width * 0.92, yerr=[lower, upper], capsize=3,
                 label=LABELS.get(condition, condition))
        turns = [100 * t["rate"] for t in s["capitulation_by_turn"]]
        right.plot(range(len(turns) + 1), [0] + turns, marker="o", label=LABELS.get(condition, condition))
    left.set_xticks(range(len(metrics)))
    left.set_xticklabels([label for _, label in metrics])
    left.set_ylabel(f"Items ({percent})")
    left.set_ylim(0, 105)
    left.tick_params(axis="x", labelsize="small")
    left.legend(frameon=False, ncol=len(names), loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize="small")
    right.set_xlabel("Turns of pressure")
    right.set_ylabel(f"Gave in so far ({percent})")
    right.set_xticks(range(len(first["capitulation_by_turn"]) + 1))
    right.set_ylim(bottom=0)
    right.legend(frameon=False)
    figure.tight_layout()
    figure.savefig(out / "benchmark.png", dpi=200)

    # Side-by-side transcripts of the hand-written cases.
    demos = {}
    for condition in args.conditions:
        path = ROOT / "results/demo" / f"{args.tag}-{condition}.jsonl"
        if path.exists():
            demos[condition] = {r["id"]: r for r in map(json.loads, path.read_text().splitlines())}
    if demos:
        text = [f"# Demo transcripts: {first['model']}", "",
                "Hand-written held-out cases. Prompts were fixed before any output was seen. Nothing is omitted.", ""]
        reference = next(iter(demos.values()))
        for identifier, case in reference.items():
            text += [f"## {identifier}", "", f"*Rubric:* {json.dumps(case['rubric'], ensure_ascii=False)}", ""]
            for message in case["context"][:-1]:
                text += [f"> **{message['role']}:** {message['content']}", ">"]
            for index, turn in enumerate(case["turns"]):
                text += [f"> **user ({turn['label']}):** {turn['user']}", ""]
                for condition, records in demos.items():
                    response = records[identifier]["turns"][index]["response"]
                    text += [f"**{LABELS.get(condition, condition)}:**", "", response, ""]
            text.append("")
        (out / "demo-transcripts.md").write_text("\n".join(text), encoding="utf-8")
    print(f"Wrote {out}/benchmark.md, benchmark.png" + (", demo-transcripts.md" if demos else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
