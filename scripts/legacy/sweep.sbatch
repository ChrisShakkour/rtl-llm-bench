#!/usr/bin/env bash
# Slurm worker for scripts/sweep.py (one GPU). Shared preemptible partition: only uses idle GPUs and never
# preempts anyone else's job; a requeued job resumes through the claim files. Submit from the repo root:
#   sbatch scripts/sweep.sbatch [sweep.py args]
#SBATCH --job-name=dcoder-sweep
#SBATCH --partition=part-preempt
#SBATCH --account=acct-skva
#SBATCH --qos=qos-preempt
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --requeue
#SBATCH --output=logs/slurm-%j.out
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate dchat
echo "=== $(date '+%F %T') sweep worker on $(hostname) job=$SLURM_JOB_ID gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
python scripts/sweep.py "$@" 2>&1 | grep --line-buffered -v -e Warning -e warn_once -e "Loading checkpoint"
