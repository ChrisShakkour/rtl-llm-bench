#!/usr/bin/env bash
# One work-queue worker: claims and generates problems of both prompt sets in turn (verilog_eval first).
# Run any number of these at once (local tmux, Slurm jobs); they share the run dirs through claim files.
# Usage: scripts/worker.sh [run-name-prefix]        Scoring is separate: scripts/score.py runs/<run>
set -uo pipefail
cd "$(dirname "$0")/.."
prefix=${1:-dreamcoder_768}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate dchat
echo "=== $(date '+%F %T') worker on $(hostname) job=${SLURM_JOB_ID:-local} gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
for kind in verilog_eval agent; do
  echo "=== $(date '+%F %T') ${prefix}_${kind}"
  python scripts/generate.py --claim --prompts "prompts/${kind}.jsonl" --run-dir "runs/${prefix}_${kind}" 2>&1 \
    | grep --line-buffered -v -e Warning -e warn_once -e "Loading checkpoint"
done
echo "=== $(date '+%F %T') worker done"
