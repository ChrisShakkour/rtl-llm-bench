| Run | Model | Prompt | Settings | pass@1 | Passed | pass | logic | syntax | wire_in_always | redeclared | other_semantic | unfinished | sim_timeout | Truncated | Avg tok | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder-instruct | code_only | tok=256 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 16.7% | 26/156 | 26 | 27 | 20 | 9 | 6 | 12 | 56 | 0 | 63 | 182.9 | 13.8 |
| diffucoder-instruct__code_only__max_new_tokens=384 | diffucoder-instruct | code_only | tok=384 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 16.0% | 25/156 | 25 | 43 | 30 | 6 | 8 | 14 | 29 | 1 | 37 | 227.8 | 24.9 |
| diffucoder-instruct__code_only__max_new_tokens=512 | diffucoder-instruct | code_only | tok=512 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 15.4% | 24/156 | 24 | 43 | 34 | 8 | 10 | 11 | 25 | 1 | 15 | 259.5 | 39.8 |
| diffucoder__code_only__max_new_tokens=256 | diffucoder | code_only | tok=256 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 25.6% | 40/156 | 40 | 76 | 12 | 10 | 2 | 8 | 6 | 2 | 5 | 111.0 | 13.6 |
| diffucoder__code_only__max_new_tokens=384 | diffucoder | code_only | tok=384 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 25.6% | 40/156 | 40 | 75 | 19 | 12 | 4 | 5 | 0 | 1 | 0 | 111.6 | 24.9 |
| diffucoder__code_only__max_new_tokens=512 | diffucoder | code_only | tok=512 T=0.1 top_p=0.95 alg=entropy alg_T=0.0 eos=0.0 | 25.6% | 40/156 | 40 | 75 | 19 | 11 | 5 | 6 | 0 | 0 | 0 | 112.0 | 39.8 |

Passed problems, pairwise:

| A | B | Both | Only A | Only B | Union |
|---|---|---|---|---|---|
| diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder-instruct__code_only__max_new_tokens=384 | 20 | 6 | 5 | 31 |
| diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder-instruct__code_only__max_new_tokens=512 | 18 | 8 | 6 | 32 |
| diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder__code_only__max_new_tokens=256 | 22 | 4 | 18 | 44 |
| diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder__code_only__max_new_tokens=384 | 21 | 5 | 19 | 45 |
| diffucoder-instruct__code_only__max_new_tokens=256 | diffucoder__code_only__max_new_tokens=512 | 21 | 5 | 19 | 45 |
| diffucoder-instruct__code_only__max_new_tokens=384 | diffucoder-instruct__code_only__max_new_tokens=512 | 19 | 6 | 5 | 30 |
| diffucoder-instruct__code_only__max_new_tokens=384 | diffucoder__code_only__max_new_tokens=256 | 22 | 3 | 18 | 43 |
| diffucoder-instruct__code_only__max_new_tokens=384 | diffucoder__code_only__max_new_tokens=384 | 21 | 4 | 19 | 44 |
| diffucoder-instruct__code_only__max_new_tokens=384 | diffucoder__code_only__max_new_tokens=512 | 21 | 4 | 19 | 44 |
| diffucoder-instruct__code_only__max_new_tokens=512 | diffucoder__code_only__max_new_tokens=256 | 20 | 4 | 20 | 44 |
| diffucoder-instruct__code_only__max_new_tokens=512 | diffucoder__code_only__max_new_tokens=384 | 19 | 5 | 21 | 45 |
| diffucoder-instruct__code_only__max_new_tokens=512 | diffucoder__code_only__max_new_tokens=512 | 19 | 5 | 21 | 45 |
| diffucoder__code_only__max_new_tokens=256 | diffucoder__code_only__max_new_tokens=384 | 39 | 1 | 1 | 41 |
| diffucoder__code_only__max_new_tokens=256 | diffucoder__code_only__max_new_tokens=512 | 39 | 1 | 1 | 41 |
| diffucoder__code_only__max_new_tokens=384 | diffucoder__code_only__max_new_tokens=512 | 40 | 0 | 0 | 40 |
