# temp_0.5

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.5, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 12 / 12 |
| pass@1 | 41.7% |
| Problems passed (any sample) | 5 |
| pass | 5 |
| logic | 2 |
| syntax | 2 |
| wire_in_always | 2 |
| redeclared | 1 |
| other_semantic | 0 |
| unfinished | 0 |
| sim_timeout | 0 |
| syntax kinds | block structure 1, other syntax 1 |
| Hit the token limit | 0 |
| Avg output tokens | 113.7 |
| Median generation time | 46.9 s |
| Yosys checked | 12 (ok 8, latch 0, check problems 0, Yosys error 4, timeout 0) |
| Port gate ok | 7 (undriven outputs 1) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.4417 |
