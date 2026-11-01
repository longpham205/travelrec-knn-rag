# Nhật ký làm việc

Ghi mới nhất lên trên. Mỗi mục: làm gì, kết quả (kèm số nếu có), vấn đề còn lại.

## 01/11/2026 (đêm): hoàn thiện phần KNN (giai đoạn 2)

- Thêm shrinkage {0, 5, 20} vào lưới chọn tham số. UserKNN giữ nguyên (k=50, cosine, shrink=0). ItemKNN tốt lên:
  k=200, cosine, shrink=20 → R@10 toàn cục 0.088 → 0.107 (vượt ItemKNN của bài báo 0.0865), theo thành phố
  0.441 → 0.479. Web demo đổi ItemKNN theo tham số mới.
- Chia theo số lượt trong train (nhóm như bài báo): **MostPop khớp tuyệt đối với bài báo ở cả 4 nhóm**
  (0.1148 / 0.0813 / 0.0969 / 0.1476); UserKNN gần khớp (0.137 / 0.129 / 0.122 / 0.133 so với 0.131 / 0.124 /
  0.128 / 0.133).
- UserKNN hơn MostPop rõ nhất ở người dùng 3–4 lượt (0.129 so với 0.081); ở nhóm 11+ lượt MostPop lại cao hơn
  (0.148 so với 0.133) ở kịch bản toàn cục.
- Theo thành phố (toàn cục): gần như toàn bộ điểm của MostPop đến từ Vũng Tàu (0.337), các thành phố khác gần 0,
  vì khách sạn phổ biến nhất đều ở Vũng Tàu. UserKNN rải đều hơn (Phú Quốc 0.131, Nha Trang 0.097).
  Ở kịch bản theo thành phố, UserKNN vượt MostPop ở **cả 9 thành phố**. Hội An chênh nhiều nhất (0.794 so với
  0.441) nhưng chỉ có 34 người nên dao động lớn.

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
