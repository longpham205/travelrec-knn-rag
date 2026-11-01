| thí nghiệm | bộ câu hỏi | n | số đoạn | Hit@1 | Hit@3 | Hit@5 | Hit@10 | MRR | ms/câu |
|---|---|---|---|---|---|---|---|---|---|
| dense_minilm | qa_claude.jsonl | 102 | 1267 | 0.1863 | 0.3627 | 0.4118 | 0.5294 | 0.2871 | 14.1 |
| dense_minilm | qa_generated.jsonl | 84 | 1267 | 0.2619 | 0.369 | 0.5 | 0.619 | 0.3515 | 15.9 |
| dense_e5_small | qa_claude.jsonl | 102 | 1267 | 0.3039 | 0.402 | 0.4608 | 0.5 | 0.3608 | 14.2 |
| dense_e5_small | qa_generated.jsonl | 84 | 1267 | 0.3214 | 0.5 | 0.5595 | 0.6548 | 0.4266 | 15.3 |
| dense_e5_base | qa_claude.jsonl | 102 | 1267 | 0.3039 | 0.4216 | 0.4804 | 0.5686 | 0.3811 | 26.5 |
| dense_e5_base | qa_generated.jsonl | 84 | 1267 | 0.4167 | 0.5833 | 0.619 | 0.7262 | 0.5187 | 28.0 |
| hybrid_rrf | qa_claude.jsonl | 102 | 1267 | 0.3137 | 0.3824 | 0.4314 | 0.4902 | 0.3641 | 35.3 |
| hybrid_rrf | qa_generated.jsonl | 84 | 1267 | 0.3214 | 0.5 | 0.5833 | 0.619 | 0.4202 | 41.8 |
| hybrid_weighted | qa_claude.jsonl | 102 | 1267 | 0.3039 | 0.4412 | 0.4706 | 0.5392 | 0.3784 | 35.0 |
| hybrid_weighted | qa_generated.jsonl | 84 | 1267 | 0.381 | 0.5714 | 0.631 | 0.7262 | 0.4967 | 41.2 |
| hybrid_rerank | qa_claude.jsonl | 102 | 1267 | 0.4216 | 0.4706 | 0.4902 | 0.5196 | 0.4553 | 1276.1 |
| hybrid_rerank | qa_generated.jsonl | 84 | 1267 | 0.4762 | 0.631 | 0.6429 | 0.6786 | 0.5554 | 1282.6 |
| hybrid_rrf_sentence | qa_claude.jsonl | 102 | 1981 | 0.3529 | 0.4216 | 0.4804 | 0.5196 | 0.399 | 39.0 |
| hybrid_rrf_sentence | qa_generated.jsonl | 84 | 1981 | 0.3929 | 0.5357 | 0.5595 | 0.6071 | 0.4699 | 48.2 |
| hybrid_rrf_fixed | qa_claude.jsonl | 102 | 1023 | 0.3137 | 0.3922 | 0.4216 | 0.4608 | 0.3601 | 34.6 |
| hybrid_rrf_fixed | qa_generated.jsonl | 84 | 1023 | 0.3095 | 0.4881 | 0.5238 | 0.5952 | 0.4094 | 39.0 |
| bm25 | qa_claude.jsonl | 102 | 1267 | 0.2941 | 0.3529 | 0.3824 | 0.4118 | 0.3342 | 6.7 |
| bm25 | qa_generated.jsonl | 84 | 1267 | 0.2976 | 0.4524 | 0.4881 | 0.5 | 0.3761 | 9.7 |
| tfidf | qa_claude.jsonl | 102 | 1267 | 0.2745 | 0.3627 | 0.3922 | 0.4314 | 0.3297 | 1.4 |
| tfidf | qa_generated.jsonl | 84 | 1267 | 0.25 | 0.4405 | 0.4762 | 0.5119 | 0.3482 | 1.4 |
