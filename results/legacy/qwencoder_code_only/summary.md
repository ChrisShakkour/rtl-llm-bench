# qwencoder_code_only

model `qwen-coder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 30.1% |
| Problems passed (any sample) | 47 |
| pass | 47 |
| logic | 63 |
| syntax | 6 |
| wire_in_always | 24 |
| redeclared | 7 |
| other_semantic | 7 |
| unfinished | 1 |
| sim_timeout | 1 |
| syntax kinds | other syntax 4, block structure 2 |
| Hit the token limit | 1 |
| Avg output tokens | 172.9 |
| Median generation time | 3.7 s |
| Yosys checked | 155 (ok 142, latch 1, check problems 3, Yosys error 9, timeout 0) |
| Port gate ok | 144 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.4196 |
