| Run | Model | Prompt | Settings | pass@1 | Passed | pass | logic | syntax | wire_in_always | redeclared | other_semantic | unfinished | sim_timeout | Truncated | Avg tok | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| diffucoder-instruct__code_only_top | diffucoder-instruct | code_only_top | tok=512 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 17.8% | 8/45 | 8 | 12 | 6 | 2 | 3 | 8 | 6 | 0 | 7 | 302.1 | 41.3 |
| diffucoder__code_only_top | diffucoder | code_only_top | tok=512 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 35.6% | 16/45 | 16 | 17 | 3 | 2 | 1 | 5 | 0 | 1 | 0 | 176.8 | 43.3 |
| diffucoder__code_only_top | diffucoder | code_only_top | tok=1024 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 37.8% | 17/45 | 17 | 18 | 1 | 3 | 1 | 4 | 0 | 1 | 0 | 174.0 | 140.3 |
| diffucoder-instruct__code_only_top | diffucoder-instruct | code_only_top | tok=1024 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 20.0% | 9/45 | 9 | 11 | 6 | 1 | 6 | 5 | 6 | 1 | 3 | 363.6 | 136.4 |

Passed problems, pairwise:

| A | B | Both | Only A | Only B | Union |
|---|---|---|---|---|---|
| diffucoder-instruct__code_only_top | diffucoder__code_only_top | 6 | 2 | 10 | 18 |
| diffucoder-instruct__code_only_top | diffucoder__code_only_top | 7 | 1 | 10 | 18 |
| diffucoder-instruct__code_only_top | diffucoder-instruct__code_only_top | 6 | 2 | 3 | 11 |
| diffucoder__code_only_top | diffucoder__code_only_top | 16 | 0 | 1 | 17 |
| diffucoder__code_only_top | diffucoder-instruct__code_only_top | 7 | 9 | 2 | 18 |
| diffucoder__code_only_top | diffucoder-instruct__code_only_top | 8 | 9 | 1 | 18 |
