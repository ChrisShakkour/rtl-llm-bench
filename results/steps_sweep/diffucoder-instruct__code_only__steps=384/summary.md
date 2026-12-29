# diffucoder-instruct__code_only__steps=384

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 384, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 9.0% |
| Problems passed (any sample) | 14 |
| pass | 14 |
| logic | 15 |
| syntax | 73 |
| wire_in_always | 5 |
| redeclared | 11 |
| other_semantic | 17 |
| unfinished | 21 |
| sim_timeout | 0 |
| syntax kinds | other syntax 45, block structure 28 |
| Hit the token limit | 15 |
| Avg output tokens | 272.8 |
| Median generation time | 39.1 s |
| Yosys checked | 135 (ok 36, latch 0, check problems 6, Yosys error 93, timeout 0) |
| Port gate ok | 39 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.1167 |
