# qwen-coder__code_only_top

model `qwen-coder`, prompt `code_only_top`, settings `{'max_new_tokens': 1024, 'temperature': 0.1, 'top_p': 0.95}`

| | |
|---|---|
| Problems / samples | 45 / 45 |
| pass@1 | 46.7% |
| Problems passed (any sample) | 21 |
| pass | 21 |
| logic | 14 |
| syntax | 1 |
| wire_in_always | 1 |
| redeclared | 0 |
| other_semantic | 6 |
| unfinished | 1 |
| sim_timeout | 1 |
| syntax kinds | other syntax 1 |
| Hit the token limit | 2 |
| Avg output tokens | 307.2 |
| Median generation time | 6.8 s |
| Yosys checked | 44 (ok 40, latch 0, check problems 1, Yosys error 3, timeout 0) |
| Port gate ok | 39 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 2 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.5189 |
