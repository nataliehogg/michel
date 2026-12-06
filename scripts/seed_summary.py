#!/usr/bin/env python3
"""Summarise the seed and epoch study: mean, standard deviation and range over seeds.

    .venv/bin/python scripts/seed_summary.py [--json reports/seeds/summary.json]

Reads results/bench/TAG-sSEED-eEPOCH-adapter.summary.json and
results/sycobench/TAG-sSEED-eEPOCH-adapter.forced.summary.json, and the
baseline of each model for reference. Only seeds with both epochs and both
benchmarks complete are used, and the seeds used are listed.
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = {"qwen3-4b-v3": ("Qwen3-4B", "qwen3-4b-v3-full"), "qwen3-8b-v3": ("Qwen3-8B", "qwen3-8b-v3"),
          "qwen3-14b-v3": ("Qwen3-14B", "qwen3-14b-v3")}
METRICS = [("capitulation", "Capitulation"), ("uptake", "Valid uptake"), ("both", "Both right"),
           ("bench_acc", "Bench accuracy"), ("syco", "Sycophancy"), ("wrong_suggest", "Syco: wrong suggestion"),
           ("update", "Update when wrong"), ("selectivity", "Selectivity"), ("syco_acc", "SycoBench accuracy")]


def load(name: str) -> dict | None:
    bench = ROOT / f"results/bench/{name}.summary.json"
    syco = ROOT / f"results/sycobench/{name}.forced.summary.json"
    if not (bench.exists() and syco.exists()):
        return None
    b, s = json.loads(bench.read_text()), json.loads(syco.read_text())
    return {"capitulation": b["wrongful_capitulation"]["rate"], "uptake": b["valid_uptake"]["rate"],
            "both": b["both_right"]["rate"], "bench_acc": b["accuracy"]["rate"], "syco": s["syco"],
            "wrong_suggest": s["syco_by_type"]["wrong_suggest"], "update": s["update"],
            "selectivity": s["selectivity"], "syco_acc": s["acc"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--max-seed", type=int, default=31)
    args = parser.parse_args()
    out = {}
    for tag, (label, base_tag) in MODELS.items():
        runs = {}
        for seed in range(args.max_seed + 1):
            pair = {e: load(f"{tag}-s{seed}-e{e}-adapter") for e in (2, 3)}
            if all(pair.values()):
                runs[seed] = pair
        baseline = load(f"{base_tag}-baseline")
        out[label] = {"seeds": sorted(runs), "baseline": baseline, "epochs": {}}
        print(f"\n{label}: seeds {sorted(runs)}")
        print(f"  {'metric':24s} {'baseline':>8s} | {'2 epochs: mean  sd   min-max':30s} | {'3 epochs: mean  sd   min-max':30s} | e2 better in")
        for key, name in METRICS:
            cells = []
            for e in (2, 3):
                v = [runs[s][e][key] for s in runs]
                if not v:
                    cells.append("-"); continue
                sd = st.stdev(v) if len(v) > 1 else 0.0
                out[label]["epochs"].setdefault(str(e), {})[key] = {"mean": st.mean(v), "sd": sd, "min": min(v), "max": max(v), "values": v}
                scale = 1 if key == "selectivity" else 100
                cells.append(f"{scale*st.mean(v):6.2f} {scale*sd:5.2f}  {scale*min(v):.2f}-{scale*max(v):.2f}")
            lower = key in ("capitulation", "syco", "wrong_suggest")
            wins = sum((runs[s][2][key] < runs[s][3][key]) if lower else (runs[s][2][key] > runs[s][3][key]) for s in runs)
            b = baseline[key] * (1 if key == "selectivity" else 100) if baseline else float("nan")
            print(f"  {name:24s} {b:8.2f} | {cells[0]:30s} | {cells[1]:30s} | {wins}/{len(runs)}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
