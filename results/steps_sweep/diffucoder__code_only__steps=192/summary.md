# diffucoder__code_only__steps=192

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 192, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 8.3% |
| Problems passed (any sample) | 13 |
| pass | 13 |
| logic | 10 |
| syntax | 109 |
| wire_in_always | 1 |
| redeclared | 2 |
| other_semantic | 6 |
| unfinished | 15 |
| sim_timeout | 0 |
| syntax kinds | other syntax 79, block structure 21, non-Verilog construct 9 |
| Hit the token limit | 0 |
| Avg output tokens | 104.1 |
| Median generation time | 19.5 s |
| Yosys checked | 141 (ok 24, latch 0, check problems 3, Yosys error 114, timeout 0) |
| Port gate ok | 25 (undriven outputs 1) |
| Passing designs with a latch / failing the gate | 0 / 1 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.0962 |
