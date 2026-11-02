# Nhật ký làm việc

Ghi mới nhất lên trên. Mỗi mục: làm gì, kết quả (kèm số nếu có), vấn đề còn lại.

## 02/11/2026 (đêm): cải thiện bước tìm kiếm của RAG

- Thêm retriever `city_filter` (nhận ra thành phố trong câu hỏi, chỉ giữ đoạn của thành phố đó); nhận đúng 183/186 câu.
- 5 thí nghiệm mới: lọc thành phố, đoạn ngắn (theo câu / theo mục 150 từ), kết hợp. Cải thiện Hit@5 nhỏ (+0.02–0.05):
  dense vốn đã đúng thành phố, lỗi chủ yếu là nhầm giữa đoạn trong cùng thành phố. Hit@10 hơn Hit@5 ~0.10.
- Web đổi sang lọc thành phố + top 10 ([ADR-0009](../adr/0009-loc-thanh-pho-va-top10.md)). Qwen trả lời lại 50 câu
  trong phạm vi (Groq hết quota token/ngày ở câu 51 nên 20 câu ngoài phạm vi chưa chạy), giám khảo Claude chấm:
  **trả lời đúng 54% → 62%**, vẫn 100% khi tìm được đoạn gốc.
- `07_eval_answers.py` có nhãn `variant` để không dùng lại câu trả lời của cấu hình tìm kiếm cũ; mỗi dòng ghi retriever
  và top_k.

## 02/11/2026 (khuya): ba giám khảo cho câu trả lời của qwen

- Yêu cầu đổi giám khảo sang Llama trên Groq: tài khoản Groq không có Llama chat (chỉ có llama-prompt-guard, là bộ lọc).
  Nhóm chọn `openai/gpt-oss-120b` (Groq) làm giám khảo, và thêm **một phiên Claude riêng chấm độc lập** làm giám khảo
  tham chiếu (`tools/manual_judge.py`: xuất bài chấm ẩn tên model, xáo trộn; nhập kết quả).
- 70 câu trả lời của qwen được cả ba giám khảo chấm trên cùng câu trả lời. Độ đồng ý về "đúng":
  **Claude–Gemini 97%**, Claude–gpt-oss 91%, Gemini–gpt-oss 94%; về "từ chối" 100% ở mọi cặp. gpt-oss khắt khe hơn
  (đúng khi tìm được đoạn gốc 85% so với 100% của Claude). Kết luận: Gemini (kể cả bản lite) là giám khảo miễn phí
  đáng tin; kết quả giai đoạn 6 không phụ thuộc nhiều vào giám khảo.
- Theo Claude: đúng 54%, **đúng khi tìm được đoạn gốc 100%**, bám tài liệu 96%, từ chối đúng câu ngoài phạm vi 95%.
- Groq miễn phí giới hạn 200.000 token/ngày cho gpt-oss-120b (~65 bài chấm). Script giờ chờ và thử lại khi gặp
  429 theo phút, và có `--answers-only` để sinh câu trả lời trước, chấm sau.
- So sánh thêm Gemini làm LLM trả lời: bỏ (nhóm quyết định), vì quota miễn phí không đủ trong ngày.
  64 dòng làm dở chuyển sang `data/processed/rag_answers_gemini_dangdo.jsonl`.

## 02/11/2026 (tối): chấm câu trả lời (giai đoạn 6), notebook kết quả

- Script `07_eval_answers.py`: Groq qwen trả lời đúng như web, Gemini chấm (xoay vòng model; 62/70 câu do
  gemini-3.5-flash-lite chấm vì các model mạnh hơn hết quota). 25 câu mỗi bộ + 20 câu ngoài phạm vi (bản khởi đầu do
  Claude viết). Cơ chế xoay vòng tách thành `RotatingLLM` dùng chung với bước 04.
- Kết quả (Claude độc lập / Gemini): tìm được đoạn gốc 36% / 72%, trả lời đúng 32% / 72%, **đúng khi tìm được đoạn
  gốc 89% / 100%**. Cả 21 câu sai đều là câu mà phần tìm kiếm bỏ lỡ đoạn gốc → **nút thắt là tìm kiếm, không phải LLM**.
- Bám tài liệu 97%, có trích nguồn 93%. Từ chối đúng câu ngoài phạm vi 19/20; câu sai là "TP.HCM ra Côn Đảo bằng
  cách nào?": LLM suy diễn từ đoạn Vũng Tàu nói về tàu cao tốc.
- "Từ chối" với câu trong phạm vi (56% bộ Claude) gần như đều là khi không tìm được đoạn gốc: LLM nói không có thông
  tin thay vì bịa, đúng hành vi mong muốn.
- Lượt chạy đầu dừng ở câu 9 vì giám khảo trả về JSON dạng danh sách; đã sửa để chấp nhận cả `[{...}]`.
- Notebook `02_results.ipynb` với 5 hình cho báo cáo trong `docs/results/figures/`.

## 02/11/2026 (chiều): thêm Groq, đổi LLM mặc định

- Nhóm thêm `GROQ_API_KEY`. Groq có 11 model, trong đó 3 model chat: `openai/gpt-oss-120b`, `openai/gpt-oss-20b`,
  `qwen/qwen3.8-27b`. Thử cả 3 qua RAG (dense e5-base) với 3 câu: đều ~1 giây/câu, bám tài liệu, từ chối đúng câu
  ngoài phạm vi (Sa Pa). qwen viết tiếng Việt trôi chảy và trích nguồn rõ nhất → LLM mặc định của web đổi sang
  `groq / qwen/qwen3.8-27b`. Sinh câu hỏi (bước 04) vẫn giữ Gemini như cũ.
- Thử qua API: "Ở Hội An nên ăn món gì?" trả lời đúng trong 1,5 s kèm khách sạn Hội An; "Đi Hà Nội nên ăn gì?" từ chối,
  không gợi ý khách sạn. Đây là lần đầu adapter tương thích OpenAI (Groq) chạy với dịch vụ thật.

## 02/11/2026: kho tài liệu đầy đủ hơn, so sánh cách tìm kiếm (giai đoạn 3, 5)

- Trang Wikipedia "Nha Trang", "Vũng Tàu", "Phan Thiết", "Quy Nhơn" chỉ còn mô tả phường sau sắp xếp hành chính;
  thêm bài "<tên> (thành phố)" và trang Mũi Né. Kho: 27 → 34 trang, 1.021 → 1.267 đoạn; Phan Thiết 14 → 91 đoạn.
  Giữ trang phường vì 5 câu hỏi đánh giá sinh từ đó. Script chỉ chia đoạn các trang có trong config.
- Cài sentence-transformers (PyTorch CPU). Chạy 10 cấu hình trên 186 câu: dense e5-base tốt nhất trong nhóm nhanh
  (Hit@5 0.48 / 0.62), rerank MRR cao nhất nhưng 1,3 s/câu, hybrid RRF kém dense. Chọn dense e5-base cho web
  (ADR-0008). Câu "Đi Đà Lạt nên ăn món gì?": BM25 xếp "Hội An > Lưu ý" đầu, dense trả "Đà Lạt > Ẩm thực".

## 01/11/2026 (khuya): biến thể cho phép gợi ý lại, sinh bộ câu hỏi

- Nhóm chọn: giữ protocol loại khách sạn đã ở cho bảng chính, thêm bảng phụ cho phép gợi ý lại
  (`docs/results/recsys_allow_repeat.md`). R@10 toàn cục: MostPop 0.110 → 0.124, UserKNN 0.130 → 0.155,
  ItemKNN 0.107 → 0.128; thứ tự không đổi. Bảng chính chạy lại giữ nguyên số.
- Sinh câu hỏi bằng Gemini (`gemini-3.5-flash`, 108 đoạn): chỉ được **21 câu** (24 dòng, 3 đoạn bị LLM bỏ qua).
  Gói miễn phí giới hạn **20 lượt gọi/ngày cho mỗi model**; các lượt sau lỗi 429, vài lượt lỗi 503 (quá tải).
  Câu đã sinh dồn vào Đà Lạt (11), Nha Trang (7): đã sửa script để xen kẽ các thành phố.
  Đọc mẫu 12 câu: tự nhiên, đúng ý đoạn văn, nhiều câu hỏi về giá vé/chi phí.
- Đánh giá tìm kiếm trên 21 câu (n nhỏ, chỉ để tham khảo): BM25 Hit@5 = 0.52, MRR = 0.45; TF-IDF Hit@5 = 0.52,
  MRR = 0.43; BM25 với chia đoạn theo câu Hit@5 = 0.52, MRR = 0.48. Dense/hybrid chưa chạy (chưa cài
  sentence-transformers).
- Lưu ý: web demo dùng chung quota 20 lượt/ngày với script sinh câu hỏi.
- Thêm xoay vòng model khi hết quota (`rotate_models`) và trường `generator`. Chạy lại: đủ 108 đoạn, **84 câu hỏi**
  (24 đoạn bị LLM bỏ qua vì không hữu ích cho khách du lịch). Đều hơn giữa các thành phố: 7–12 câu mỗi nơi.
  Theo model: gemini-3.5-flash 21 câu (bỏ 3/24), gemini-3-flash-preview 21 (bỏ 0/21), gemini-3.5-flash-lite 42
  (bỏ 21/63, bản lite bỏ qua nhiều hơn hẳn).
- Đánh giá tìm kiếm trên 84 câu: BM25 Hit@5 = 0.48, MRR = 0.42; TF-IDF Hit@5 = 0.49, MRR = 0.38; BM25 + chia
  đoạn theo câu Hit@5 = 0.48, MRR = 0.43. Chưa ai duyệt bộ câu hỏi; dense/hybrid chưa chạy.
- Thêm bộ câu hỏi thứ hai do **một phiên Claude riêng** viết (không được đọc code/tài liệu dự án, tránh thiên vị):
  102 câu từ 114 đoạn mới (`tools/make_independent_qa_source.py`, seed 2026). Yêu cầu giao cho phiên lưu nguyên văn
  ở `data/eval/README.md`. Câu diễn đạt lại nhiều hơn nên **khó hơn với tìm theo từ khoá**: BM25 Hit@5 = 0.39,
  MRR = 0.34 (so với 0.48 / 0.42 trên bộ Gemini); TF-IDF 0.39 / 0.34; BM25 + chia theo câu 0.42 / 0.35.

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
