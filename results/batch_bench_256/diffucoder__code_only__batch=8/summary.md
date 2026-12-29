# diffucoder__code_only__batch=8

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 256, 'temperature': 0.1, 'top_p': 0.95, 'steps': 256, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 24.4% |
| Problems passed (any sample) | 38 |
| pass | 38 |
| logic | 76 |
| syntax | 15 |
| wire_in_always | 11 |
| redeclared | 2 |
| other_semantic | 8 |
| unfinished | 5 |
| sim_timeout | 1 |
| syntax kinds | block structure 10, other syntax 3, non-Verilog construct 2 |
| Hit the token limit | 3 |
| Avg output tokens | 105.7 |
| Median generation time | 90.2 s |
| Yosys checked | 151 (ok 132, latch 0, check problems 1, Yosys error 18, timeout 0) |
| Port gate ok | 126 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.384 |
