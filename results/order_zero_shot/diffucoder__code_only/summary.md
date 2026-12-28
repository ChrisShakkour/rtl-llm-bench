# diffucoder__code_only

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 256, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0, 'log_commits': True}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 25.6% |
| Problems passed (any sample) | 40 |
| pass | 40 |
| logic | 76 |
| syntax | 12 |
| wire_in_always | 10 |
| redeclared | 2 |
| other_semantic | 8 |
| unfinished | 6 |
| sim_timeout | 2 |
| syntax kinds | block structure 11, other syntax 1 |
| Hit the token limit | 5 |
| Avg output tokens | 111.0 |
| Median generation time | 13.4 s |
| Yosys checked | 150 (ok 134, latch 0, check problems 1, Yosys error 15, timeout 0) |
| Port gate ok | 127 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.3987 |
