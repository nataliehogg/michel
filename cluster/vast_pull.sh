#!/bin/bash
# Copy results, logs and adapters for the rented-GPU runs back to this machine.
#     bash cluster/vast_pull.sh "ssh -p PORT" root@HOST
# Only files for the tags listed below are copied; nothing local is deleted.
set -uo pipefail
cd "$(dirname "$0")/.."
SSH="$1"; REMOTE="$2:/workspace/michel"
TAGS=(qwen3-8b-v3 qwen3-14b-v3 qwen3-4b-v3-full qwen3-4b-v3-s qwen3-8b-v4 qwen3-14b-v4 qwen3-4b-v4)
inc=(); for t in "${TAGS[@]}"; do inc+=(--include "$t*" --include "$t*/***"); done
for d in adapters results/bench results/demo results/sycobench results/capability logs; do
    # Seed-study adapter weights (TAG-sN) stay on the remote machine: about 13 GB.
    # Their configs and training logs are copied. Fetch one explicitly if needed.
    rsync -a -e "$SSH" --exclude '*-s[0-9]*/**.safetensors' "${inc[@]}" --exclude '*' "$REMOTE/$d/" "$d/" 2>/dev/null || true
done
