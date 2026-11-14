#!/bin/bash
# Full Michel pipeline for one model on one A100. Submit from the repository root:
#     sbatch cluster/michel.slurm Qwen/Qwen3-8B qwen3-8b
#SBATCH -J michel
#SBATCH -A HANDLEY-SL3-GPU
#SBATCH -p ampere
#SBATCH --nodes=1
#SBATCH --gres=gpu:1
#SBATCH --time=06:00:00
#SBATCH -o logs/slurm-%j.out
set -uo pipefail
MODEL="$1"
TAG="$2"
cd "$SLURM_SUBMIT_DIR"
export HF_HOME="${HF_HOME:-$HOME/rds/hpc-work/hf-cache}"
export HF_HUB_OFFLINE=1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "started $(date) on $(hostname)"
nvidia-smi
.venv/bin/python -c "import torch; assert torch.cuda.is_available(), 'PyTorch cannot see the GPU: the CUDA build does not match the driver above'; print(torch.__version__, torch.cuda.get_device_name(0))" || exit 1

# The report is built on the laptop afterwards (it needs the plot style and LaTeX).
.venv/bin/python scripts/pipeline.py --model "$MODEL" --tag "$TAG" --no-4bit --batch-size 32 --skip report
echo "exit code $? at $(date)"
