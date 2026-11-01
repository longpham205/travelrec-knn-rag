# ADR-0005: Kho tài liệu RAG lấy từ Wikivoyage và Wikipedia

- Trạng thái: Chấp nhận
- Ngày: 01/11/2026

## Bối cảnh

ViHoRec không công bố nội dung review, nên không có văn bản cho RAG. Kho 140 bài của bản demo cũ không rõ nguồn gốc.

## Quyết định

- Lấy Wikivoyage (tiếng Việt và tiếng Anh) và Wikipedia tiếng Việt qua MediaWiki API, lưu kèm URL và `revid`.
- Dùng cả tài liệu tiếng Anh vì Wikivoyage tiếng Việt mỏng ở nhiều thành phố; Gemini dịch ý khi trả lời.
- Bộ câu hỏi đánh giá sinh bằng Gemini từ chính các đoạn văn (biết đoạn gốc nên đo được phần tìm kiếm),
  rồi nhóm duyệt lại một mẫu và tự viết thêm câu hỏi.

## Hệ quả

- Nguồn và giấy phép rõ ràng (CC BY-SA), tái lập được.
- Wiki không có giá cả, giờ mở cửa cập nhật; prompt phải yêu cầu không bịa những thông tin này.
- Câu hỏi sinh tự động có thể giống nguyên văn đoạn gốc, làm BM25 được điểm cao giả tạo; vì vậy báo cáo
  điểm riêng trên câu hỏi tự viết.
