# diffucoder__code_only__max_new_tokens=512

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 512, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 25.6% |
| Problems passed (any sample) | 40 |
| pass | 40 |
| logic | 75 |
| syntax | 19 |
| wire_in_always | 11 |
| redeclared | 5 |
| other_semantic | 6 |
| unfinished | 0 |
| sim_timeout | 0 |
| syntax kinds | block structure 13, non-Verilog construct 5, other syntax 1 |
| Hit the token limit | 0 |
| Avg output tokens | 112.0 |
| Median generation time | 39.8 s |
