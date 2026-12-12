#!/usr/bin/env bash
# Slurm worker for the Dream-Coder baseline (one GPU). Submit from the repo root, e.g.:
#   sbatch scripts/worker.sbatch [prefix] [kind ...]
# Default: the shared preemptible partition, which only uses idle GPUs and never preempts anyone else's job
# (ours may be preempted; --requeue restarts it and the claims let it resume). Do not switch to part-skva:
# there a job preempts other users' guest jobs.
# More jobs = more workers; each claims problems independently. Logs: logs/slurm-<jobid>.out
#SBATCH --job-name=dcoder-base
#SBATCH --partition=part-preempt
#SBATCH --account=acct-skva
#SBATCH --qos=qos-preempt
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --requeue
#SBATCH --output=logs/slurm-%j.out
exec scripts/work.sh "$@"
