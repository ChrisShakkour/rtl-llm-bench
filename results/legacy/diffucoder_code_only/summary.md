# diffucoder_code_only

model `diffucoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 25.6% |
| Problems passed (any sample) | 40 |
| pass | 40 |
| logic | 80 |
| syntax | 11 |
| wire_in_always | 13 |
| redeclared | 3 |
| other_semantic | 7 |
| unfinished | 0 |
| sim_timeout | 2 |
| syntax kinds | block structure 9, other syntax 2 |
| Hit the token limit | 0 |
| Avg output tokens | 109.2 |
| Median generation time | 78.2 s |
