# Kiến trúc

## Thư mục gốc

| Thư mục | Vai trò |
|---|---|
| `bin/` | Lệnh chạy nhanh: `setup`, `pipeline`, `run`, `test` (bản `.bat` và `.sh`) |
| `backend/` | Toàn bộ logic Python, là một package (`from backend.recsys.knn import UserKNN`) |
| `frontend/` | Giao diện HTML/CSS/JS thuần, FastAPI phục vụ trực tiếp, không có bước build |
| `scripts/` | Các bước pipeline 01–06, mỗi file một bước, gọi vào `backend/` |
| `data/` | Dữ liệu; chỉ `data/eval/` được commit |
| `docs/` | Tài liệu và bảng kết quả (`docs/results/`) |
| `notebooks/` | Phân tích, vẽ hình cho báo cáo |

## Các module trong `backend/`

```
backend/
├── core/          config.py, logging.py, text.py, io.py      dùng chung, không phụ thuộc module nào
├── data/          vihorec.py, wiki.py                         lấy và đọc dữ liệu thô
├── recsys/        baselines.py, knn.py                        thuật toán gợi ý
├── rag/           chunking.py, retrievers.py, generator.py    thuật toán RAG
├── evaluation/    recsys_metrics.py, rag_metrics.py, stats.py chỉ số và thống kê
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

## Giao diện chung của retriever

`BM25Retriever`, `DenseRetriever`, `HybridRetriever` cùng có `search(query, k) -> list[Hit]`, với `Hit.index`
là vị trí đoạn văn trong danh sách chunks. Đổi retriever bằng một dòng trong `configs/default.yaml`.

## Luồng một câu hỏi trên web

```
frontend/js/advisor.js ──POST /api/advise──► api/app.py
   └► services/travel_advisor.py
        ├► rag/retrievers.py      tìm 5 đoạn văn gần nhất
        ├► rag/generator.py       ghép prompt, gọi Gemini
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
| `POST /api/advise` | `{question, k, liked}` → câu trả lời, nguồn, thành phố, khách sạn gợi ý; trả 503 nếu chưa có Gemini key |
