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
│                  factory.py                                   cho API dùng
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

## Luồng một câu hỏi trên web

```
frontend/js/advisor.js ──POST /api/advise──► api/app.py
   └► services/travel_advisor.py
        ├► rag/retrievers.py      tìm 10 đoạn văn gần nhất, chỉ trong thành phố được nhắc (ADR-0009)
        ├► rag/llm.py             ghép prompt, gọi LLM theo rag.llm
        └► detect_city()          nhận ra thành phố trong câu hỏi
   └► services/hotel_recommender.py   UserKNN gợi ý khách sạn ở thành phố đó
◄── {answer, sources, city, hotels}
```

## API

| Endpoint | Mô tả |
|---|---|
| `GET /api/cities` | 9 thành phố |
| `GET /api/hotels?city=` | Khách sạn (sắp theo số lượt đánh giá) |
| `POST /api/recommend` | `{liked, city, k, model}` → danh sách gợi ý; `liked` rỗng thì dùng MostPop |
| `POST /api/advise` | `{question, k, liked}` → câu trả lời, nguồn, thành phố, khách sạn gợi ý; 503 nếu chưa có kho tài liệu/key/thư viện, 502 nếu LLM lỗi |
