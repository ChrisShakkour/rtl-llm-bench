# Source before running anything here:   source env.sh
# Activates .venv and puts the EDA tools from scripts/setup_env.sh (Yosys, Verilator, Icarus) on PATH.
_rtlbench_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ ! -f "$_rtlbench_root/.venv/bin/activate" ]; then
  echo "env.sh: no .venv here, run scripts/setup_env.sh first" >&2
  return 1 2>/dev/null || exit 1
fi
source "$_rtlbench_root/.venv/bin/activate"
# Appended, so the venv's python stays first (oss-cad-suite carries its own python3). Icarus 12 comes before
# oss-cad-suite's newer Icarus, and RTLBENCH_EDA_BIN pins it for scoring.
for _d in "$_rtlbench_root/tools/icarus12/bin" "$_rtlbench_root/tools/oss-cad-suite/bin"; do
  case ":$PATH:" in *":$_d:"*) ;; *) export PATH="$PATH:$_d" ;; esac
done
export RTLBENCH_EDA_BIN="$_rtlbench_root/tools/icarus12/bin"
export PYTHONPATH="$_rtlbench_root${PYTHONPATH:+:$PYTHONPATH}"
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
unset _rtlbench_root _d
