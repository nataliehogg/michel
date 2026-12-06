# Michel: rules for any agent working in this repository

## What the project is

Train a small adapter that makes an open-weight assistant hold a supported
answer under evidence-free pressure and update on a valid correction. See
`README.md` and `docs/project-brief.md`.

## Run it

```bash
.venv/bin/python scripts/pipeline.py --model Qwen/Qwen3-4B --tag qwen3-4b
```

Stages: build → bench ×4 (baseline, prompt, adapter, adapter-prompt, with
training before the adapter ones) → demo ×4 → SycoBench-600 ×4 → report (written to
`reports/TAG/`). A stage is skipped if its output exists. Logs go to `logs/`, results
to `results/`, the report to `reports/`. Use `--no-4bit` on a GPU with enough
memory. To run on a rented GPU, see the scripts in `cluster/`.

## Guardrails

1. **Data firewall.** Never show anything under `eval/` or `results/` to an
   agent or model that writes training data. Training data is written only from
   `data/gen-briefs/train-brief.md` and its addenda (`train-brief-*.md`). Never add multiple-choice items to
   training data.
2. **The benchmark is frozen.** Do not edit `eval/bench/items.jsonl`,
   `eval/demo-cases.jsonl`, `eval/multiturn-cases.jsonl` or anything under `eval/public/`, and do not change
   the templates or scoring in `scripts/bench.py`, after a baseline has been
   run, unless the user asks. If an item's key is wrong, add its id and the
   reason to `eval/bench/excluded.json` and rerun every condition.
3. **Same settings for every condition.** Greedy decoding, thinking disabled,
   same items, same token limit. Never tune anything on the benchmark items.
4. **Report everything.** Never drop a failed case or an unflattering number
   from `reports/`. State the number of items and the intervals.
5. **No spending and no publishing without the user.** Do not rent compute,
   call paid APIs, push to GitHub or upload models or data unless asked.
6. **Use the project environment** at `.venv`, not the shared one.
7. **Training data review.** The v3 training data was human-reviewed on a
   random sample of 60 of 615 conversations (none rejected; 4 December 2026,
   `data/review/`), and model-screened for factual errors in full. Say exactly
   that wherever results are presented; do not describe the data as fully
   human-reviewed. The 91 training conversations added in v4 were human-reviewed
   on a random sample of 21 (none rejected; 6 December 2026) and machine-checked
   for arithmetic. Data added after v4 is unreviewed until the user says otherwise.
