# diffucoder__code_only__steps=64

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 64, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 0.0% |
| Problems passed (any sample) | 0 |
| pass | 0 |
| logic | 4 |
| syntax | 71 |
| wire_in_always | 0 |
| redeclared | 0 |
| other_semantic | 2 |
| unfinished | 79 |
| sim_timeout | 0 |
| syntax kinds | other syntax 68, block structure 2, non-Verilog construct 1 |
| Hit the token limit | 0 |
| Avg output tokens | 80.3 |
| Median generation time | 6.5 s |
| Yosys checked | 77 (ok 3, latch 1, check problems 0, Yosys error 73, timeout 0) |
| Port gate ok | 1 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.001 |
