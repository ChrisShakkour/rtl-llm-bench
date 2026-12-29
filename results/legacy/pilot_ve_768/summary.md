# pilot_ve_768

model `dreamcoder`, prompt `verilog_eval`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 5 / 5 |
| pass@1 | 60.0% |
| Problems passed (any sample) | 3 |
| pass | 3 |
| logic | 0 |
| syntax | 0 |
| wire_in_always | 1 |
| redeclared | 0 |
| other_semantic | 1 |
| unfinished | 0 |
| sim_timeout | 0 |
| Hit the token limit | 0 |
| Avg output tokens | 435.2 |
| Median generation time | 199.0 s |
| Yosys checked | 5 (ok 4, latch 0, check problems 0, Yosys error 1, timeout 0) |
| Port gate ok | 4 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.6 |
