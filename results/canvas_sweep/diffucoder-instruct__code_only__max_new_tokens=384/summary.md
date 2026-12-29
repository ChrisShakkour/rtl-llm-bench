# diffucoder-instruct__code_only__max_new_tokens=384

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 384, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 16.0% |
| Problems passed (any sample) | 25 |
| pass | 25 |
| logic | 43 |
| syntax | 30 |
| wire_in_always | 6 |
| redeclared | 8 |
| other_semantic | 14 |
| unfinished | 29 |
| sim_timeout | 1 |
| syntax kinds | block structure 22, other syntax 7, non-Verilog construct 1 |
| Hit the token limit | 37 |
| Avg output tokens | 227.8 |
| Median generation time | 24.9 s |
| Yosys checked | 127 (ok 68, latch 7, check problems 5, Yosys error 47, timeout 0) |
| Port gate ok | 77 (undriven outputs 5) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.2237 |
