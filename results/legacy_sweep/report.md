| Run | Model | Prompt | Settings | pass@1 | Passed | pass | logic | syntax | wire_in_always | redeclared | other_semantic | unfinished | sim_timeout | Truncated | Avg tok | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| alg_maskgit | dreamcoder | code_only | tok=768 T=0.1 top_p=0.95 steps=768 alg=maskgit_plus alg_T=0.0 eos=0.0 | 25.0% | 3/12 | 3 | 2 | 3 | 2 | 0 | 0 | 2 | 0 | 3 | 280.1 | 45.9 |
| alg_topk_margin | dreamcoder | code_only | tok=768 T=0.1 top_p=0.95 steps=768 alg=topk_margin alg_T=0.0 eos=0.0 | 25.0% | 3/12 | 3 | 2 | 3 | 2 | 0 | 0 | 2 | 0 | 3 | 280.1 | 51.6 |
| base | dreamcoder | code_only | tok=768 T=0.1 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 25.0% | 3/12 | 3 | 2 | 3 | 2 | 0 | 0 | 2 | 0 | 2 | 268.8 | 78.5 |
| len_1024 | dreamcoder | code_only | tok=1024 T=0.1 top_p=0.95 steps=1024 alg=entropy alg_T=0.0 eos=0.0 | 41.7% | 5/12 | 5 | 2 | 1 | 2 | 0 | 0 | 2 | 0 | 2 | 290.3 | 81.4 |
| len_512 | dreamcoder | code_only | tok=512 T=0.1 top_p=0.95 steps=512 alg=entropy alg_T=0.0 eos=0.0 | 25.0% | 3/12 | 3 | 2 | 4 | 1 | 0 | 0 | 2 | 0 | 4 | 280.8 | 22.9 |
| steps_192 | dreamcoder | code_only | tok=768 T=0.1 top_p=0.95 steps=192 alg=entropy alg_T=0.0 eos=0.0 | 0.0% | 0/12 | 0 | 1 | 2 | 0 | 0 | 0 | 9 | 0 | 5 | 408.6 | 11.7 |
| steps_384 | dreamcoder | code_only | tok=768 T=0.1 top_p=0.95 steps=384 alg=entropy alg_T=0.0 eos=0.0 | 8.3% | 1/12 | 1 | 0 | 10 | 0 | 0 | 0 | 1 | 0 | 1 | 242.5 | 23.4 |
| temp_0 | dreamcoder | code_only | tok=768 T=0.0 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 25.0% | 3/12 | 3 | 5 | 1 | 2 | 0 | 0 | 1 | 0 | 2 | 263.4 | 45.0 |
| temp_0.5 | dreamcoder | code_only | tok=768 T=0.5 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 41.7% | 5/12 | 5 | 2 | 2 | 2 | 1 | 0 | 0 | 0 | 0 | 113.7 | 46.9 |

Passed problems, pairwise:

| A | B | Both | Only A | Only B | Union |
|---|---|---|---|---|---|
| alg_maskgit | alg_topk_margin | 3 | 0 | 0 | 3 |
| alg_maskgit | base | 3 | 0 | 0 | 3 |
| alg_maskgit | len_1024 | 3 | 0 | 2 | 5 |
| alg_maskgit | len_512 | 3 | 0 | 0 | 3 |
| alg_maskgit | steps_192 | 0 | 3 | 0 | 3 |
| alg_maskgit | steps_384 | 1 | 2 | 0 | 3 |
| alg_maskgit | temp_0 | 3 | 0 | 0 | 3 |
| alg_maskgit | temp_0.5 | 3 | 0 | 2 | 5 |
| alg_topk_margin | base | 3 | 0 | 0 | 3 |
| alg_topk_margin | len_1024 | 3 | 0 | 2 | 5 |
| alg_topk_margin | len_512 | 3 | 0 | 0 | 3 |
| alg_topk_margin | steps_192 | 0 | 3 | 0 | 3 |
| alg_topk_margin | steps_384 | 1 | 2 | 0 | 3 |
| alg_topk_margin | temp_0 | 3 | 0 | 0 | 3 |
| alg_topk_margin | temp_0.5 | 3 | 0 | 2 | 5 |
| base | len_1024 | 3 | 0 | 2 | 5 |
| base | len_512 | 3 | 0 | 0 | 3 |
| base | steps_192 | 0 | 3 | 0 | 3 |
| base | steps_384 | 1 | 2 | 0 | 3 |
| base | temp_0 | 3 | 0 | 0 | 3 |
| base | temp_0.5 | 3 | 0 | 2 | 5 |
| len_1024 | len_512 | 3 | 2 | 0 | 5 |
| len_1024 | steps_192 | 0 | 5 | 0 | 5 |
| len_1024 | steps_384 | 1 | 4 | 0 | 5 |
| len_1024 | temp_0 | 3 | 2 | 0 | 5 |
| len_1024 | temp_0.5 | 5 | 0 | 0 | 5 |
| len_512 | steps_192 | 0 | 3 | 0 | 3 |
| len_512 | steps_384 | 1 | 2 | 0 | 3 |
| len_512 | temp_0 | 3 | 0 | 0 | 3 |
| len_512 | temp_0.5 | 3 | 0 | 2 | 5 |
| steps_192 | steps_384 | 0 | 0 | 1 | 1 |
| steps_192 | temp_0 | 0 | 0 | 3 | 3 |
| steps_192 | temp_0.5 | 0 | 0 | 5 | 5 |
| steps_384 | temp_0 | 1 | 0 | 2 | 3 |
| steps_384 | temp_0.5 | 1 | 0 | 4 | 5 |
| temp_0 | temp_0.5 | 3 | 0 | 2 | 5 |
