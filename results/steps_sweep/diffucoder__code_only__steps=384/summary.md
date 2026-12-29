# diffucoder__code_only__steps=384

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 384, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 10.3% |
| Problems passed (any sample) | 16 |
| pass | 16 |
| logic | 25 |
| syntax | 96 |
| wire_in_always | 5 |
| redeclared | 3 |
| other_semantic | 7 |
| unfinished | 4 |
| sim_timeout | 0 |
| syntax kinds | other syntax 74, block structure 11, non-Verilog construct 11 |
| Hit the token limit | 0 |
| Avg output tokens | 105.9 |
| Median generation time | 39.1 s |
| Yosys checked | 152 (ok 58, latch 0, check problems 3, Yosys error 91, timeout 0) |
| Port gate ok | 45 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.1401 |
