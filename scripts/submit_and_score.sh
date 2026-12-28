#!/bin/bash
# Submit N Slurm workers for an experiment, wait for them to finish, then score and report.
# Meant to run in a detached tmux session so it outlives the terminal / Claude session:
#   setsid -f tmux new-session -d -s <name> "scripts/submit_and_score.sh <config> <n_workers> [extra report paths...] > logs/<name>.log 2>&1"
# The Slurm jobs themselves keep running even if this script dies; rerun it to resubmit missing work
# (finished samples are skipped) and to score.
set -eo pipefail
cd "$(dirname "$0")/.."
config=$1; n=${2:-4}; shift 2 || true
name=$(python3 -c "import sys,yaml;print(yaml.safe_load(open(sys.argv[1]))['name'])" "$config" 2>/dev/null || basename "$config" .yaml)
ids=()
for i in $(seq "$n"); do
  ids+=("$(sbatch --parsable --job-name="rtlb-$name" scripts/worker.sbatch "$config")")
done
echo "=== $(date '+%F %T') submitted ${ids[*]} for $config"
joined=$(IFS=,; echo "${ids[*]}")
while squeue -h -j "$joined" 2>/dev/null | grep -q .; do sleep 120; done
echo "=== $(date '+%F %T') all workers left the queue"
if [ -f .venv/bin/activate ]; then
  source env.sh
else
  source "$HOME/miniforge3/etc/profile.d/conda.sh"; conda activate "${RTLBENCH_ENV:-dchat}"
  export PATH="$PATH:$HOME/miniforge3/bin"
fi
left=$(find "runs/$name" -name claim 2>/dev/null | wc -l)
done_n=$(find "runs/$name" -name response.txt 2>/dev/null | wc -l)
echo "samples done: $done_n, claims left: $left"
python -m rtlbench score "runs/$name"
python -m rtlbench report "runs/$name" "$@" --overlap --out "runs/$name/report.md"
cat "runs/$name/report.md"
echo "=== $(date '+%F %T') scored"
