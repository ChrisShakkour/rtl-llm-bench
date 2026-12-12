# len_512

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 512, 'temperature': 0.1, 'top_p': 0.95, 'steps': 512, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 12 / 12 |
| pass@1 | 25.0% |
| Problems passed (any sample) | 3 |
| pass | 3 |
| logic | 2 |
| syntax | 4 |
| wire_in_always | 1 |
| redeclared | 0 |
| other_semantic | 0 |
| unfinished | 2 |
| sim_timeout | 0 |
| syntax kinds | block structure 3, non-Verilog construct 1 |
| Hit the token limit | 4 |
| Avg output tokens | 280.8 |
| Median generation time | 22.9 s |
