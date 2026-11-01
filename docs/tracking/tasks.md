# Danh sách việc

Cập nhật khi nhận hoặc xong việc. Cột "Ai" ghi tên thành viên phụ trách.

## Đang làm / sắp làm

| Việc | Giai đoạn | Ai | Ghi chú |
|---|---|---|---|
| Phân tích kết quả theo độ dài lịch sử (1–2, 3–5, >5 khách sạn) và theo từng thành phố | 2 | | Bài báo có làm theo độ dài lịch sử, nên so sánh |
| Quyết định: có thêm biến thể đánh giá "cho phép gợi ý lại khách sạn đã ở" không | 2 | | 9,3% khách sạn test là nơi đã ở (xem log 01/11) |
| Thử shrinkage cho UserKNN/ItemKNN | 2 | | Thêm vào lưới tham số trong config |
| Bổ sung trang wiki cho Phan Thiết (Mũi Né…) và Quy Nhơn | 3 | | Kiểm tra lại bảng độ phủ |
| Chạy thử adapter với dịch vụ thật khi có key (OpenAI, Claude, Groq…) và Ollama tại máy | 6 | | Hiện chỉ Gemini đã chạy thật |

## Sau đó

| Việc | Giai đoạn |
|---|---|
| Chạy bước 04, nhóm duyệt ≥150 câu → `qa_verified.jsonl` | 4 |
| Mỗi người viết ~20 câu hỏi thật + ~30 câu ngoài phạm vi → `qa_manual.jsonl` | 4 |
| Cài sentence-transformers, chạy `06_eval_rag` cho các thí nghiệm trong config; thử thêm embedding `multilingual-e5-small`, `bkai-foundation-models/vietnamese-bi-encoder`, `gemini-embedding-2`, reranker, các cách chia đoạn | 5 |
| Chấm câu trả lời: F1, độ bám tài liệu, tỉ lệ từ chối đúng | 6 |
| Notebook kết quả, slide, báo cáo | 8 |

## Đã xong

- Khung dự án, pipeline 01–06, API, web, tài liệu (01/11/2026)
- Notebook EDA ViHoRec (01/11/2026)
- LLM, embedding, retriever, chunking thay được bằng config; phần tư vấn chạy thật với Gemini (01/11/2026)
