# diffucoder-instruct__code_only

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 256, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0, 'log_commits': True}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 16.7% |
| Problems passed (any sample) | 26 |
| pass | 26 |
| logic | 27 |
| syntax | 20 |
| wire_in_always | 9 |
| redeclared | 6 |
| other_semantic | 12 |
| unfinished | 56 |
| sim_timeout | 0 |
| syntax kinds | block structure 11, other syntax 7, non-Verilog construct 2 |
| Hit the token limit | 63 |
| Avg output tokens | 182.9 |
| Median generation time | 13.3 s |
| Yosys checked | 100 (ok 61, latch 2, check problems 5, Yosys error 32, timeout 0) |
| Port gate ok | 59 (undriven outputs 3) |
| Passing designs with a latch / failing the gate | 1 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.2022 |
