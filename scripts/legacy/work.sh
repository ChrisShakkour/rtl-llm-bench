#!/usr/bin/env bash
# Work-queue worker for the given prompt sets, in order (default: all three).
# Run any number of these at once (local tmux, Slurm jobs); they share the run dirs through claim files.
# Usage: [MODEL=qwen-coder] scripts/work.sh [run-name-prefix] [kind ...]      kinds: verilog_eval agent code_only
# MODEL is a generate.py --model name (default dreamcoder). GEN_ARGS adds generate.py options,
# e.g. GEN_ARGS="--max-new-tokens 1024 --temperature 0.5".
# Scoring is separate: scripts/score.py runs/<prefix>_<kind>
set -uo pipefail
cd "$(dirname "$0")/.."
prefix=${1:-dreamcoder_768}; shift || true
kinds=("$@"); [ ${#kinds[@]} -eq 0 ] && kinds=(verilog_eval agent code_only)
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate dchat
echo "=== $(date '+%F %T') worker on $(hostname) job=${SLURM_JOB_ID:-local} gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) kinds=${kinds[*]}"
for kind in "${kinds[@]}"; do
  echo "=== $(date '+%F %T') ${prefix}_${kind}"
  python scripts/generate.py --model "${MODEL:-dreamcoder}" --claim ${GEN_ARGS:-} --prompts "prompts/${kind}.jsonl" --run-dir "runs/${prefix}_${kind}" 2>&1 \
    | grep --line-buffered -v -e Warning -e warn_once -e "Loading checkpoint"
done
echo "=== $(date '+%F %T') worker done"
