# dreamcoder_768_verilog_eval

model `dreamcoder`, prompt `verilog_eval`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 10.9% |
| Problems passed (any sample) | 17 |
| pass | 17 |
| logic | 14 |
| syntax | 55 |
| wire_in_always | 34 |
| redeclared | 15 |
| other_semantic | 13 |
| unfinished | 8 |
| sim_timeout | 0 |
| syntax kinds | block structure 25, non-Verilog construct 14, other syntax 10, bad literal 6 |
| Hit the token limit | 55 |
| Avg output tokens | 636.0 |
| Median generation time | 87.5 s |
| Yosys checked | 148 (ok 61, latch 9, check problems 1, Yosys error 77, timeout 0) |
| Port gate ok | 67 (undriven outputs 1) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.1301 |
