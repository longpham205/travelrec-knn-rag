# Nhật ký làm việc

Ghi mới nhất lên trên. Mỗi mục: làm gì, kết quả (kèm số nếu có), vấn đề còn lại.

## 01/11/2026 (khuya): thành phần RAG thay được bằng config

- Thêm registry và adapter: LLM (Gemini, OpenAI, Claude, Groq, OpenRouter, DeepSeek, Ollama, tương thích OpenAI),
  embedding (sentence-transformers, OpenAI, Gemini, Ollama…), retriever (BM25, TF-IDF, Dense, Hybrid RRF/weighted,
  Rerank), chunking (section, fixed, sentence, semantic). Xem [ADR-0007](../adr/0007-thanh-phan-rag-thay-duoc-bang-config.md).
- Đánh giá tìm kiếm chuyển sang so theo trang + độ trùng nội dung với đoạn gốc, để so được các cách chia đoạn.
- Chạy thật với Gemini (key của nhóm): `gemini-2.5-flash` báo không còn mở cho người dùng mới; `gemini-3.8-flash` và
  `gemini-flash-latest` lỗi 504 (máy chủ quá tải) kể cả với câu hỏi một chữ; `gemini-3.5-flash` trả lời trong ~5 s.
  Đặt mặc định `gemini-3.5-flash` và thêm giới hạn thời gian chờ 60 s cho mọi LLM (trước đó web treo nhiều phút).
- Câu hỏi "Đi Đà Lạt nên ăn món gì?" qua API: trả lời đúng, trích nguồn "Đà Lạt > Ẩm thực", gợi ý khách sạn Đà Lạt.
  BM25 vẫn xếp đoạn "Hội An > Lưu ý" (ăn mặc) lên đầu: cần so với dense/hybrid ở giai đoạn 5.
- Các adapter OpenAI, Claude, Groq… mới được test bằng client giả, **chưa chạy với dịch vụ thật**.

## 01/11/2026 (tối): EDA ViHoRec

- Viết và chạy `notebooks/01_eda_vihorec.ipynb`, 4 hình lưu ở `docs/results/figures/`.
- Phát hiện **ở lại khách sạn cũ**: 1.384/8.645 lượt train là ở lại; 9,3% khách sạn test là nơi người dùng đã ở.
  Code (và bài báo) loại khách sạn đã ở khỏi gợi ý nên 74 trường hợp này không thể đoán trúng; Recall tối đa 90,7%.
  Chưa đổi protocol để vẫn so được với bài báo; cần nhóm quyết định có thêm biến thể "cho phép gợi ý lại" không.
- Lịch sử ngắn: 24% người dùng chỉ có 1–2 khách sạn khác nhau (protocol nói "ít nhất 2" là tính theo lượt).
- Đuôi dài: Gini 0,61, 10% khách sạn chiếm 43% lượt ở, giải thích vì sao MostPop mạnh.
- Dữ liệu lệch theo thành phố: Vũng Tàu 1.628 lượt train, Hội An chỉ 231.

## 01/11/2026

- Tái cấu trúc thư mục: `bin/`, `backend/` (thêm `core/`, `services/`), `frontend/` chia ES modules, `docs/`.
  Chạy lại `05_eval_recsys`: kết quả giống hệt trước khi tái cấu trúc.
- Lấy 27/27 trang wiki, chia được 1.021 đoạn. Phan Thiết chỉ có 14 đoạn; Wikipedia Phan Thiết và Quy Nhơn
  khoảng 100 từ.
- Thử BM25 bằng mắt: câu "Ở Hội An nên ăn món gì?" khớp nhầm đoạn "ăn mặc đứng đắn". Cần thử dense/hybrid.
- Đánh giá gợi ý trên test (tham số chọn trên val: UserKNN k=50 cosine, ItemKNN k=100 jaccard):

  | Kịch bản | MostPop | UserKNN | ItemKNN |
  |---|---|---|---|
  | Toàn cục | 0.110 | 0.130 (p = 0.08) | 0.088 |
  | Theo thành phố | 0.378 | 0.520 (p < 0.001) | 0.441 (p < 0.001) |

  Số toàn cục khớp bài báo ViHoRec.

## 28/10/2026

- Đánh giá repo demo cũ của nhóm: dữ liệu `reviews.csv` sinh ngẫu nhiên; KNN theo nội dung chỉ ngang MostPop;
  Item-based CF trên cùng dữ liệu tốt hơn khoảng 20%. Quyết định làm lại với dữ liệu thật ([ADR-0001](../adr/0001-dung-du-lieu-that-vihorec.md)).
