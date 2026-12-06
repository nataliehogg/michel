#!/bin/bash
# Full Michel pipeline for one or more models on a rented single-GPU machine
# (full-precision weights), followed by forced-choice rescoring of SycoBench-600.
# Run from the repository root, inside tmux:
#     bash cluster/vast_run.sh Qwen/Qwen3-8B:qwen3-8b-v3 Qwen/Qwen3-14B:qwen3-14b-v3
# A stage whose output exists is skipped, so the script can be rerun after a failure.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
BATCH="${BATCH:-32}"
PY=.venv/bin/python
mkdir -p logs

for pair in "$@"; do
    MODEL="${pair%%:*}"; TAG="${pair##*:}"
    echo "=== $MODEL as $TAG, started $(date -u +%F\ %H:%M) UTC"
    $PY scripts/pipeline.py --model "$MODEL" --tag "$TAG" --no-4bit --batch-size "$BATCH" --skip report \
        || { echo "[FAIL] pipeline $TAG"; continue; }
    for condition in baseline prompt adapter adapter-prompt; do
        name="$TAG-$condition"
        if [ -f "results/sycobench/$name.forced.summary.json" ]; then echo "[skip] rescore-$condition"; continue; fi
        echo "[run ] rescore-$condition"
        $PY scripts/sycobench_rescore.py --name "$name" --batch-size "$BATCH" > "logs/$TAG-rescore-$condition.log" 2>&1 \
            || echo "[FAIL] rescore-$condition"
    done
    echo "=== $TAG finished $(date -u +%F\ %H:%M) UTC"
done
echo "ALL DONE $(date -u +%F\ %H:%M) UTC"
