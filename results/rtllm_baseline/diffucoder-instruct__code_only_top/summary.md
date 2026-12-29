# diffucoder-instruct__code_only_top

model `diffucoder-instruct`, prompt `code_only_top`, settings `{'max_new_tokens': 1024, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 45 / 45 |
| pass@1 | 20.0% |
| Problems passed (any sample) | 9 |
| pass | 9 |
| logic | 11 |
| syntax | 6 |
| wire_in_always | 1 |
| redeclared | 6 |
| other_semantic | 5 |
| unfinished | 6 |
| sim_timeout | 1 |
| syntax kinds | block structure 5, non-Verilog construct 1 |
| Hit the token limit | 3 |
| Avg output tokens | 363.6 |
| Median generation time | 136.4 s |
| Yosys checked | 39 (ok 23, latch 1, check problems 3, Yosys error 12, timeout 0) |
| Port gate ok | 26 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.2633 |
