| LLM trả lời | bộ câu hỏi | n | tìm được đoạn gốc | đúng | đúng + một phần | đúng khi tìm được đoạn gốc | bám tài liệu | có trích nguồn | từ chối sai (trong phạm vi) | từ chối đúng (ngoài phạm vi) | F1 theo từ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| groq/qwen/qwen3.8-27b | qa_claude.jsonl | 25 | 0.36 | 0.32 | 0.4 | 0.889 | 1.0 | 0.96 | 0.56 | nan | 0.189 |
| groq/qwen/qwen3.8-27b | qa_generated.jsonl | 25 | 0.72 | 0.72 | 0.76 | 1.0 | 0.96 | 1.0 | 0.2 | nan | 0.33 |
| groq/qwen/qwen3.8-27b | qa_out_of_scope.jsonl | 20 | nan | nan | nan | nan | 0.95 | 0.8 | nan | 0.95 | nan |
