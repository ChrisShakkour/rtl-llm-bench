# diffucoder__code_only__max_new_tokens=384

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 384, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 25.6% |
| Problems passed (any sample) | 40 |
| pass | 40 |
| logic | 75 |
| syntax | 19 |
| wire_in_always | 12 |
| redeclared | 4 |
| other_semantic | 5 |
| unfinished | 0 |
| sim_timeout | 1 |
| syntax kinds | block structure 15, other syntax 2, non-Verilog construct 2 |
| Hit the token limit | 0 |
| Avg output tokens | 111.6 |
| Median generation time | 24.9 s |
| Yosys checked | 156 (ok 134, latch 0, check problems 2, Yosys error 20, timeout 0) |
| Port gate ok | 126 (undriven outputs 3) |
| Passing designs with a latch / failing the gate | 0 / 0 |
| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | 0.3891 |
