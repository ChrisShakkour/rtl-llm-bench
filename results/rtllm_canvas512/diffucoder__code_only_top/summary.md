# diffucoder__code_only_top

model `diffucoder`, prompt `code_only_top`, settings `{'max_new_tokens': 512, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 45 / 45 |
| pass@1 | 35.6% |
| Problems passed (any sample) | 16 |
| pass | 16 |
| logic | 17 |
| syntax | 3 |
| wire_in_always | 2 |
| redeclared | 1 |
| other_semantic | 5 |
| unfinished | 0 |
| sim_timeout | 1 |
| syntax kinds | block structure 2, other syntax 1 |
| Hit the token limit | 0 |
| Avg output tokens | 176.8 |
| Median generation time | 43.3 s |
| Yosys checked | 45 (ok 36, latch 0, check problems 3, Yosys error 6, timeout 0) |
| Port gate ok | 35 (undriven outputs 5) |
| Passing designs with a latch / failing the gate | 0 / 2 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.4078 |
