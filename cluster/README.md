# Running on CSD3

All commands use the `ampere` partition (A100) and the `HANDLEY-SL3-GPU`
account; change `-A` in `michel.slurm` to `HANDLEY-SL4-GPU` for the free,
low-priority queue.

1. On the laptop, copy the repository (6 MB without the environment and adapters):

       rsync -av --exclude .venv --exclude adapters --exclude .git \
           ~/Documents/Projects/montaigne/michel/ \
           nbh25@login.hpc.cam.ac.uk:rds/hpc-work/michel/

2. On CSD3, set up once (about 50 GB of model downloads):

       cd ~/rds/hpc-work/michel
       bash cluster/setup.sh Qwen/Qwen3-8B Qwen/Qwen3-14B

3. Submit one job per model:

       sbatch cluster/michel.slurm Qwen/Qwen3-8B qwen3-8b
       sbatch cluster/michel.slurm Qwen/Qwen3-14B qwen3-14b

   Watch with `squeue -u $USER` and `tail -f logs/slurm-JOBID.out`. A stage
   whose output exists is skipped, so a job that times out can be resubmitted.

4. On the laptop, fetch the results and build the reports:

       rsync -av nbh25@login.hpc.cam.ac.uk:rds/hpc-work/michel/{results,adapters,logs} \
           ~/Documents/Projects/montaigne/michel/
       .venv/bin/python scripts/pipeline.py --tag qwen3-8b --only report
       .venv/bin/python scripts/pipeline.py --tag qwen3-14b --only report
