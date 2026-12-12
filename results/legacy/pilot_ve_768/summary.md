# pilot_ve_768

model `dreamcoder`, prompt `verilog_eval`, settings `{'max_new_tokens': 768, 'temperature': 0.1, 'top_p': 0.95, 'steps': 768, 'alg': 'entropy', 'alg_temp': 0.0, 'eos_penalty': 0.0}`

| | |
|---|---|
| Problems / samples | 5 / 5 |
| pass@1 | 60.0% |
| Problems passed (any sample) | 3 |
| pass | 3 |
| logic | 0 |
| syntax | 0 |
| wire_in_always | 1 |
| redeclared | 0 |
| other_semantic | 1 |
| unfinished | 0 |
| sim_timeout | 0 |
| Hit the token limit | 0 |
| Avg output tokens | 435.2 |
| Median generation time | 199.0 s |
