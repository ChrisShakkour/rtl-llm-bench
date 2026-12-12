# diffucoder-instruct__code_only

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 16.0% |
| Problems passed (any sample) | 25 |
| pass | 25 |
| logic | 41 |
| syntax | 37 |
| wire_in_always | 9 |
| redeclared | 12 |
| other_semantic | 10 |
| unfinished | 21 |
| sim_timeout | 1 |
| syntax kinds | block structure 24, other syntax 9, non-Verilog construct 4 |
| Hit the token limit | 9 |
| Avg output tokens | 276.5 |
| Median generation time | 78.0 s |
