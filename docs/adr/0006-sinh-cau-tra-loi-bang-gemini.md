# ADR-0006: Sinh câu trả lời bằng Gemini; giao diện HTML thuần

- Trạng thái: Chấp nhận; phần chọn Gemini làm LLM duy nhất **thay thế bởi [ADR-0007](0007-thanh-phan-rag-thay-duoc-bang-config.md)**
- Ngày: 01/11/2026

## Bối cảnh

Cần một mô hình ngôn ngữ trả lời tiếng Việt tốt, chi phí thấp, và một giao diện demo đơn giản.

## Quyết định

- **Gemini** (bản Flash) qua thư viện `google-genai`: có gói miễn phí, tiếng Việt tốt. Tên model đặt trong config.
  Key đặt trong `.env`, không commit.
- Prompt bắt buộc trích nguồn dạng [1], [2] và nói rõ khi tài liệu không có thông tin.
- Không có key thì backend vẫn chạy, chỉ tắt `/api/advise` (trả 503).
- **Giao diện HTML/CSS/JS thuần** chia ES modules, FastAPI phục vụ trực tiếp. Không dùng React/Vue vì demo chỉ có
  hai chức năng và trọng tâm đề tài là KNN và RAG, không phải frontend.

## Hệ quả

- Bản miễn phí giới hạn số lần gọi: script sinh câu hỏi phải lưu từng câu và chạy lại được.
- Kết quả có thể thay đổi giữa các lần gọi; khi đánh giá phần trả lời cần cố định model và temperature, ghi lại
  trong log.
- Nếu sau này thêm bản đồ, nhiều trang hoặc đăng nhập thì cân nhắc chuyển frontend sang Vite + React (ADR mới).
