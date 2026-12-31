# rtl-llm-bench

Autoregressive and diffusion LLMs on RTL generation benchmarks, through one modular flow: the same dataset,
prompt, flow and scoring for every model, so results differ only in the model and its settings.

```
dataset ─▶ prompt ─▶ model backend ─▶ flow ─▶ extract code ─▶ simulate vs. reference ─▶ classify ─▶ metrics / report
```

| Part | Where | Now |
|---|---|---|
| Datasets | `rtlbench/datasets/` | verilog-eval v2 spec-to-rtl (156 problems), RTLLM v2.0/v2.1 (45/46 of 50 designs); both read only in place |
| Prompts | `prompts/*.yaml` (templates), `prompts/*.jsonl` (pre-rendered) | `verilog_eval`, `code_only`, `agent` (AtomRTL's) |
| Models | `configs/models.yaml`, `rtlbench/backends/` | HF autoregressive (Qwen2.5-Coder), HF diffusion (Dream, Dream-Coder, DiffuCoder), Ollama (Devstral) |
| Flows | `rtlbench/flows/` | `oneshot` |
| Validation | `rtlbench/validate/` | AtomRTL's extraction + Icarus simulation (`iverilog -g2012`), failure categories; Yosys synthesizability / latch check, port-signature gate, DiffuRTL reward |
| Metrics | `rtlbench/score.py`, `rtlbench/report.py` | pass@k, failure categories, tokens, time; pairwise overlap, per-problem grid |

## Setup

Needs Linux x86-64, Python >= 3.10, an NVIDIA GPU with a CUDA 13 driver and ~16 GB of GPU memory per 7B model
(bf16), and about 15 GB of disk per model. No root access is needed.

```bash
git clone https://github.com/ChrisShakkour/rtl-llm-bench.git && cd rtl-llm-bench
git clone -b fix/prob099-port-names https://github.com/ChrisShakkour/verilog-eval.git ../verilog-eval  # or VERILOG_EVAL_DIR

scripts/setup_env.sh        # once: .venv with the pinned packages (requirements.txt) + tools/oss-cad-suite
source env.sh               # in every new shell: activates .venv, puts yosys / verilator / iverilog on PATH
python scripts/download_models.py diffucoder qwen-coder     # pinned weights into the HF cache (~15 GB each)

python -m rtlbench run configs/experiments/smoke.yaml       # 3 problems: checks GPU, model and simulator
python -m rtlbench score runs/smoke
```

- RTLLM (optional): `git clone https://github.com/hkust-zhiyao/RTLLM.git ../RTLLM` (or `RTLLM_DIR`); main is v2.1,
  `git -C ../RTLLM checkout 9d5f61a` gives v2.0. Runs record the dataset commit (`dataset_commit` in run.json).
- The results use NVlabs verilog-eval main plus one commit that fixes Prob099's testbench port names and prompt
  (branch above); upstream main gives the same numbers except on Prob099.
- `scripts/setup_env.sh` is safe to rerun. `PYTHON=/path/to/python3.12 scripts/setup_env.sh` picks the interpreter.
- Scoring uses Icarus Verilog 12.0 (conda-forge build, installed into `tools/icarus12` by a standalone
  micromamba): verilog-eval's testbenches need Icarus 12, and Icarus 14 rejects them. Yosys and Verilator come from
  oss-cad-suite (GitHub release `OSS_CAD_DATE`, default 2026-12-28) in `tools/oss-cad-suite`. Neither `.venv/` nor
  `tools/` is committed.
- Workers (`scripts/worker.sh`, `scripts/*.sbatch`) source `env.sh` themselves and run offline
  (`HF_HUB_OFFLINE=1`), so download the weights first. The venv and the HF cache must be on a file system the GPU
  nodes can see. Without a `.venv` the scripts fall back to the conda env `dchat` that produced the results.
- Ollama models (`devstral`) need Ollama installed separately (`~/.local/ollama/bin` is on the workers' PATH)
  and `ollama pull <model>`.

## Quick start

```bash
# see what a config expands to
python -m rtlbench run configs/experiments/head_to_head.yaml --dry-run

# generate: any number of workers, local or Slurm, share the work and resume after interruptions
sbatch scripts/worker.sbatch configs/experiments/head_to_head.yaml            # all models in the config
sbatch scripts/worker.sbatch configs/experiments/head_to_head.yaml --model qwen-coder
setsid -f tmux new-session -d -s h2h "scripts/worker.sh configs/experiments/head_to_head.yaml > logs/h2h.log 2>&1"

# score and compare
python -m rtlbench score runs/head_to_head
python -m rtlbench report runs/head_to_head --overlap [--grid] [--out report.md]

# inspect a prompt
python -m rtlbench prompt code_only --problem Prob001_zero
```

## RTLLM

`dataset: {name: rtllm}` loads RTLLM's 50 designs in the order of its own `auto_run.py` (`rtlbench/datasets/rtllm.py`).
The prompt is the design description (task, module name, ports); use the `code_only_top` prompt, which names each
design's module instead of `TopModule` (for verilog-eval it renders exactly like `code_only`). Simulation follows
RTLLM's VCS makefiles on Icarus 12: a `` `timescale 1ns/1ns `` header (VCS `-timescale=1ns/1ns`), the testbench's data
files copied next to it, and pass = the testbench prints "Your Design Passed" (the official script accepts any
"pass" in the output). The module the testbench instantiates is the one named in the description, which differs
from the folder or file name for some designs (e.g. `multi_pipe_4bit`, `adder_pipe_64bit`).

The checked-out commit decides the version; results here use **v2.0** (9d5f61a), as in published work. All included
references (45 on v2.0, 46 on v2.1) pass their testbenches, the Yosys path and the port gate (`tests/test_rtllm.py`).
A design whose description names a module the testbench does not instantiate is excluded: on v2.0 that is
`freq_divbyeven` (the description asks for `freq_diveven`; v2.1 fixes it). Four more are excluded by default (`dataset: {name: rtllm, include_unsupported: true}` keeps them) because Icarus 12 cannot run them
faithfully: `radix2_div` (its reference fails its own testbench under Icarus, 3/8), `clkgenerator` (testbench race:
it samples `clk` in the time step the design toggles it), `ring_counter` (whole-array assignment) and `asyn_fifo`
(`break`). On v2.1 `freq_divbyeven` compiles with `-g2005-sv` because its testbench names an instance `checker`.

RTLLM designs are longer than verilog-eval's: references are median 311 DiffuCoder tokens (max 1,697); a 768-token
canvas fits 40 of 46 and 1,024 fits 43 (`configs/experiments/rtllm_baseline.yaml` uses 1,024).

## Synthesis checks, port gate and reward

When Yosys is on PATH (`source env.sh`), scoring also runs, per sample (`rtlbench/validate/synth.py`, `reward.py`):

- **Yosys check** (DiffuRTL v2 `check.ys`): `read_verilog -sv; hierarchy -check -top TopModule; proc`, count
  `$dlatch/$adlatch/$dlatchsr` cells, `opt; check; stat`. Status `ok` | `latch` | `check` (problems reported by
  `check`) | `yosys_error` | `timeout`; `synth_ok` = `ok`. The always_comb attribute is removed before `proc` so
  a latch there is reported like any other instead of aborting Yosys.
- **Port gate**: the top module's ports (names, directions, widths) must equal the reference's, and every output bit
  the reference drives must be driven. An empty stub with the right header fails. For a design Yosys cannot
  synthesize, the ports come from an interface-only read (`read_verilog -lib`).
- **Reward**: R = 0.15 syntax + 0.15 synth + 0.70 func, all gated on the port gate, synth and func gated on syntax.

**Ceiling: 153/156 on verilog-eval.** Three references fail their own testbench under the official rule:
`Prob082_lfsr32`, `Prob141_count_clock` and `Prob156_review2015_fancytimer`. Their stimulus (200,000 samples) runs
to the testbench's 1,000,000 ps watchdog, which prints `TIMEOUT` although every sample matches. verilog-eval's own
`scripts/sv-iv-analyze` scores any `TIMEOUT` line as a failure, and rtlbench does the same so that pass rates stay
comparable with published verilog-eval results. No design can pass these three under Icarus 12: the highest
reachable pass@1 is 98.1%.

The failure category stays the simulation-based one, so pass rates are unchanged; summaries add Yosys counts and
the mean reward. On the 156 verilog-eval references: all pass the port gate, 148 are `ok` and 8 have latches (the 2
latch problems, Prob028 and Prob145, and 6 FSMs whose `case` on a 3-bit state has no `default`), so `synth_ok` is
stricter than the testbenches. Known limit: Yosys's own Verilog frontend misses some SystemVerilog Icarus accepts
(e.g. `return` in a function); such a design gets `yosys_error`, fails the gate and gets R = 0 (1 of ~600 compiled
samples in four runs).

### Diagnostics for repair

`rtlbench/validate/diagnostics.py` turns Icarus errors, Verilator lint (`--lint-only -Wall -Wno-DECLFILENAME
-Wno-UNUSEDSIGNAL`) and the Yosys check (latches with the line of their always block, logic loops) into one list of
(tool, kind, line, signals, message) in repair priority order, the seed signals S of the first one, and a compact
message of at most 128 tokens. Benchmark testbenches are never used. A bare Icarus `syntax error` is moved to the
previous line of code when that line has no terminator (a missing `;` is noticed one line late).

```bash
python -m rtlbench diagnose design.sv            # compact message + seed signals; --json for everything
```

TC-04 injects 50 errors of known line and signal into verilog-eval references that are clean under all three tools
(missing `;`, undeclared name, reg turned into a wire, duplicate declaration, blocking `=` in a clocked block,
removed `default` that makes a latch): the first diagnostic names the line and a signal for 50/50, and every compact
message is at most 128 DiffuCoder tokens.

### Decoding-order logging (diffusion)

`log_commits: true` (hf_diffusion) records the step at which every canvas token was committed and the entropy of its
distribution at that step (`<sample>/commits.json`; logging only reads the canvas, generation is unchanged).
`scripts/order_metrics.py runs/<exp>` verifies every log (TC-16: each position committed once, nothing rewritten,
the tokens decode to the saved reply) and computes DiffuCoder's local/global AR-ness@1 (whole canvas and reply only)
and the Decision Deferral Index: the mean commit percentile of decision tokens (`posedge`/`negedge`, nonblocking
`<=`, `default`, sensitivity lists, case selectors, reset conditions), next to the same mean for left-to-right order.
DOA (dataflow order agreement) needs the dataflow graph and comes later.

Zero-shot, 256-token canvas, one token per step, T=0.1, top-p 0.95 (`configs/experiments/order_zero_shot.yaml`,
`results/order_zero_shot/*/order.json`; 2026-12-28). All 312 logs pass TC-16 and every reply is byte-identical to the
canvas_sweep run without logging. Entropy is the model's raw entropy (temperature 1, before top-p) at the commit step.

| Model | Pass | local AR | global AR | global AR, reply only | DDI | DDI left-to-right | entropy, reply | entropy, decision tokens |
|---|---|---|---|---|---|---|---|---|
| DiffuCoder-7B-Instruct | 26 | 0.93 | 0.96 | 0.94 | 0.525 | 0.525 | 0.44 | 0.58 |
| DiffuCoder-7B-cpGRPO | 40 | 0.98 | 0.99 | 0.98 | 0.494 | 0.494 | 0.12 | 0.25 |

- At these settings DiffuCoder decodes almost left to right (cpGRPO commits the leftmost masked token 99% of the
  time), so decision tokens are committed exactly where left-to-right order would put them (DDI = its left-to-right
  value, also per kind).
- The model is about twice as uncertain on decision tokens (posedge/negedge, `<=`, `default`, sensitivity lists,
  case selectors, resets) as on the rest of the reply, yet commits them in position order: the room a
  dependency-guided schedule (H3) would use.

Tests for the EDA and logging layers (TC-01 timeouts, TC-02 latch detection, TC-03 port gate, TC-04 diagnostics,
TC-16 commit logging; about 20 s):

```bash
source env.sh && python -m pytest -q tests
```

## Experiment configs

One YAML file describes an experiment; every list in `params` is a sweep axis, and the runs are
model x prompt x settings:

```yaml
name: head_to_head                    # output: runs/head_to_head/<run id>/
dataset: {name: verilog_eval}         # optional: problems: ["Prob0*"], limit: 10, path: ...
flow: oneshot
prompts: [code_only]
models: [diffucoder, qwen-coder, devstral]
samples: 1                            # per problem; pass@k needs more
seed: 0                               # sample seed = seed + problem index + 100003 * sample
params: {max_new_tokens: 768, temperature: [0.1, 0.5], top_p: 0.95}
backend_params:
  hf_diffusion: {steps: 768, alg: entropy, alg_temp: 0.0, eos_penalty: 0.0}
model_params:
  dreamcoder: {eos_penalty: [0.0, 3.0]}
```

Each backend lists the settings it accepts and refuses others, so a setting is never silently ignored.
`run.json` in each run fixes its settings at the first start; a worker with a changed config stops instead
of mixing settings in one run.

Adding things:
- **a model**: an entry in `configs/models.yaml` (an existing backend), or a new class in `rtlbench/backends/`.
- **a fine-tuned LoRA model**: an `hf_*` entry with `adapter: <dir>` (env vars expanded; merged into the pinned base at load), in `configs/models.yaml` or in a local, gitignored registry (`configs/models.local.yaml`, or the file named by `$RTLBENCH_EXTRA_MODELS`). Results record the adapter path as written and its SHA-256.
- **a prompt**: a YAML file in `prompts/` with `system` and `user`; placeholders `{spec}`, `{spec_rstrip}`, `{top}`.
- **a dataset**: a loader in `rtlbench/datasets/` returning `Problem(id, spec, top, test, ref)`.
- **a flow**: a function in `rtlbench/flows/` (e.g. a repair loop that feeds compile/simulation errors back).

Run layout: `runs/<experiment>/<run id>/{run.json, workers/, <problem>/s<k>/{response.txt, gen.json,
TopModule.sv, validation.log, validation.json}, results.jsonl, summary.json, summary.md}`.

Slurm: `scripts/worker.sbatch` uses `part-preempt` (idle GPUs only, never preempts anyone; requeued jobs
resume). The account and partition names in `scripts/worker.sbatch` are for our cluster; change them for yours. Ollama models: each job starts its
own Ollama server on a private port.

## Results

`results/` holds every published run (`scripts/export_results.py`): `run.json` (settings, pinned model
revision, prompt hash), `summary.json`/`summary.md`, `samples.jsonl` (each reply, the extracted design, its
validation status and failure category, tokens, time, GPU) and a `report.md` per experiment. `runs/` is the
local working copy and is not committed.

All published runs carry the Yosys check, port gate and reward (`summary.json` `synth`, `mean_reward`). Runs made
before those checks were rescored on 2026-12-29; no sample's simulation status or failure category changed
(3,701 samples in 33 runs). Mean reward on verilog-eval: Qwen2.5-Coder 0.42, DiffuCoder cpGRPO 0.40 (768 tokens;
0.40 at 256), DiffuCoder Instruct 0.22 (0.20 at 256), Dream-Coder 0.17 (code_only, 768 tokens).

Runs before the package (2026-12-09 to 12-11) are imported into `runs/legacy/` and `runs/legacy_sweep/`
(`scripts/import_legacy.py`); rescoring them with `rtlbench` reproduces every pass list and failure category
exactly. Their prompts are byte-identical to the current templates.

### RTLLM v2.0 baselines (45 designs, code_only_top, 1,024 tokens, T=0.1, top-p 0.95, seed 0; 2026-12-29)

`configs/experiments/rtllm_baseline.yaml`, RTLLM 9d5f61a (v2.0); diffusion at one token per step.

| Model | Pass@1 | Logic | Build errors | Unfinished | Truncated | Synth OK | Port gate OK | Mean reward | Avg tok | Median s (A100) |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen2.5-Coder-7B-Instruct | **21/45 (46.7%)** | 14 | 8 | 1 | 2 | 40 | 39 | **0.52** | 307 | 6.8 |
| DiffuCoder-7B-cpGRPO | 17/45 (37.8%) | 18 | 9 | 0 | 0 | 38 | 36 | 0.43 | 174 | 140 |
| DiffuCoder-7B-Instruct | 9/45 (20.0%) | 11 | 18 | 6 | 3 | 23 | 26 | 0.26 | 364 | 136 |

Passed by category (Arithmetic 18 / Miscellaneous 18 / Control 5 / Memory 4): Qwen 10/8/2/1, cpGRPO 7/7/2/1,
Instruct 4/4/1/0.

- On RTLLM, cpGRPO trails Qwen by 4 designs (8.9 points); on verilog-eval at the 256 canvas the two were within one problem.
- The two models pass different designs: cpGRPO passes 2 that Qwen fails and Qwen passes 6 that cpGRPO fails (23 of 45 passed by at least one).
- cpGRPO's failures are mostly logic errors (18), with no truncation at 1,024 tokens. Most of Instruct's failures are build errors, unfinished code or truncation.
- cpGRPO and Qwen each have 2 designs that pass the testbench but fail the port gate.

### RTLLM canvas 512 vs 1,024 (DiffuCoder, code_only_top, one token per step, T=0.1, top-p 0.95; 2026-12-29)

`configs/experiments/rtllm_canvas512.yaml`, RTLLM v2.0; the 1,024 rows are `rtllm_baseline`.

| Model | Canvas | Pass@1 | Hit limit | Mean reward | Avg tok | Median s (A100) |
|---|---|---|---|---|---|---|
| DiffuCoder-7B-cpGRPO | 1,024 | 17/45 (37.8%) | 0 | 0.43 | 174 | 140 |
| DiffuCoder-7B-cpGRPO | **512** | 16/45 (35.6%) | 0 | 0.41 | 177 | **43** |
| DiffuCoder-7B-Instruct | 1,024 | 9/45 (20.0%) | 3 | 0.26 | 364 | 136 |
| DiffuCoder-7B-Instruct | 512 | 8/45 (17.8%) | 7 | 0.22 | 302 | 41 |

- 512 is 3.2x faster. cpGRPO differs on one design (`width_8to16`, not truncated: the shorter canvas led to a reply missing two assignments); McNemar p = 1.0. No cpGRPO reply hits the 512 limit.
- Instruct gains 2 and loses 4 designs and hits the limit on 7 replies (3 at 1,024); zero-shot Instruct overruns at any canvas.
- DiffuRTL v2 now evaluates RTLLM at 512 for diffusion models; fine-tuned models that hit the limit on more than 2% of replies go back to 1,024.

### Contamination probe: Min-K% / Min-K%++ on the references (both base models; 2026-12-29)

`scripts/contamination.py` and `rtlbench/contamination.py`; results are in `results/contamination/`. Each reference design is scored by
Qwen2.5-Coder-7B (base, left-to-right likelihood) and DiffuCoder-7B-Base (masked pseudo-likelihood: every token
masked 4 times with ~1/8 of the design, bidirectional context). Min-K%++ (k=20) is the mean of the lowest 20%
normalized token log-probs; higher means more familiar. The **control** is 95 RTL modules no model can have
seen: the complete input modules of CVDP's code-modification and lint problems, first published in 2025. A
reference is flagged when it scores above the control's 95th percentile, so about 5% of unseen designs would be
flagged by chance. AUROC is the probability that a reference scores above a control module (0.5 = indistinguishable).

| Probe model | Benchmark | AUROC | AUROC, first 128 tokens | Flagged |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | verilog-eval (156) | 0.12 | 0.32 | 0 |
| Qwen2.5-Coder-7B | RTLLM v2.0 (45) | 0.36 | 0.50 | 3 (adder_8bit, barrel_shifter, comparator_3bit) |
| DiffuCoder-7B-Base | verilog-eval (156) | 0.31 | 0.40 | 3 (Prob072, Prob079, Prob087) |
| DiffuCoder-7B-Base | RTLLM v2.0 (45) | 0.44 | 0.44 | 3 (comparator_3bit, div_16bit, up_down_counter) |

- Neither base model finds the benchmark references more familiar than unseen RTL: every AUROC is at or below
  0.5, also over equal-length windows (verilog-eval references are short, median 84 tokens vs 827 for the control).
- Flag counts (0-7%) are at the 5% expected by chance, and the flagged designs differ between the two models. Removing
  them changes pass@1 by at most 3.3 points (e.g. RTLLM: Qwen 46.7% -> 45.2%, cpGRPO 37.8% -> 35.7%; see `report.md`).
- Limits: Min-K% detects memorization of the reference text itself, not of the problem (e.g. other HDLBits
  solutions seen during training), and CVDP is more SystemVerilog-heavy than the benchmarks. The Perturb set
  (renamed and reordered tasks, Stage 1) is the complementary test.

### All full runs (156 problems each)

| Model | Prompt | Tokens / T | Pass | Logic | Syntax | Wire in always | Redecl. | Other sem. | Unfinished | Sim timeout | Avg tok | Median s (A100) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Dream-Coder 7B | verilog_eval | 768 / 0.1 | 17 | 14 | 55 | 34 | 15 | 13 | 8 | 0 | 636 | 80 |
| Dream-Coder 7B | agent | 768 / 0.1 | 9 | 18 | 106 | 0 | 5 | 7 | 11 | 0 | 524 | 99 |
| Dream-Coder 7B | code_only | 768 / 0.1 | **23** | 19 | 47 | 34 | 8 | 9 | 16 | 0 | 394 | 81 |
| Dream-Coder 7B | code_only | 1024 / 0.5 | 17 | 19 | 68 | 11 | 2 | 7 | 32 | 0 | 128 | 128 |
| Dream-Coder 7B | code_only | 1024 / 0.5, eos_penalty 3 | 15 | 21 | 72 | 12 | 3 | 4 | 28 | 1 | 130 | 129 |
| DiffuCoder-7B-cpGRPO | code_only | 768 / 0.1 | **40** | 80 | 11 | 13 | 3 | 7 | 0 | 2 | 109 | 78 |
| DiffuCoder-7B-Instruct | code_only | 768 / 0.1 | 25 | 41 | 37 | 9 | 12 | 10 | 21 | 1 | 277 | 78 |
| Qwen2.5-Coder-7B-Instruct | code_only | 768 / 0.1 | 47 | 63 | 6 | 24 | 7 | 7 | 1 | 1 | 173 | 3.7 |
| Qwen2.5-Coder-7B-Instruct | code_only | 1024 / 0.5 | **52** | 65 | 3 | 22 | 5 | 6 | 2 | 1 | 184 | 3.8 |

(Devstral one-shot from AtomRTL: 53/156 verilog_eval prompt, 70/156 agent prompt.)

- Dream-Coder at 1024 / T=0.5 is worse than at 768 / T=0.1 (17 vs 23): the sweep's +2 on 12 problems was noise.
  Its 32 unfinished replies are mostly a new failure: 28 end early because an end/pad token is sampled
  mid-module (10 nearly empty). Dream-Coder's `eos_penalty` targets exactly this.
- Qwen gains a little at T=0.5 (52 vs 47; pass sets overlap 43, 4 only at 768, 9 only at 1024).
- Across all four Dream-Coder runs 35 distinct problems pass; 7 of them never pass with Qwen.

### Instruct models head-to-head (code_only, 768 tokens, T=0.1, top-p 0.95, seed 0; 2026-12-12)

`configs/experiments/instruct_h2h.yaml`; report in `runs/instruct_h2h/report.md`.

| Model | Type | Pass | Logic | Build errors | Unfinished | Avg tok | Median s (A100) |
|---|---|---|---|---|---|---|---|
| Qwen2.5-Coder-7B-Instruct | autoregressive | **47** | 63 | 44 | 1 | 173 | 3.7 |
| DiffuCoder-7B-cpGRPO | diffusion (Instruct + RL) | **40** | 80 | 34 | 0 | 109 | 78 |
| DiffuCoder-7B-Instruct | diffusion | 25 | 41 | 68 | 21 | 277 | 78 |
| Dream-Coder-7B-Instruct | diffusion | 23 | 19 | 98 | 16 | 394 | 81 |

- cpGRPO's reinforcement-learning stage is worth +15 on Verilog (25 -> 40): half the build errors, no unfinished replies.
- 64 problems pass with at least one model; 17 of them pass only with a diffusion model.

### Denoising steps vs quality (DiffuCoder, code_only, 768-token canvas, T=0.1; 2026-12-24)

`configs/experiments/steps_sweep.yaml`; T=768 rows are the instruct_h2h / legacy runs.

| Model | Steps | Tokens/step | Pass | Logic | Build errors | Unfinished | Median s (A100) |
|---|---|---|---|---|---|---|---|
| DiffuCoder-7B-Instruct | 64 | 12 | 0 | 0 | 14 | 142 | 6.6 |
| DiffuCoder-7B-Instruct | 192 | 4 | 7 | 5 | 72 | 72 | 19.6 |
| DiffuCoder-7B-Instruct | 384 | 2 | 14 | 15 | 106 | 21 | 39.1 |
| DiffuCoder-7B-Instruct | 768 | 1 | **25** | 41 | 68 | 21 | 78.0 |
| DiffuCoder-7B-cpGRPO | 64 | 12 | 0 | 4 | 73 | 79 | 6.5 |
| DiffuCoder-7B-cpGRPO | 192 | 4 | 13 | 10 | 118 | 15 | 19.5 |
| DiffuCoder-7B-cpGRPO | 384 | 2 | 16 | 25 | 111 | 4 | 39.1 |
| DiffuCoder-7B-cpGRPO | 768 | 1 | **40** | 80 | 34 | 0 | 78.2 |

- More than one token per step costs most of the accuracy: half the steps keeps 40-56% of the passes, 64 steps keeps none.
- Time is linear in steps (about 0.1 s per step on an A100 at batch 1), so with this sampler speed has to come from batching or caching, not fewer steps.

### Canvas length (DiffuCoder, code_only, one token per step, T=0.1, top-p 0.95; 2026-12-27)

`configs/experiments/canvas_sweep.yaml` (steps = max_new_tokens); the 768 rows are the instruct_h2h / legacy runs.

| Model | Canvas | Pass | Logic | Build errors | Unfinished | Hit limit | Median s (A100) |
|---|---|---|---|---|---|---|---|
| DiffuCoder-7B-Instruct | 256 | 26 | 27 | 47 | 56 | 63 | 13.8 |
| DiffuCoder-7B-Instruct | 384 | 25 | 43 | 58 | 29 | 37 | 24.9 |
| DiffuCoder-7B-Instruct | 512 | 24 | 43 | 63 | 25 | 29 | 39.8 |
| DiffuCoder-7B-Instruct | 768 | 25 | 41 | 68 | 21 | 21 | 78.0 |
| DiffuCoder-7B-cpGRPO | 256 | **40** | 76 | 32 | 6 | 5 | **13.6** |
| DiffuCoder-7B-cpGRPO | 384 | 40 | 75 | 40 | 0 | 0 | 24.9 |
| DiffuCoder-7B-cpGRPO | 512 | 40 | 75 | 41 | 0 | 0 | 39.8 |
| DiffuCoder-7B-cpGRPO | 768 | 40 | 80 | 34 | 0 | 0 | 78.2 |

- A 256-token canvas is 5.7x faster than 768 at the same accuracy: cpGRPO passes 40 at every size (256 vs 768 differ
  by 2 problems each way); replies average ~111 tokens, so the rest of the canvas was padding.
- Reference designs (DiffuCoder tokens, inside a ```verilog block): median 89, p99 517, max 595; 256 fits 89% of
  them, 384 95.5%, 512 98.7%.
- Time is linear in canvas length at one token per step: fewer steps and fewer tokens per step.

### Batched diffusion sampling (DiffuCoder-7B-cpGRPO, code_only, 768 tokens / 768 steps, T=0.1, top-p 0.95; 2026-12-26)

`scripts/bench_batch.py` with `configs/experiments/batch_bench.yaml`, one A100 80GB; outputs in `results/batch_bench/`.
Prompts in a batch are left-padded (`<|dlm_pad|>`, masked out of attention); "8 samples of one prompt" uses
`num_return_sequences` and needs no padding.

| Case | Rows | s per call | s per sample | vs batch 1 | Peak GB |
|---|---|---|---|---|---|
| batch 1 | 1 | 79 | 79.0 | 1.00x | 15.6 |
| batch 2 | 2 | 154 | 77.0 | 1.03x | 16.9 |
| batch 4 | 4 | 300 | 75.0 | 1.05x | 19.7 |
| batch 8 | 8 | 585 | 73.2 | 1.08x | 25.1 |
| batch 16 | 16 | 1143 | 71.4 | 1.11x | 36.2 |
| 8 samples of one prompt | 8 | 561 | 70.1 | 1.13x | 25.1 |
| batch 8, top-p chunk 1024 | 8 | 570 | 71.2 | 1.11x | 25.4 |
| batch 8, no top-p | 8 | 490 | 61.2 | 1.29x | 25.1 |

Full 156 problems at batch 8 (sorted by prompt length): **41 passed** (batch 1: 40; the 41 include all 40), 0 unfinished,
12,100 s in total against 12,799 s at batch 1 (about 5% faster).

- Step time grows linearly with batch size: without a KV cache every step runs the whole ~1,000-token sequence through
  the model, which already keeps the GPU busy at batch 1. Batching pays off only after caching or block-wise decoding
  shrinks the work per step.
- Left padding is safe: greedy output for a short prompt in a batch with the longest one differs only in whitespace
  (`results/batch_bench/sanity.json`), and accuracy is unchanged.
- The per-row top-p filter costs about 16% of the time at batch 8.

Same test at the 256-token canvas (`configs/experiments/batch_bench_256.yaml`, 256 steps; `results/batch_bench_256/`;
2026-12-28):

| Case | s per sample | vs batch 1 |
|---|---|---|
| batch 1 | 13.3 | 1.00x |
| batch 2 | 12.4 | 1.07x |
| batch 4 | 11.0 | 1.21x |
| batch 8 | 11.3 | 1.18x |
| batch 16 | 10.9 | 1.22x |
| 8 samples of one prompt | 10.5 | 1.27x |
| batch 8, no top-p | 10.1 | 1.32x |

Full 156 at batch 8: 38 passed (batch 1 at 256: 40; the 38 are a subset), 1,954 s in total against 2,315 s (1.18x).
Together with the shorter canvas that is 12.5 s per sample against 82 s for 768 tokens at batch 1 (about 6.5x),
at the same accuracy. The shorter sequence still keeps an A100 nearly busy, so batching tops out around 1.2-1.3x.

### Head-to-head: Dream-Coder vs Qwen2.5-Coder-7B-Instruct (code_only prompt, 2026-12-10)

Same prompts (identical token ids for all 156: both use Qwen's chat template), max 768 new tokens, T=0.1,
top-p 0.95, seed 0 + problem index, bf16, same scoring. Qwen's own generation_config defaults (T=0.7, top-p 0.8,
top-k 20, repetition penalty 1.1) are overridden. Qwen decodes left to right and stops at its end token;
Dream-Coder fills a 768-token canvas in 768 steps (model-card settings). Runs: `runs/legacy/qwencoder_code_only`,
`runs/legacy/dreamcoder_768_code_only`.

| | Qwen2.5-Coder-7B-Instruct (AR) | Dream-Coder 7B (diffusion) |
|---|---|---|
| Pass | **47/156 (30.1%)** | 23/156 (14.7%) |
| Logic (compiles, wrong) | 63 | 19 |
| Syntax | 6 | 47 |
| Wire assigned in always | 24 | 34 |
| Redeclared | 7 | 8 |
| Other semantic | 7 | 9 |
| Unfinished (no endmodule) | 1 | 16 |
| Sim timeout | 1 | 0 |
| Avg output tokens | 173 | 394 |
| Median time/problem on A100 | 3.7 s | 81 s |

Pass sets: 20 both, 27 Qwen only, 3 Dream-Coder only.

### Settings sweep (12 problems, code_only, one setting changed at a time)

Runs in `runs/legacy_sweep/` (`python -m rtlbench report runs/legacy_sweep --grid` for the per-problem grid).

| Config | Pass | Compiles | Syntax | Unfinished |
|---|---|---|---|---|
| base (768 tok, 768 steps, entropy, T=0.1) | 3 | 5 | 3 | 2 |
| alg maskgit_plus / topk_margin | 3 / 3 | 5 / 5 | 3 / 3 | 2 / 2 |
| steps 384 / 192 | 1 / 0 | 1 / 1 | 10 / 2 | 1 / 9 |
| length 512 / 1024 | 3 / 5 | 5 / 7 | 4 / 1 | 2 / 2 |
| temperature 0 / 0.5 | 3 / 5 | 8 / 7 | 1 / 2 | 1 / 0 |

- Fewer steps than tokens breaks the code (duplicated tokens such as `output zero zero` at 2 tokens/step,
  repetition loops at 4 tokens/step).
- Unmasking order changes nothing at 1 token/step (byte-identical replies on 11/12 between maskgit_plus and
  topk_margin).
- A longer canvas (1024) and T=0.5 look better (+2 passes each) but 12 problems cannot separate that from noise.

## Notes

- **Top-p is applied in chunks.** Dream's sampler sorts the fp32 logits of all 768 masked positions at once and
  OOMs next to the 15 GB of weights on a 20 GB RTX A4500. `rtlbench/backends/hf.py` applies the identical nucleus filter
  through `generation_logits_hook_func`, 64 rows at a time, and calls the sampler with `top_p=None`.
- **Cost.** Without a KV cache every step re-runs the whole sequence: ~199 s per problem at 768 steps on the
  A4500 (short prompt), independent of how long the actual reply is. The pilot (`runs/legacy/pilot_ve_768`, first 5
  problems) passed 3/5.
- Per-problem seeds are `seed + problem index` (default seed 0).
- `scripts/legacy/`: the pre-package scripts, kept for reference. `scripts/legacy/build_prompts.py` (AtomRTL
  env) is how `prompts/agent.jsonl` was built.
