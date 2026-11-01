# ADR-0007: Mọi thành phần RAG thay được bằng config

- Trạng thái: Chấp nhận (thay thế phần "Gemini" của [ADR-0006](0006-sinh-cau-tra-loi-bang-gemini.md))
- Ngày: 01/11/2026

## Bối cảnh

Nhóm muốn thử nhiều nhà cung cấp LLM, nhiều model embedding, nhiều cách tìm kiếm và chia đoạn để so sánh,
thay vì cố định Gemini + BM25 + chia theo mục. Phần so sánh này cũng chính là nội dung "khai phá dữ liệu"
của phần RAG.

## Quyết định

- Mỗi loại thành phần có một giao diện chung và một **registry** (tên trong config → class):

  | Thành phần | Giao diện | Lựa chọn |
  |---|---|---|
  | LLM (`rag/llm.py`) | `generate(prompt, system, json_mode)` | gemini, openai, anthropic, groq, openrouter, deepseek, ollama, openai_compatible |
  | Embedding (`rag/embeddings.py`) | `encode(texts, kind)` | sentence_transformers, openai, gemini, ollama và các dịch vụ tương thích OpenAI |
  | Retriever (`rag/retrievers.py`) | `search(query, k)` | bm25, tfidf, dense, hybrid (rrf / weighted), rerank |
  | Reranker (`rag/rerankers.py`) | `score(query, passages)` | cross_encoder, llm |
  | Chunker (`rag/chunking.py`) | `split(page)` | section, fixed, sentence, semantic |

- **Tự viết adapter** cho từng nhà cung cấp thay vì dùng thư viện gộp (LiteLLM…): chỉ 3 SDK chính (google-genai,
  openai, anthropic), mỗi adapter vài chục dòng, dễ đọc khi trình bày. Một adapter OpenAI dùng chung cho mọi dịch
  vụ cùng định dạng API (Groq, OpenRouter, DeepSeek, Ollama, LM Studio, vLLM) bằng cách đổi `base_url`.
- Thư viện của nhà cung cấp chỉ được import khi dùng tới. Thiếu thư viện hoặc thiếu key thì phần tư vấn tự tắt
  (web vẫn chạy phần gợi ý), còn script đánh giá bỏ qua thí nghiệm đó kèm cảnh báo.
- Tham số gõ sai trong config gây lỗi ngay (không lặng lẽ bỏ qua).
- `scripts/06_eval_rag.py` chạy mọi mục trong `rag.experiments`, mỗi mục đổi được cách chia đoạn và/hoặc retriever.
- **Đánh giá không phụ thuộc cách chia đoạn:** câu hỏi lưu kèm trang và nội dung đoạn gốc (`gold_page`,
  `gold_text`); đoạn tìm được tính là đúng nếu cùng trang và trùng ≥ 50% âm tiết so với đoạn ngắn hơn.

## Hệ quả

- Đổi nhà cung cấp hay model chỉ cần sửa `backend/configs/default.yaml` và điền key vào `.env`.
- Code dài hơn và nhiều đường đi hơn. Các adapter được test bằng client giả (đúng tham số gửi đi, đúng cách đọc
  kết quả); **chỉ Gemini đã chạy thử với dịch vụ thật** (01/11/2026). Các nhà cung cấp khác cần chạy thử khi có key.
- Claude: không gửi `temperature` (API trả 400 từ 21/10/2026), bật `fallbacks: default` mặc định; model không hỗ trợ
  fallbacks thì đặt `fallbacks: null`.
- Với vector đã chuẩn hoá L2, cosine, tích vô hướng và khoảng cách Euclid cho cùng thứ hạng
  (‖a − b‖² = 2 − 2·cos), nên retriever dense chỉ có một độ đo; không cần thí nghiệm so sánh các độ đo này.
- Thêm lựa chọn mới: viết một class (hoặc hàm dựng) rồi đăng ký tên bằng `@REGISTRY.register("tên")`.
