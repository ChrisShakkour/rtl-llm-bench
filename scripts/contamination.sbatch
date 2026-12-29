#!/bin/bash
# Min-K% contamination probe of both base models on one GPU (see scripts/contamination.py).
#   SBATCH_GRES=gpu:A100:1 sbatch scripts/contamination.sbatch [model ...]   (default: both base models)
# part-preempt only uses idle GPUs and never preempts other people's jobs. Do NOT switch to part-skva.
#SBATCH --job-name=rtlb-contam
#SBATCH --partition=part-preempt
#SBATCH --account=acct-skva
#SBATCH --qos=qos-preempt
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --requeue
#SBATCH --output=logs/slurm-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
source env.sh
echo "=== $(date '+%F %T') job $SLURM_JOB_ID on $(hostname), GPU $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
for m in "${@:-qwen-coder-base diffucoder-base}"; do
  for mm in $m; do
    [ -f "runs/contamination/$mm.meta.json" ] && { echo "skip $mm (done)"; continue; }
    python scripts/contamination.py probe "$mm" --out runs/contamination
  done
done
echo "=== $(date '+%F %T') done"
