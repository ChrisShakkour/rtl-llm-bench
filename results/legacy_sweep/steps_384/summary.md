# steps_384

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 384, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 12 / 12 |
| pass@1 | 8.3% |
| Problems passed (any sample) | 1 |
| pass | 1 |
| logic | 0 |
| syntax | 10 |
| wire_in_always | 0 |
| redeclared | 0 |
| other_semantic | 0 |
| unfinished | 1 |
| sim_timeout | 0 |
| syntax kinds | other syntax 10 |
| Hit the token limit | 1 |
| Avg output tokens | 242.5 |
| Median generation time | 23.4 s |
| Yosys checked | 11 (ok 2, latch 0, check problems 0, Yosys error 9, timeout 0) |
| Port gate ok | 1 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.0833 |
