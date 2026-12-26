# diffucoder-instruct__code_only__steps=384

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 384, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 9.0% |
| Problems passed (any sample) | 14 |
| pass | 14 |
| logic | 15 |
| syntax | 73 |
| wire_in_always | 5 |
| redeclared | 11 |
| other_semantic | 17 |
| unfinished | 21 |
| sim_timeout | 0 |
| syntax kinds | other syntax 45, block structure 28 |
| Hit the token limit | 15 |
| Avg output tokens | 272.8 |
| Median generation time | 39.1 s |
