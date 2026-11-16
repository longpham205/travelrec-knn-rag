# Kiến trúc

## Thư mục gốc

| Thư mục | Vai trò |
|---|---|
| `bin/` | Lệnh chạy nhanh: `setup`, `pipeline`, `run`, `test` (bản `.bat` và `.sh`) |
| `backend/` | Toàn bộ logic Python, là một package (`from backend.recsys.knn import UserKNN`) |
| `frontend/` | Giao diện HTML/CSS/JS thuần, FastAPI phục vụ trực tiếp, không có bước build |
| `scripts/` | Các bước pipeline 01–07, mỗi file một bước, gọi vào `backend/` |
| `tools/` | Công cụ phụ chạy tay: chọn đoạn nguồn cho bộ câu hỏi độc lập, xuất/nhập bài chấm cho giám khảo Claude |
| `data/` | Dữ liệu; chỉ `data/eval/` được commit |
| `docs/` | Tài liệu và bảng kết quả (`docs/results/`) |
| `notebooks/` | Phân tích, vẽ hình cho báo cáo |

## Các module trong `backend/`

```
backend/
├── core/          config.py, logging.py, text.py, io.py,     dùng chung, không phụ thuộc module nào
│                  registry.py
├── data/          vihorec.py, wiki.py                         lấy và đọc dữ liệu thô
├── recsys/        baselines.py, knn.py                        thuật toán gợi ý
├── rag/           chunking.py, embeddings.py, retrievers.py,  thuật toán RAG, mỗi loại thành phần
│                  rerankers.py, llm.py, providers.py,          có registry (xem dưới)
│                  prompts.py
├── evaluation/    recsys_metrics.py, rag_metrics.py, stats.py, chỉ số, thống kê, tiêu chí chấm
│                  answer_judging.py                           câu trả lời dùng chung cho mọi giám khảo
├── services/      hotel_recommender.py, travel_advisor.py,    ghép thuật toán thành chức năng
│                  chat_assistant.py, hotel_info.py,           cho API dùng (chatbot, hồ sơ
│                  factory.py                                   khách sạn)
├── api/           app.py (endpoint), main.py (điểm vào)
├── configs/       default.yaml
└── tests/
```

## Quy tắc phụ thuộc

```
core  ←  data  ←  recsys / rag / evaluation  ←  services  ←  api
```

- Mũi tên đọc là "được dùng bởi". Module chỉ import từ module bên trái nó.
- `recsys/` và `rag/` không import lẫn nhau, không biết gì về web. Nhờ vậy test được thuật toán độc lập
  và trình bày riêng từng phần.
- `scripts/` và `notebooks/` được dùng mọi module của `backend/`.
- `api/app.py` nhận các service đã dựng sẵn qua tham số (không tự đọc dữ liệu), nên test API được bằng
  dữ liệu giả; `api/main.py` mới gọi `services/factory.py` để dựng từ dữ liệu thật.

## Giao diện chung của mô hình gợi ý

Mọi mô hình (`Random`, `MostPop`, `UserKNN`, `ItemKNN`) có cùng hai hàm:

- `fit(X)`: X là ma trận nhị phân người dùng × khách sạn.
- `score(V, exclude_users=None)`: V là các vector lịch sử (mỗi hàng một người), trả về điểm cho mọi khách sạn.

Vì đầu vào là vector lịch sử, cùng một code phục vụ cả đánh giá (người dùng trong tập train) lẫn người dùng
mới trên web (chọn vài khách sạn đã ở).

## Thành phần RAG thay được bằng config

Mỗi loại thành phần có một giao diện chung và một registry ánh xạ tên trong config sang class
([ADR-0007](../adr/0007-thanh-phan-rag-thay-duoc-bang-config.md)):

| Thành phần | Giao diện | Lựa chọn (`backend/configs/default.yaml`) |
|---|---|---|
| LLM | `generate(prompt, system, json_mode) -> str` | `rag.llm.provider`: gemini, openai, anthropic, groq, openrouter, deepseek, ollama, openai_compatible |
| Embedding | `encode(texts, kind) -> ndarray` | `rag.embedding.provider`: sentence_transformers, openai, gemini, ollama, … |
| Retriever | `search(query, k) -> list[Hit]` | `rag.retriever.type`: bm25, tfidf, dense, hybrid, rerank, city_filter (lồng nhau được) |
| Reranker | `score(query, passages) -> list[float]` | trong retriever `rerank`: cross_encoder, llm |
| Chunker | `split(page) -> list[dict]` | `rag.chunking.strategy`: section, fixed, sentence, semantic |

Thêm lựa chọn mới: viết class có đúng giao diện rồi đăng ký, ví dụ

```python
@LLMS.register("ten-moi")
class MyLLM:
    def __init__(self, model: str): ...
    def generate(self, prompt, system="", json_mode=False) -> str: ...
```

`providers.py` giữ địa chỉ và tên biến key của các dịch vụ tương thích API OpenAI, dùng chung cho LLM và embedding.

## Luồng một tin nhắn trên web (chatbot)

Trang Trợ lý của giao diện MIỀN (`sendChat` trong `frontend/js/app.js`, lời gọi nằm ở `frontend/js/api.js`).
Mỗi tin nhắn gửi kèm ngữ cảnh: thành phố đang nói tới (nhớ giữa các lượt, lưu theo từng cuộc trò chuyện) và
các khách sạn người dùng đã lưu yêu thích (♥), dùng làm "đã ở" cho KNN.

```
frontend/js/app.js ──POST /api/chat {message, city, liked, model}──► api/app.py
   └► services/chat_assistant.py   phân loại bằng từ khoá, không gọi thêm LLM:
        1. nhắc tên một khách sạn  → services/hotel_info.py: trả lời từ hồ sơ khách sạn (LLM chỉ dựa vào hồ sơ)
                                     + khách sạn tương tự theo ItemKNN
        2. hỏi về khách sạn/chỗ ở  → services/hotel_recommender.py: KNN gợi ý ở thành phố đang nói tới
        3. còn lại                 → services/travel_advisor.py (RAG): tìm 10 đoạn văn trong thành phố
                                     được nhắc (ADR-0009), LLM trả lời có trích nguồn; kèm 3 khách sạn gợi ý
        Câu tiếp nối không nhắc thành phố ("còn ăn gì?") được thêm thành phố của lượt trước.
◄── {intent, answer, sources, city, hotels, hotel?}
```

Bấm tên khách sạn trên thẻ gọi `GET /api/hotels/{id}/card` để hiện hồ sơ mà không cần LLM.

## API

| Endpoint | Mô tả |
|---|---|
| `POST /api/chat` | `{message, city, liked, model}` → `intent` (travel / hotels / hotel_info), câu trả lời, nguồn, thành phố, khách sạn; 503 nếu phần tư vấn tắt, 502 nếu LLM lỗi |
| `GET /api/hotels/{id}/card` | Hồ sơ khách sạn, liên kết Google Maps, 4 khách sạn tương tự (ItemKNN) |
| `GET /api/cities` | 9 thành phố |
| `GET /api/hotels?city=` | Khách sạn (sắp theo số lượt đánh giá) |
| `POST /api/recommend` | `{liked, city, k, model}` → danh sách gợi ý; `liked` rỗng thì dùng MostPop |
| `POST /api/advise` | `{question, k, liked}` → câu trả lời, nguồn, thành phố, khách sạn gợi ý (một lượt, không nhớ ngữ cảnh) |

Các file giao diện được gửi kèm `Cache-Control: no-cache` để trình duyệt luôn lấy bản mới sau khi sửa code.
