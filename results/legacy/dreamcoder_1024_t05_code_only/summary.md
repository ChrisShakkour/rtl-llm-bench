# dreamcoder_1024_t05_code_only

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 1024, 'temperature': 0.5, 'top_p': 0.95, 'steps': 1024, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 10.9% |
| Problems passed (any sample) | 17 |
| pass | 17 |
| logic | 19 |
| syntax | 68 |
| wire_in_always | 11 |
| redeclared | 2 |
| other_semantic | 7 |
| unfinished | 32 |
| sim_timeout | 0 |
| syntax kinds | block structure 39, other syntax 19, non-Verilog construct 7, bad literal 3 |
| Hit the token limit | 4 |
| Avg output tokens | 127.9 |
| Median generation time | 136.2 s |
| Yosys checked | 124 (ok 43, latch 1, check problems 6, Yosys error 74, timeout 0) |
| Port gate ok | 36 (undriven outputs 9) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.1263 |
