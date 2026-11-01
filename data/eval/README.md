# Bộ câu hỏi đánh giá RAG

Mỗi dòng một câu hỏi (JSON Lines). Các trường: `gold_chunk`, `gold_page`, `gold_text` (đoạn văn gốc), `city`,
`source`, `generator`, `question`, `answer`. `question = null` nghĩa là người ra đề bỏ qua đoạn đó.
Không bao giờ đưa các câu này vào kho tài liệu.

| File | Ai ra đề | Cách tạo | Số câu |
|---|---|---|---|
| `qa_generated.jsonl` | Gemini (gemini-3.5-flash, gemini-3-flash-preview, gemini-3.5-flash-lite) | `scripts/04_generate_qa.py`, seed 42, 12 đoạn mỗi thành phố | 84 / 108 đoạn |
| `qa_claude.jsonl` | Một phiên Claude riêng (Claude Opus 5.5), không được đọc code hay tài liệu của dự án | Đoạn nguồn chọn bằng `tools/make_independent_qa_source.py` (seed 2026, 14 đoạn mỗi thành phố, không trùng `qa_generated`); yêu cầu ở dưới | 102 / 114 đoạn |
| `qa_out_of_scope.jsonl` | Claude (phiên chính) | 20 câu ngoài phạm vi: nơi khác (Hà Nội, Sa Pa, Hạ Long…), thông tin thời gian thực (thời tiết ngày mai, giá vé hôm nay), câu không liên quan; không có đoạn gốc | 20 |

Các bộ chưa được nhóm duyệt. Báo cáo kết quả tách riêng từng file. Bộ ngoài phạm vi là bản khởi đầu, nhóm nên bổ sung
câu do người thật viết.

## Yêu cầu đã giao cho phiên ra đề độc lập (01/11/2026)

> Bạn là người ra đề độc lập cho một bộ câu hỏi đánh giá hệ thống tư vấn du lịch. Chỉ đọc đúng một file đầu vào và
> ghi đúng một file đầu ra; KHÔNG đọc thư mục `backend/`, `scripts/`, `docs/`, `notebooks/` hay bất kỳ file nào khác
> trong dự án (để đề không bị ảnh hưởng bởi cách hệ thống được xây dựng).
>
> Với MỖI đoạn, viết 1 câu hỏi mà một khách du lịch Việt Nam có thể hỏi và đoạn văn đó trả lời được, kèm đáp án ngắn:
> - Câu hỏi bằng tiếng Việt tự nhiên, như người dùng thật gõ vào ô chat; diễn đạt lại bằng lời của mình, KHÔNG chép
>   nguyên cụm từ dài trong đoạn.
> - Câu hỏi phải nêu tên thành phố hoặc địa danh để hiểu được khi đứng riêng.
> - Ưu tiên thông tin hữu ích cho khách du lịch (đi lại, ăn uống, tham quan, thời điểm, lưu ý, chi phí). Tránh câu vụn
>   vặt ít giá trị (ví dụ địa chỉ một khách sạn nhỏ cụ thể, số liệu thống kê hành chính).
> - Đáp án ngắn (dưới 30 từ), bằng tiếng Việt, lấy từ đoạn văn; không thêm thông tin đoạn văn không có.
> - Nếu đoạn văn không có thông tin hữu ích cho khách du lịch, để `question` và `answer` là null.
