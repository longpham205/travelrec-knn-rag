# Danh sách việc

Cập nhật khi nhận hoặc xong việc. Cột "Ai" ghi tên thành viên phụ trách.

## Đang làm / sắp làm

| Việc | Giai đoạn | Ai | Ghi chú |
|---|---|---|---|
| Chạy thử adapter với dịch vụ thật khi có key (OpenAI, Claude, Groq…) và Ollama tại máy | 6 | | Hiện chỉ Gemini đã chạy thật |

## Sau đó

| Việc | Giai đoạn |
|---|---|
| Nhóm duyệt 186 câu trong `qa_generated.jsonl` và `qa_claude.jsonl` (loại câu kém, ghi tỉ lệ loại) → `qa_verified.jsonl` | 4 |
| Mỗi người viết ~20 câu hỏi thật + ~30 câu ngoài phạm vi → `qa_manual.jsonl` | 4 |
| (Tuỳ chọn) Thử thêm embedding qua API (`gemini-embedding-2`, OpenAI), `vietnamese-bi-encoder` (cần tách từ), reranker `bge-reranker-v2-m3` | 5 |
| Chấm câu trả lời: F1, độ bám tài liệu, tỉ lệ từ chối đúng | 6 |
| Notebook kết quả, slide, báo cáo | 8 |

## Đã xong

- Khung dự án, pipeline 01–06, API, web, tài liệu (01/11/2026)
- Notebook EDA ViHoRec (01/11/2026)
- LLM, embedding, retriever, chunking thay được bằng config; phần tư vấn chạy thật với Gemini (01/11/2026)
- Giai đoạn 2: shrinkage, phân tích theo độ dài lịch sử và theo thành phố (01/11/2026)
- Giai đoạn 3: kho tài liệu 34 trang; giai đoạn 5: so sánh 10 cấu hình tìm kiếm, chọn dense e5-base (02/11/2026)
