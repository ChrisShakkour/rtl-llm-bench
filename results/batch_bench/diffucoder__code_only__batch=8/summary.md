# diffucoder__code_only__batch=8

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 26.3% |
| Problems passed (any sample) | 41 |
| pass | 41 |
| logic | 81 |
| syntax | 13 |
| wire_in_always | 10 |
| redeclared | 3 |
| other_semantic | 5 |
| unfinished | 0 |
| sim_timeout | 3 |
| syntax kinds | block structure 10, other syntax 2, non-Verilog construct 1 |
| Hit the token limit | 0 |
| Avg output tokens | 111.1 |
| Median generation time | 587.4 s |
