# diffucoder__code_only_top

model `diffucoder`, prompt `code_only_top`, settings `{'max_new_tokens': 1024, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 45 / 45 |
| pass@1 | 37.8% |
| Problems passed (any sample) | 17 |
| pass | 17 |
| logic | 18 |
| syntax | 1 |
| wire_in_always | 3 |
| redeclared | 1 |
| other_semantic | 4 |
| unfinished | 0 |
| sim_timeout | 1 |
| syntax kinds | block structure 1 |
| Hit the token limit | 0 |
| Avg output tokens | 174.0 |
| Median generation time | 140.3 s |
| Yosys checked | 45 (ok 38, latch 0, check problems 3, Yosys error 4, timeout 0) |
| Port gate ok | 36 (undriven outputs 5) |
| Passing designs with a latch / failing the gate | 0 / 2 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.43 |
