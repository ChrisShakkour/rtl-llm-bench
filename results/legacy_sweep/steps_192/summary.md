# steps_192

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 192, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 12 / 12 |
| pass@1 | 0.0% |
| Problems passed (any sample) | 0 |
| pass | 0 |
| logic | 1 |
| syntax | 2 |
| wire_in_always | 0 |
| redeclared | 0 |
| other_semantic | 0 |
| unfinished | 9 |
| sim_timeout | 0 |
| syntax kinds | other syntax 1, block structure 1 |
| Hit the token limit | 5 |
| Avg output tokens | 408.6 |
| Median generation time | 11.7 s |
| Yosys checked | 3 (ok 2, latch 0, check problems 0, Yosys error 1, timeout 0) |
| Port gate ok | 1 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.025 |
