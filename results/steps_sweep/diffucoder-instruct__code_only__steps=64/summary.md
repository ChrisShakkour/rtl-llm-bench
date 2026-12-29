# diffucoder-instruct__code_only__steps=64

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 64, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 0.0% |
| Problems passed (any sample) | 0 |
| pass | 0 |
| logic | 0 |
| syntax | 14 |
| wire_in_always | 0 |
| redeclared | 0 |
| other_semantic | 0 |
| unfinished | 142 |
| sim_timeout | 0 |
| syntax kinds | other syntax 14 |
| Hit the token limit | 73 |
| Avg output tokens | 488.0 |
| Median generation time | 6.6 s |
| Yosys checked | 14 (ok 0, latch 0, check problems 0, Yosys error 14, timeout 0) |
| Port gate ok | 0 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.0 |
