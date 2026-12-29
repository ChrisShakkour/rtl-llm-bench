# dreamcoder_1024_t05_eos3_code_only

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 1024, 'temperature': 0.5, 'top_p': 0.95, 'steps': 1024, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 3.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 9.6% |
| Problems passed (any sample) | 15 |
| pass | 15 |
| logic | 21 |
| syntax | 72 |
| wire_in_always | 12 |
| redeclared | 3 |
| other_semantic | 4 |
| unfinished | 28 |
| sim_timeout | 1 |
| syntax kinds | block structure 40, other syntax 21, non-Verilog construct 8, bad literal 3 |
| Hit the token limit | 4 |
| Avg output tokens | 130.1 |
| Median generation time | 137.7 s |
| Yosys checked | 128 (ok 44, latch 1, check problems 5, Yosys error 78, timeout 0) |
| Port gate ok | 36 (undriven outputs 9) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.1173 |
