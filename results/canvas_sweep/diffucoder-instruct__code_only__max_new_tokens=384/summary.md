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
