| Run | Model | Prompt | Settings | pass@1 | Passed | pass | logic | syntax | wire_in_always | redeclared | other_semantic | unfinished | sim_timeout | Truncated | Avg tok | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| diffucoder-instruct__code_only | diffucoder-instruct | code_only | tok=256 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 log_commits=True | 16.7% | 26/156 | 26 | 27 | 20 | 9 | 6 | 12 | 56 | 0 | 63 | 182.9 | 13.3 |
| diffucoder__code_only | diffucoder | code_only | tok=256 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 log_commits=True | 25.6% | 40/156 | 40 | 76 | 12 | 10 | 2 | 8 | 6 | 2 | 5 | 111.0 | 13.4 |

Passed problems, pairwise:

| A | B | Both | Only A | Only B | Union |
|---|---|---|---|---|---|
| diffucoder-instruct__code_only | diffucoder__code_only | 22 | 4 | 18 | 44 |
