#!/bin/bash
# One generation worker on a Slurm GPU. Start as many as you like; they share the work through claim files.
#   sbatch scripts/worker.sbatch configs/experiments/<x>.yaml [--model M ...] [--runs GLOB]
# part-preempt only uses idle GPUs and never preempts other people's jobs. Do NOT switch to part-skva:
# its jobs preempt other users' guest jobs.
#SBATCH --job-name=rtlbench
#SBATCH --partition=part-preempt
#SBATCH --account=acct-skva
#SBATCH --qos=qos-preempt
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --requeue
#SBATCH --output=logs/slurm-%j.out
set -euo pipefail
# A private Ollama port per job, so an Ollama server of someone else on the same node is never used.
export OLLAMA_URL="http://127.0.0.1:$((20000 + SLURM_JOB_ID % 20000))"
echo "=== $(date '+%F %T') job $SLURM_JOB_ID on $(hostname), GPU $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
exec scripts/worker.sh "$@"
