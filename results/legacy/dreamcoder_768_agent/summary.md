# dreamcoder_768_agent

model `dreamcoder`, prompt `agent`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 5.8% |
| Problems passed (any sample) | 9 |
| pass | 9 |
| logic | 18 |
| syntax | 106 |
| wire_in_always | 0 |
| redeclared | 5 |
| other_semantic | 7 |
| unfinished | 11 |
| sim_timeout | 0 |
| syntax kinds | block structure 83, bad literal 17, other syntax 5, non-Verilog construct 1 |
| Hit the token limit | 35 |
| Avg output tokens | 524.3 |
| Median generation time | 109.4 s |
| Yosys checked | 145 (ok 22, latch 2, check problems 4, Yosys error 117, timeout 0) |
| Port gate ok | 28 (undriven outputs 0) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.0808 |
