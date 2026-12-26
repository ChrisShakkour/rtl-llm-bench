# diffucoder-instruct__code_only__steps=192

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 192, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 4.5% |
| Problems passed (any sample) | 7 |
| pass | 7 |
| logic | 5 |
| syntax | 61 |
| wire_in_always | 0 |
| redeclared | 8 |
| other_semantic | 3 |
| unfinished | 72 |
| sim_timeout | 0 |
| syntax kinds | other syntax 46, block structure 13, non-Verilog construct 2 |
| Hit the token limit | 40 |
| Avg output tokens | 351.2 |
| Median generation time | 19.6 s |
