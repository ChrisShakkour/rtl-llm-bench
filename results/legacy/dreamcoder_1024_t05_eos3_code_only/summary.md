# dreamcoder_1024_t05_eos3_code_only

model `dreamcoder`, prompt `code_only`, settings `{'max_new_tokens': 1024, 'temperature': 0.5, 'top_p': 0.95, 'steps': 1024, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 3.0}`

| | |
|---|---|
| Problems / samples | 156 / 156 |
| pass@1 | 9.6% |
| Problems passed (any sample) | 15 |
| pass | 15 |
| logic | 21 |
| syntax | 72 |
| wire_in_always | 12 |
| redeclared | 3 |
| other_semantic | 4 |
| unfinished | 28 |
| sim_timeout | 1 |
| syntax kinds | block structure 40, other syntax 21, non-Verilog construct 8, bad literal 3 |
| Hit the token limit | 4 |
| Avg output tokens | 130.1 |
| Median generation time | 137.7 s |
