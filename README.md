# Ứng dụng KNN và RAG trong hệ thống gợi ý khách sạn và tư vấn du lịch thông minh

Đồ án môn Khai phá Dữ liệu. Hệ thống có hai phần nối với nhau:

- **Gợi ý khách sạn bằng KNN** (UserKNN, ItemKNN) trên dữ liệu thật [ViHoRec](https://github.com/MinhNguyenDS/ViHoRec):
  lượt đánh giá từ Booking.com, Traveloka, Ivivu cho 560 khách sạn ở 9 thành phố.
- **Tư vấn du lịch bằng RAG** trên Wikivoyage và Wikipedia của đúng 9 thành phố đó. Mặc định: tìm đoạn văn bằng
  dense e5-base (lọc theo thành phố, 10 đoạn), trả lời bằng OpenAI gpt-5.6-luna (tính phí, cần `OPENAI_API_KEY`; muốn miễn phí thì đổi lại Groq qwen). LLM (Gemini, OpenAI, Claude, Groq, Ollama…), embedding, cách tìm kiếm và
  cách chia đoạn đều chọn được trong `backend/configs/default.yaml`.
  Tìm tài liệu theo vector cũng là KNN trong không gian embedding.
- **Chatbot nối hai phần:** nhớ thành phố đang nói tới giữa các lượt, tự chọn trả lời bằng RAG hay gợi ý khách sạn
  bằng KNN; bấm tên khách sạn để xem hồ sơ (tra từ web cho 270 khách sạn) và khách sạn tương tự (ItemKNN).

## Bắt đầu nhanh (Windows)

```bat
bin\setup.bat       :: tạo .venv, cài thư viện, tạo .env (điền API key vào đây)
bin\pipeline.bat    :: tải dữ liệu, lấy wiki, chia đoạn, đánh giá
bin\run.bat         :: mở http://127.0.0.1:8000
bin\test.bat        :: ruff + pytest
```

Linux/macOS/Git Bash: dùng các file `.sh` tương ứng. Chi tiết: [docs/guides/dev-setup.md](docs/guides/dev-setup.md).

## Cấu trúc

```
bin/          lệnh chạy nhanh: setup, pipeline, run, test
backend/      logic Python
  core/         config, logging, xử lý chữ tiếng Việt, đọc/ghi JSONL
  data/         tải ViHoRec, lấy trang wiki
  recsys/       Random, MostPop, UserKNN, ItemKNN
  rag/          chia đoạn, embedding, BM25 / TF-IDF / Dense / Hybrid / Rerank, adapter LLM
  evaluation/   chỉ số gợi ý, chỉ số RAG, bootstrap, Wilcoxon
  services/     ghép thuật toán thành chức năng cho API (gợi ý, tư vấn, chatbot, hồ sơ khách sạn)
  api/          FastAPI
  configs/      default.yaml
  tests/
frontend/     giao diện MIỀN, HTML/CSS/JS thuần (khách sạn, gợi ý KNN, trợ lý RAG, lịch trình, admin)
scripts/      các bước pipeline 01–07
tools/        công cụ phụ: bộ câu hỏi độc lập, bài chấm cho giám khảo Claude, gộp hồ sơ khách sạn, vẽ sơ đồ
data/         raw/, processed/, logs/ (không commit) · eval/ (bộ câu hỏi), hotels/ (hồ sơ khách sạn) có commit
docs/         tài liệu + results/ (bảng kết quả)
notebooks/    phân tích, vẽ hình
```

## Kết quả hiện có

Gợi ý khách sạn trên tập test ViHoRec (798 người dùng; tham số chọn trên val):

| Kịch bản | Mô hình | Recall@10 | CI 95% | p so với MostPop |
|---|---|---|---|---|
| Toàn cục (535 KS) | MostPop | 0.110 | [0.089, 0.133] | |
| | UserKNN (k=50, cosine) | 0.130 | [0.108, 0.154] | 0.08 |
| | ItemKNN (k=200, cosine, shrink=20) | 0.107 | [0.086, 0.128] | 0.74 |
| Theo thành phố | MostPop | 0.378 | [0.345, 0.412] | |
| | UserKNN (k=50, cosine) | **0.520** | [0.485, 0.554] | < 0.001 |
| | ItemKNN (k=200, cosine, shrink=20) | 0.479 | [0.444, 0.513] | < 0.001 |

Số toàn cục khớp với bài báo ViHoRec (MostPop khớp tuyệt đối, kể cả từng nhóm độ dài lịch sử). Khi đã biết điểm đến,
cả hai mô hình KNN vượt MostPop rõ rệt ([ADR-0004](docs/adr/0004-hai-kich-ban-danh-gia.md)). Chia nhỏ theo độ dài
lịch sử và theo thành phố: [docs/results/](docs/results/).

Tìm đoạn văn cho phần tư vấn (Hit@5 trên 102 câu do phiên Claude độc lập viết / 84 câu do Gemini sinh):
BM25 0.38 / 0.49, dense e5-base **0.48 / 0.62**, hybrid + rerank 0.49 / 0.64 nhưng chậm ~45 lần
([ADR-0008](docs/adr/0008-retriever-mac-dinh-dense-e5-base.md), [bảng đầy đủ](docs/results/rag_retrieval.md)).

Câu trả lời (Groq qwen trả lời; 50 câu trong phạm vi + 20 câu ngoài phạm vi; giám khảo tham chiếu là một phiên Claude
độc lập, Gemini và gpt-oss-120b đồng ý với Claude 97% và 91%): đúng 54% (dense, top 5) → **62% sau khi lọc theo
thành phố và lấy top 10** ([ADR-0009](docs/adr/0009-loc-thanh-pho-va-top10.md)), **đúng khi tìm được đoạn gốc 100%**, bám
tài liệu 96%, từ chối đúng câu ngoài phạm vi 95%. Mọi câu sai đều do phần tìm kiếm bỏ lỡ đoạn gốc ([docs/results/rag_answers_summary.md](docs/results/rag_answers_summary.md)). Hình cho báo cáo:
[notebooks/02_results.ipynb](notebooks/02_results.ipynb).

## Tài liệu

Bắt đầu từ [docs/README.md](docs/README.md): tổng quan, lộ trình, kiến trúc, dữ liệu, các quyết định (ADR),
quy ước và nhật ký.

## Nguồn dữ liệu và giấy phép

- ViHoRec: CC BY-NC 4.0, Nguyen (2026), arXiv:2607.12946. Chỉ dùng cho mục đích học tập.
- Wikivoyage, Wikipedia: CC BY-SA. Mỗi đoạn văn lưu kèm URL và revision id.
