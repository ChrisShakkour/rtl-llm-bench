| Run | Model | Prompt | Settings | pass@1 | Passed | pass | logic | syntax | wire_in_always | redeclared | other_semantic | unfinished | sim_timeout | Truncated | Avg tok | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| diffucoder_code_only | diffucoder | code_only | tok=768 T=0.1 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 25.6% | 40/156 | 40 | 80 | 11 | 13 | 3 | 7 | 0 | 2 | 0 | 109.2 | 78.2 |
| dreamcoder_1024_t05_code_only | dreamcoder | code_only | tok=1024 T=0.5 top_p=0.95 steps=1024 alg=entropy alg_T=0.0 eos=0.0 | 10.9% | 17/156 | 17 | 19 | 68 | 11 | 2 | 7 | 32 | 0 | 4 | 127.9 | 136.2 |
| dreamcoder_1024_t05_eos3_code_only | dreamcoder | code_only | tok=1024 T=0.5 top_p=0.95 steps=1024 alg=entropy alg_T=0.0 eos=3.0 | 9.6% | 15/156 | 15 | 21 | 72 | 12 | 3 | 4 | 28 | 1 | 4 | 130.1 | 137.7 |
| dreamcoder_768_agent | dreamcoder | agent | tok=768 T=0.1 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 5.8% | 9/156 | 9 | 18 | 106 | 0 | 5 | 7 | 11 | 0 | 35 | 524.3 | 109.4 |
| dreamcoder_768_code_only | dreamcoder | code_only | tok=768 T=0.1 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 14.7% | 23/156 | 23 | 19 | 47 | 34 | 8 | 9 | 16 | 0 | 23 | 394.2 | 80.8 |
| dreamcoder_768_verilog_eval | dreamcoder | verilog_eval | tok=768 T=0.1 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 10.9% | 17/156 | 17 | 14 | 55 | 34 | 15 | 13 | 8 | 0 | 55 | 636.0 | 87.5 |
| pilot_ve_768 | dreamcoder | verilog_eval | tok=768 T=0.1 top_p=0.95 steps=768 alg=entropy alg_T=0.0 eos=0.0 | 60.0% | 3/5 | 3 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 435.2 | 199.0 |
| qwencoder_1024_t05_code_only | qwen-coder | code_only | tok=1024 T=0.5 top_p=0.95 | 33.3% | 52/156 | 52 | 65 | 3 | 22 | 5 | 6 | 2 | 1 | 2 | 184.5 | 3.8 |
| qwencoder_code_only | qwen-coder | code_only | tok=768 T=0.1 top_p=0.95 | 30.1% | 47/156 | 47 | 63 | 6 | 24 | 7 | 7 | 1 | 1 | 1 | 172.9 | 3.7 |

Passed problems, pairwise:

| A | B | Both | Only A | Only B | Union |
|---|---|---|---|---|---|
| diffucoder_code_only | dreamcoder_1024_t05_code_only | 15 | 25 | 2 | 42 |
| diffucoder_code_only | dreamcoder_1024_t05_eos3_code_only | 14 | 26 | 1 | 41 |
| diffucoder_code_only | dreamcoder_768_agent | 6 | 34 | 3 | 43 |
| diffucoder_code_only | dreamcoder_768_code_only | 18 | 22 | 5 | 45 |
| diffucoder_code_only | dreamcoder_768_verilog_eval | 15 | 25 | 2 | 42 |
| diffucoder_code_only | pilot_ve_768 | 3 | 37 | 0 | 40 |
| diffucoder_code_only | qwencoder_1024_t05_code_only | 28 | 12 | 24 | 64 |
| diffucoder_code_only | qwencoder_code_only | 27 | 13 | 20 | 60 |
| dreamcoder_1024_t05_code_only | dreamcoder_1024_t05_eos3_code_only | 15 | 2 | 0 | 17 |
| dreamcoder_1024_t05_code_only | dreamcoder_768_agent | 3 | 14 | 6 | 23 |
| dreamcoder_1024_t05_code_only | dreamcoder_768_code_only | 13 | 4 | 10 | 27 |
| dreamcoder_1024_t05_code_only | dreamcoder_768_verilog_eval | 10 | 7 | 7 | 24 |
| dreamcoder_1024_t05_code_only | pilot_ve_768 | 3 | 14 | 0 | 17 |
| dreamcoder_1024_t05_code_only | qwencoder_1024_t05_code_only | 16 | 1 | 36 | 53 |
| dreamcoder_1024_t05_code_only | qwencoder_code_only | 15 | 2 | 32 | 49 |
| dreamcoder_1024_t05_eos3_code_only | dreamcoder_768_agent | 3 | 12 | 6 | 21 |
| dreamcoder_1024_t05_eos3_code_only | dreamcoder_768_code_only | 12 | 3 | 11 | 26 |
| dreamcoder_1024_t05_eos3_code_only | dreamcoder_768_verilog_eval | 9 | 6 | 8 | 23 |
| dreamcoder_1024_t05_eos3_code_only | pilot_ve_768 | 3 | 12 | 0 | 15 |
| dreamcoder_1024_t05_eos3_code_only | qwencoder_1024_t05_code_only | 15 | 0 | 37 | 52 |
| dreamcoder_1024_t05_eos3_code_only | qwencoder_code_only | 15 | 0 | 32 | 47 |
| dreamcoder_768_agent | dreamcoder_768_code_only | 4 | 5 | 19 | 28 |
| dreamcoder_768_agent | dreamcoder_768_verilog_eval | 4 | 5 | 13 | 22 |
| dreamcoder_768_agent | pilot_ve_768 | 0 | 9 | 3 | 12 |
| dreamcoder_768_agent | qwencoder_1024_t05_code_only | 7 | 2 | 45 | 54 |
| dreamcoder_768_agent | qwencoder_code_only | 7 | 2 | 40 | 49 |
| dreamcoder_768_code_only | dreamcoder_768_verilog_eval | 13 | 10 | 4 | 27 |
| dreamcoder_768_code_only | pilot_ve_768 | 2 | 21 | 1 | 24 |
| dreamcoder_768_code_only | qwencoder_1024_t05_code_only | 20 | 3 | 32 | 55 |
| dreamcoder_768_code_only | qwencoder_code_only | 20 | 3 | 27 | 50 |
| dreamcoder_768_verilog_eval | pilot_ve_768 | 3 | 14 | 0 | 17 |
| dreamcoder_768_verilog_eval | qwencoder_1024_t05_code_only | 13 | 4 | 39 | 56 |
| dreamcoder_768_verilog_eval | qwencoder_code_only | 13 | 4 | 34 | 51 |
| pilot_ve_768 | qwencoder_1024_t05_code_only | 3 | 0 | 49 | 52 |
| pilot_ve_768 | qwencoder_code_only | 3 | 0 | 44 | 47 |
| qwencoder_1024_t05_code_only | qwencoder_code_only | 43 | 9 | 4 | 56 |
