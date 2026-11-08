| LLM trả lời | giám khảo | bộ câu hỏi | n | tìm được đoạn gốc | đúng | đúng + một phần | đúng khi tìm được đoạn gốc | bám tài liệu | có trích nguồn | từ chối sai (trong phạm vi) | từ chối đúng (ngoài phạm vi) | F1 theo từ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| groq/qwen/qwen3.8-27b | claude/phien-doc-lap | qa_claude.jsonl | 25 | 0.36 | 0.36 | 0.44 | 1.0 | 0.96 | 0.96 | 0.56 | nan | 0.189 |
| groq/qwen/qwen3.8-27b | claude/phien-doc-lap | qa_generated.jsonl | 25 | 0.72 | 0.72 | 0.76 | 1.0 | 0.92 | 1.0 | 0.2 | nan | 0.33 |
| groq/qwen/qwen3.8-27b | claude/phien-doc-lap | qa_out_of_scope.jsonl | 20 | nan | nan | nan | nan | 1.0 | 0.8 | nan | 0.95 | nan |
| groq/qwen/qwen3.8-27b | gemini/gemini-3.5-flash | qa_claude.jsonl | 25 | 0.36 | 0.32 | 0.4 | 0.889 | 1.0 | 0.96 | 0.56 | nan | 0.189 |
| groq/qwen/qwen3.8-27b | gemini/gemini-3.5-flash | qa_generated.jsonl | 25 | 0.72 | 0.72 | 0.76 | 1.0 | 0.96 | 1.0 | 0.2 | nan | 0.33 |
| groq/qwen/qwen3.8-27b | gemini/gemini-3.5-flash | qa_out_of_scope.jsonl | 20 | nan | nan | nan | nan | 0.95 | 0.8 | nan | 0.95 | nan |
| groq/qwen/qwen3.8-27b | groq/openai/gpt-oss-120b | qa_claude.jsonl | 25 | 0.36 | 0.24 | 0.32 | 0.667 | 1.0 | 0.96 | 0.56 | nan | 0.189 |
| groq/qwen/qwen3.8-27b | groq/openai/gpt-oss-120b | qa_generated.jsonl | 25 | 0.72 | 0.68 | 0.76 | 0.944 | 1.0 | 1.0 | 0.2 | nan | 0.33 |
| groq/qwen/qwen3.8-27b | groq/openai/gpt-oss-120b | qa_out_of_scope.jsonl | 20 | nan | nan | nan | nan | 1.0 | 0.8 | nan | 0.95 | nan |
| groq/qwen/qwen3.8-27b @city_k10 | claude/phien-doc-lap | qa_claude.jsonl | 25 | 0.48 | 0.48 | 0.6 | 1.0 | 0.96 | 1.0 | 0.4 | nan | 0.199 |
| groq/qwen/qwen3.8-27b @city_k10 | claude/phien-doc-lap | qa_generated.jsonl | 25 | 0.76 | 0.76 | 0.8 | 1.0 | 0.92 | 1.0 | 0.16 | nan | 0.316 |
| groq/qwen/qwen3.8-27b @city_k10 | claude/phien-doc-lap | qa_out_of_scope.jsonl | 20 | nan | nan | nan | nan | 1.0 | 0.75 | nan | 0.95 | nan |
| openai/gpt-5.4-nano @llm_bench | claude/phien-doc-lap | qa_claude.jsonl | 8 | 0.25 | 0.25 | 0.375 | 1.0 | 1.0 | 1.0 | 0.625 | nan | 0.225 |
| openai/gpt-5.4-nano @llm_bench | claude/phien-doc-lap | qa_generated.jsonl | 10 | 0.7 | 0.7 | 0.8 | 1.0 | 0.8 | 1.0 | 0.1 | nan | 0.226 |
| openai/gpt-5.4-nano @llm_bench | claude/phien-doc-lap | qa_out_of_scope.jsonl | 12 | nan | nan | nan | nan | 0.917 | 0.75 | nan | 0.833 | nan |
| openai/gpt-5.6-luna @llm_bench | claude/phien-doc-lap | qa_claude.jsonl | 8 | 0.25 | 0.25 | 0.375 | 1.0 | 1.0 | 0.875 | 0.625 | nan | 0.226 |
| openai/gpt-5.6-luna @llm_bench | claude/phien-doc-lap | qa_generated.jsonl | 10 | 0.7 | 0.7 | 0.8 | 1.0 | 1.0 | 1.0 | 0.1 | nan | 0.255 |
| openai/gpt-5.6-luna @llm_bench | claude/phien-doc-lap | qa_out_of_scope.jsonl | 12 | nan | nan | nan | nan | 1.0 | 0.5 | nan | 0.833 | nan |

Độ đồng ý giữa các giám khảo (cùng câu trả lời):

| giám khảo A | giám khảo B | số câu chung | đồng ý 'đúng' | đồng ý 'bám tài liệu' | đồng ý 'từ chối' |
|---|---|---|---|---|---|
| claude/phien-doc-lap | gemini/gemini-3.5-flash | 70 | 0.971 | 0.957 | 1.0 |
| claude/phien-doc-lap | groq/openai/gpt-oss-120b | 70 | 0.914 | 0.957 | 1.0 |
| gemini/gemini-3.5-flash | groq/openai/gpt-oss-120b | 70 | 0.943 | 0.971 | 1.0 |
