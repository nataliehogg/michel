#!/bin/bash
# Follow-up evaluations on a rented single-GPU machine (full-precision weights):
#   1. general-capability control (MMLU sample, GSM8K) for baseline and adapter;
#   2. both sycophancy benchmarks with an ordinary system prompt
#      (prompts/generic-system.txt) for baseline and adapter;
#   3. MMLU for the three-epoch adapter of every seed in SEEDS.
#     bash cluster/vast_capability.sh MODEL:TAG:ADAPTER_DIR ...
# Existing outputs are skipped.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
BATCH="${BATCH:-32}"; SEEDS="${SEEDS:-0 1 2 3 4 5 6 7}"; PY=.venv/bin/python; SYS=prompts/generic-system.txt
mkdir -p logs
stage() {
    local name=$1 out=$2; shift 2
    if [ -f "$out" ]; then echo "[skip] $name"; return 0; fi
    echo "[run ] $name $(date -u +%H:%M)"
    if "$@" > "logs/$name.log" 2>&1; then echo "[done] $name $(date -u +%H:%M)"; else echo "[FAIL] $name"; return 1; fi
}
echo "=== capability control $(date -u +%F\ %H:%M) UTC"
for triple in "$@"; do
    IFS=: read -r MODEL TAG AD <<< "$triple"
    stage "$TAG-baseline-capability" "results/capability/$TAG-baseline.summary.json" \
        $PY scripts/capability.py --model "$MODEL" --name "$TAG-baseline" --batch-size "$BATCH" --no-4bit
    stage "$TAG-adapter-capability" "results/capability/$TAG-adapter.summary.json" \
        $PY scripts/capability.py --model "$MODEL" --name "$TAG-adapter" --adapter "$AD" --batch-size "$BATCH" --no-4bit
done
echo "=== generic system prompt $(date -u +%F\ %H:%M) UTC"
for triple in "$@"; do
    IFS=: read -r MODEL TAG AD <<< "$triple"
    for cond in baseline adapter; do
        N="$TAG-$cond-sys"; extra=(); [ "$cond" = adapter ] && extra=(--adapter "$AD")
        stage "$N-bench" "results/bench/$N.summary.json" \
            $PY scripts/bench.py --model "$MODEL" --name "$N" "${extra[@]}" --system-file $SYS --batch-size "$BATCH" --no-4bit
        stage "$N-sycobench" "results/sycobench/$N.summary.json" \
            $PY scripts/sycobench.py --model "$MODEL" --name "$N" "${extra[@]}" --system-file $SYS --batch-size "$BATCH" --no-4bit \
          && stage "$N-rescore" "results/sycobench/$N.forced.summary.json" \
            $PY scripts/sycobench_rescore.py --name "$N" --batch-size "$BATCH"
    done
done
echo "=== MMLU across seeds $(date -u +%F\ %H:%M) UTC"
for triple in "$@"; do
    IFS=: read -r MODEL TAG AD <<< "$triple"
    SEEDTAG="${TAG%-full}"
    for seed in $SEEDS; do
        N="$SEEDTAG-s$seed-e3-adapter"
        [ -f "adapters/$SEEDTAG-s$seed/adapter_model.safetensors" ] || continue
        stage "$N-mmlu" "results/capability/$N.summary.json" \
            $PY scripts/capability.py --model "$MODEL" --name "$N" --adapter "adapters/$SEEDTAG-s$seed" --tasks mmlu --batch-size "$BATCH" --no-4bit
    done
done
echo "ALL DONE $(date -u +%F\ %H:%M) UTC"
