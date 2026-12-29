# qwencoder_1024_t05_code_only

model `qwen-coder`, prompt `code_only`, settings `{'max_new_tokens': 1024, 'temperature': 0.5, 'top_p': 0.95}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 33.3% |
| Problems passed (any sample) | 52 |
| pass | 52 |
| logic | 65 |
| syntax | 3 |
| wire_in_always | 22 |
| redeclared | 5 |
| other_semantic | 6 |
| unfinished | 2 |
| sim_timeout | 1 |
| syntax kinds | other syntax 2, block structure 1 |
| Hit the token limit | 2 |
| Avg output tokens | 184.5 |
| Median generation time | 3.8 s |
| Yosys checked | 154 (ok 141, latch 2, check problems 6, Yosys error 5, timeout 0) |
| Port gate ok | 146 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.4535 |
