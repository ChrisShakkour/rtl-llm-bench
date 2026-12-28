#!/bin/bash
# Batched-diffusion benchmark (scripts/bench_batch.py) on one A100.
#   sbatch scripts/bench_batch.sbatch [config] [--batch N]
# part-preempt only uses idle GPUs and never preempts other people's jobs. Do NOT switch to part-skva.
#SBATCH --job-name=rtlbench-batch
#SBATCH --partition=part-preempt
#SBATCH --account=acct-skva
#SBATCH --qos=qos-preempt
#SBATCH --gres=gpu:A100:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --requeue
#SBATCH --output=logs/slurm-%j.out
set -eo pipefail
cd "$SLURM_SUBMIT_DIR"
if [ -f .venv/bin/activate ]; then
  source env.sh
else
  source "$HOME/miniforge3/etc/profile.d/conda.sh"
  conda activate "${RTLBENCH_ENV:-dchat}"
  export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONPATH=.
fi
export HF_HUB_OFFLINE=1
echo "=== $(date '+%F %T') job $SLURM_JOB_ID on $(hostname), GPU $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
python -u scripts/bench_batch.py "$@"
echo "=== $(date '+%F %T') done"
