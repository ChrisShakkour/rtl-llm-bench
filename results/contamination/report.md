# Contamination probe (Min-K% Prob / Min-K%++)

Flag: Min-K%++ (k=20) above the 95th percentile of the CVDP control (unseen by both models). AUROC: probability a benchmark reference scores above a control design (0.5 = indistinguishable); length-matched uses only pairs within 1.5x in token count.

| Probe model | Set | n | Median tokens | Median Min-K%++ | AUROC | AUROC len-matched | Flagged |
|---|---|---|---|---|---|---|---|
| diffucoder-base | cvdp | 95 | 827 | -0.21 | 0.50 | - | 5 (5%) |
| diffucoder-base | rtllm | 45 | 306 | -0.28 | 0.44 | 0.50 | 3 (7%) |
| diffucoder-base | verilog_eval | 156 | 84 | -0.36 | 0.31 | 0.45 | 3 (2%) |

| qwen-coder-base | cvdp | 95 | 827 | -0.75 | 0.50 | - | 5 (5%) |
| qwen-coder-base | rtllm | 45 | 306 | -0.90 | 0.36 | 0.51 | 3 (7%) |
| qwen-coder-base | verilog_eval | 156 | 84 | -1.32 | 0.12 | 0.30 | 0 (0%) |

Same over each text's first 128 tokens only (removes the length effect), and raw Min-K% (k=20):

| Probe model | Set | AUROC Min-K%++ window | Flagged window | AUROC Min-K% | AUROC Min-K% window |
|---|---|---|---|---|---|
| diffucoder-base | verilog_eval | 0.40 | 0 (0%) | 0.10 | 0.24 |
| diffucoder-base | rtllm | 0.44 | 2 (4%) | 0.36 | 0.41 |
| qwen-coder-base | verilog_eval | 0.32 | 0 (0%) | 0.06 | 0.29 |
| qwen-coder-base | rtllm | 0.50 | 3 (7%) | 0.35 | 0.55 |

## Pass@1 with and without flagged references

Each run uses the flags of its own model family's base model.

| Run | Probe | All | Flagged | Not flagged |
|---|---|---|---|---|
| rtllm_baseline/diffucoder__code_only_top | diffucoder-base | 37.8% (45) | 66.7% (3) | 35.7% (42) |
| rtllm_baseline/diffucoder-instruct__code_only_top | diffucoder-base | 20.0% (45) | 66.7% (3) | 16.7% (42) |
| rtllm_baseline/qwen-coder__code_only_top | qwen-coder-base | 46.7% (45) | 66.7% (3) | 45.2% (42) |
| legacy/qwencoder_code_only | qwen-coder-base | 30.1% (156) | - | 30.1% (156) |
| canvas_sweep/diffucoder__code_only__max_new_tokens=256 | diffucoder-base | 25.6% (156) | 66.7% (3) | 24.8% (153) |
| canvas_sweep/diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder-base | 16.7% (156) | 66.7% (3) | 15.7% (153) |
| legacy/diffucoder_code_only | diffucoder-base | 25.6% (156) | 66.7% (3) | 24.8% (153) |
| instruct_h2h/diffucoder-instruct__code_only | diffucoder-base | 16.0% (156) | 33.3% (3) | 15.7% (153) |

