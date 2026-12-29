# diffucoder-instruct__code_only_top

model `diffucoder-instruct`, prompt `code_only_top`, settings `{'max_new_tokens': 512, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 45 / 45 |
| pass@1 | 17.8% |
| Problems passed (any sample) | 8 |
| pass | 8 |
| logic | 12 |
| syntax | 6 |
| wire_in_always | 2 |
| redeclared | 3 |
| other_semantic | 8 |
| unfinished | 6 |
| sim_timeout | 0 |
| syntax kinds | block structure 4, other syntax 1, non-Verilog construct 1 |
| Hit the token limit | 7 |
| Avg output tokens | 302.1 |
| Median generation time | 41.3 s |
| Yosys checked | 39 (ok 27, latch 0, check problems 2, Yosys error 10, timeout 0) |
| Port gate ok | 25 (undriven outputs 2) |
| Passing designs with a latch / failing the gate | 0 / 1 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.2189 |
