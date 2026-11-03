# Danh sách việc

Cập nhật khi nhận hoặc xong việc. Cột "Ai" ghi tên thành viên phụ trách.

## Đang làm / sắp làm

| Việc | Giai đoạn | Ai | Ghi chú |
|---|---|---|---|
| Chạy thử adapter với dịch vụ thật khi có key (OpenAI, Claude…) và Ollama tại máy | 6 | | Gemini và Groq đã chạy thật |

## Sau đó

| Việc | Giai đoạn |
|---|---|
| Nhóm duyệt 186 câu trong `qa_generated.jsonl` và `qa_claude.jsonl` (loại câu kém, ghi tỉ lệ loại) → `qa_verified.jsonl` | 4 |
| Mỗi người viết ~20 câu hỏi thật + ~30 câu ngoài phạm vi → `qa_manual.jsonl` | 4 |
| (Tuỳ chọn) Thử thêm embedding qua API (`gemini-embedding-2`, OpenAI), `vietnamese-bi-encoder` (cần tách từ), reranker `bge-reranker-v2-m3` | 5 |
| (Tuỳ chọn) So sánh LLM trả lời: thêm vào `rag.answer_eval.answer_llms` rồi chạy `07_eval_answers.py` (chú ý quota giám khảo) | 6 |
| Chạy bù 20 câu ngoài phạm vi với cấu hình mới (`07_eval_answers.py --answers-only`, khi Groq còn quota) rồi cho Claude chấm | 6 |
| (Tuỳ chọn) Cải thiện tiếp tìm kiếm: phân biệt đoạn trong cùng thành phố (reranker `bge-reranker-v2-m3`, embedding `bge-m3`) | 5 |
| Notebook kết quả, slide, báo cáo | 8 |

## Đã xong

- Khung dự án, pipeline 01–06, API, web, tài liệu (01/11/2026)
- Notebook EDA ViHoRec (01/11/2026)
- LLM, embedding, retriever, chunking thay được bằng config; phần tư vấn chạy thật với Gemini (01/11/2026)
- Giai đoạn 2: shrinkage, phân tích theo độ dài lịch sử và theo thành phố (01/11/2026)
- Giai đoạn 3: kho tài liệu 34 trang; giai đoạn 5: so sánh 10 cấu hình tìm kiếm, chọn dense e5-base (02/11/2026)
- Chatbot tư vấn (nhớ thành phố, tự chọn RAG/KNN), hồ sơ 270 khách sạn tra từ web; báo cáo Chương 3 cập nhật theo chatbot (03/11/2026)
