# diffucoder-instruct__code_only__max_new_tokens=512

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 512, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 15.4% |
| Problems passed (any sample) | 24 |
| pass | 24 |
| logic | 43 |
| syntax | 34 |
| wire_in_always | 8 |
| redeclared | 10 |
| other_semantic | 11 |
| unfinished | 25 |
| sim_timeout | 1 |
| syntax kinds | block structure 19, other syntax 10, non-Verilog construct 5 |
| Hit the token limit | 15 |
| Avg output tokens | 259.5 |
| Median generation time | 39.8 s |
| Yosys checked | 131 (ok 68, latch 8, check problems 6, Yosys error 49, timeout 0) |
| Port gate ok | 77 (undriven outputs 4) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.2212 |
