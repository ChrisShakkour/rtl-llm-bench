| Run | Model | Prompt | Settings | pass@1 | Passed | pass | logic | syntax | wire_in_always | redeclared | other_semantic | unfinished | sim_timeout | Truncated | Avg tok | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| diffucoder-instruct__code_only__steps=192 | diffucoder-instruct | code_only | tok=768 T=0.1 top_p=0.95 steps=192 alg=entropy alg_T=0.0 eos=0.0 | 4.5% | 7/156 | 7 | 5 | 61 | 0 | 8 | 3 | 72 | 0 | 40 | 351.2 | 19.6 |
| diffucoder-instruct__code_only__steps=384 | diffucoder-instruct | code_only | tok=768 T=0.1 top_p=0.95 steps=384 alg=entropy alg_T=0.0 eos=0.0 | 9.0% | 14/156 | 14 | 15 | 73 | 5 | 11 | 17 | 21 | 0 | 15 | 272.8 | 39.1 |
| diffucoder-instruct__code_only__steps=64 | diffucoder-instruct | code_only | tok=768 T=0.1 top_p=0.95 steps=64 alg=entropy alg_T=0.0 eos=0.0 | 0.0% | 0/156 | 0 | 0 | 14 | 0 | 0 | 0 | 142 | 0 | 73 | 488.0 | 6.6 |
| diffucoder__code_only__steps=192 | diffucoder | code_only | tok=768 T=0.1 top_p=0.95 steps=192 alg=entropy alg_T=0.0 eos=0.0 | 8.3% | 13/156 | 13 | 10 | 109 | 1 | 2 | 6 | 15 | 0 | 0 | 104.1 | 19.5 |
| diffucoder__code_only__steps=384 | diffucoder | code_only | tok=768 T=0.1 top_p=0.95 steps=384 alg=entropy alg_T=0.0 eos=0.0 | 10.3% | 16/156 | 16 | 25 | 96 | 5 | 3 | 7 | 4 | 0 | 0 | 105.9 | 39.1 |
| diffucoder__code_only__steps=64 | diffucoder | code_only | tok=768 T=0.1 top_p=0.95 steps=64 alg=entropy alg_T=0.0 eos=0.0 | 0.0% | 0/156 | 0 | 4 | 71 | 0 | 0 | 2 | 79 | 0 | 0 | 80.3 | 6.5 |

Passed problems, pairwise:

| A | B | Both | Only A | Only B | Union |
|---|---|---|---|---|---|
| diffucoder-instruct__code_only__steps=192 | diffucoder-instruct__code_only__steps=384 | 4 | 3 | 10 | 17 |
| diffucoder-instruct__code_only__steps=192 | diffucoder-instruct__code_only__steps=64 | 0 | 7 | 0 | 7 |
| diffucoder-instruct__code_only__steps=192 | diffucoder__code_only__steps=192 | 4 | 3 | 9 | 16 |
| diffucoder-instruct__code_only__steps=192 | diffucoder__code_only__steps=384 | 5 | 2 | 11 | 18 |
| diffucoder-instruct__code_only__steps=192 | diffucoder__code_only__steps=64 | 0 | 7 | 0 | 7 |
| diffucoder-instruct__code_only__steps=384 | diffucoder-instruct__code_only__steps=64 | 0 | 14 | 0 | 14 |
| diffucoder-instruct__code_only__steps=384 | diffucoder__code_only__steps=192 | 4 | 10 | 9 | 23 |
| diffucoder-instruct__code_only__steps=384 | diffucoder__code_only__steps=384 | 10 | 4 | 6 | 20 |
| diffucoder-instruct__code_only__steps=384 | diffucoder__code_only__steps=64 | 0 | 14 | 0 | 14 |
| diffucoder-instruct__code_only__steps=64 | diffucoder__code_only__steps=192 | 0 | 0 | 13 | 13 |
| diffucoder-instruct__code_only__steps=64 | diffucoder__code_only__steps=384 | 0 | 0 | 16 | 16 |
| diffucoder-instruct__code_only__steps=64 | diffucoder__code_only__steps=64 | 0 | 0 | 0 | 0 |
| diffucoder__code_only__steps=192 | diffucoder__code_only__steps=384 | 7 | 6 | 9 | 22 |
| diffucoder__code_only__steps=192 | diffucoder__code_only__steps=64 | 0 | 13 | 0 | 13 |
| diffucoder__code_only__steps=384 | diffucoder__code_only__steps=64 | 0 | 16 | 0 | 16 |
