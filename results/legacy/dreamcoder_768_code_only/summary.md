# dreamcoder_768_code_only

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 14.7% |
| Problems passed (any sample) | 23 |
| pass | 23 |
| logic | 19 |
| syntax | 47 |
| wire_in_always | 34 |
| redeclared | 8 |
| other_semantic | 9 |
| unfinished | 16 |
| sim_timeout | 0 |
| syntax kinds | block structure 27, non-Verilog construct 12, bad literal 7, other syntax 1 |
| Hit the token limit | 23 |
| Avg output tokens | 394.2 |
| Median generation time | 80.8 s |
