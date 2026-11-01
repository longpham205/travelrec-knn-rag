# Danh sách việc

Cập nhật khi nhận hoặc xong việc. Cột "Ai" ghi tên thành viên phụ trách.

## Đang làm / sắp làm

| Việc | Giai đoạn | Ai | Ghi chú |
|---|---|---|---|
| Lấy Gemini API key, điền `.env` | 4, 7 | | Mở khoá phần tư vấn và bước 04 |
| Notebook EDA ViHoRec (phân bố theo thành phố, độ dài lịch sử, độ phổ biến) | 1 | | `notebooks/01_eda_vihorec.ipynb` |
| Phân tích kết quả theo độ dài lịch sử (2, 3–5, >5 khách sạn) | 2 | | Bài báo có làm, nên so sánh |
| Thử shrinkage cho UserKNN/ItemKNN | 2 | | Thêm vào lưới tham số trong config |
| Bổ sung trang wiki cho Phan Thiết (Mũi Né…) và Quy Nhơn | 3 | | Kiểm tra lại bảng độ phủ |
| Kiểm tra tên model Gemini mới nhất | 6 | | Đang để `gemini-2.5-flash` |

## Sau đó

| Việc | Giai đoạn |
|---|---|
| Chạy bước 04, nhóm duyệt ≥150 câu → `qa_verified.jsonl` | 4 |
| Mỗi người viết ~20 câu hỏi thật + ~30 câu ngoài phạm vi → `qa_manual.jsonl` | 4 |
| Cài sentence-transformers, so sánh BM25 / Dense / Hybrid; model ứng viên: `multilingual-e5-small`, `paraphrase-multilingual-MiniLM-L12-v2`, `bkai-foundation-models/vietnamese-bi-encoder`; so cosine với Euclid và ảnh hưởng của k | 5 |
| Chấm câu trả lời: F1, độ bám tài liệu, tỉ lệ từ chối đúng | 6 |
| Notebook kết quả, slide, báo cáo | 8 |

## Đã xong

- Khung dự án, pipeline 01–06, API, web, tài liệu (01/11/2026)
