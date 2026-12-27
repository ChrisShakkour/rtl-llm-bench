# diffucoder-instruct__code_only__max_new_tokens=256

model `diffucoder-instruct`, prompt `code_only`, settings `{'max_new_tokens': 256, 'temperature': 0.1, 'top_p': 0.95, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 16.7% |
| Problems passed (any sample) | 26 |
| pass | 26 |
| logic | 27 |
| syntax | 20 |
| wire_in_always | 9 |
| redeclared | 6 |
| other_semantic | 12 |
| unfinished | 56 |
| sim_timeout | 0 |
| syntax kinds | block structure 11, other syntax 7, non-Verilog construct 2 |
| Hit the token limit | 63 |
| Avg output tokens | 182.9 |
| Median generation time | 13.8 s |
