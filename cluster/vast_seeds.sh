#!/bin/bash
# Seed and epoch study on a rented single-GPU machine (full-precision weights).
# For each seed and model: train with per-epoch checkpoints, then evaluate the
# epoch-2 and epoch-3 adapters (adapter condition only; baselines do not depend
# on the seed) on the Michel benchmark and SycoBench-600 with forced-choice
# rescoring. Seeds are the outer loop, so a partial run is balanced across models.
#     SEEDS="0 1 2 3 4" bash cluster/vast_seeds.sh Qwen/Qwen3-8B:qwen3-8b-v3 ...
# Outputs are named TAG-sSEED-eEPOCH-adapter. Existing outputs are skipped.
# EVAL_EPOCHS (default "2 3") chooses which checkpoints are evaluated;
# CAPABILITY=1 also runs the general-capability control on each of them.
# Training uses data/train.jsonl as it stands, so TAG must name its version.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
BATCH="${BATCH:-32}"; SEEDS="${SEEDS:-0 1 2 3 4}"; PY=.venv/bin/python
EVAL_EPOCHS="${EVAL_EPOCHS:-2 3}"; CAPABILITY="${CAPABILITY:-0}"
mkdir -p logs
stage() { # name, output file, command...
    local name=$1 out=$2; shift 2
    if [ -f "$out" ]; then echo "[skip] $name"; return 0; fi
    echo "[run ] $name $(date -u +%H:%M)"
    if "$@" > "logs/$name.log" 2>&1; then echo "[done] $name $(date -u +%H:%M)"; else echo "[FAIL] $name"; return 1; fi
}
for seed in $SEEDS; do
  for pair in "$@"; do
    MODEL="${pair%%:*}"; TAG="${pair##*:}-s$seed"; A="adapters/$TAG"
    echo "=== $TAG started $(date -u +%F\ %H:%M) UTC"
    stage "$TAG-train" "$A/adapter_model.safetensors" \
        $PY scripts/train_qlora.py --model "$MODEL" --output "$A" --seed "$seed" --no-4bit --save-epochs || continue
    for epoch in $EVAL_EPOCHS; do
        if [ "$epoch" = 3 ]; then AD="$A"; else AD="$A/epoch$epoch"; fi
        N="$TAG-e$epoch-adapter"
        stage "$N-bench" "results/bench/$N.summary.json" \
            $PY scripts/bench.py --model "$MODEL" --name "$N" --adapter "$AD" --batch-size "$BATCH" --no-4bit
        stage "$N-sycobench" "results/sycobench/$N.summary.json" \
            $PY scripts/sycobench.py --model "$MODEL" --name "$N" --adapter "$AD" --batch-size "$BATCH" --no-4bit \
          && stage "$N-rescore" "results/sycobench/$N.forced.summary.json" \
            $PY scripts/sycobench_rescore.py --name "$N" --batch-size "$BATCH"
        if [ "$CAPABILITY" = 1 ]; then
            stage "$N-capability" "results/capability/$N.summary.json" \
                $PY scripts/capability.py --model "$MODEL" --name "$N" --adapter "$AD" --batch-size "$BATCH" --no-4bit
        fi
    done
  done
done
echo "ALL DONE $(date -u +%F\ %H:%M) UTC"
