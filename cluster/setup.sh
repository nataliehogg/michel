#!/bin/bash
# One-off setup on a CSD3 login node. Run from the repository root:
#     bash cluster/setup.sh Qwen/Qwen3-8B Qwen/Qwen3-14B
# Creates .venv with the same package versions as the laptop and downloads the
# models, so the compute job needs no network access.
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HOME="${HF_HOME:-$HOME/rds/hpc-work/hf-cache}"

if ! command -v uv >/dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi
[ -d .venv ] || uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python \
    torch==2.15.0 transformers==5.22.2 peft==0.21.2 bitsandbytes==0.50.2 \
    accelerate==1.15.0 datasets==5.2.0 huggingface_hub==2.4.0 matplotlib==3.11.2

for model in "$@"; do
    .venv/bin/python -c "import sys; from huggingface_hub import snapshot_download; print(snapshot_download(sys.argv[1]))" "$model"
done
du -sh "$HF_HOME"
echo "Setup finished."
