# Các bước pipeline

Chạy tất cả (trừ bước 04 tốn quota LLM): `bin\pipeline.bat` (Windows) hoặc `bin/pipeline.sh`.
Chạy riêng vài bước: `bin\pipeline.bat 04 06`. Log mỗi bước ghi vào `data/logs/<tên bước>.log`.

```
 PHẦN A: GỢI Ý                               PHẦN B: TƯ VẤN
 01 download_vihorec                          02 fetch_wiki
        │                                            │
        │                                     03 build_chunks
        │                                            │
        │                                     04 generate_qa   (LLM, chạy riêng)
        │                                            │
 05 eval_recsys                               06 eval_rag        07 eval_answers  (LLM trả lời + LLM chấm)
        │                                            │                  │
 docs/results/recsys_*.{csv,md}               rag_retrieval.*    rag_answers.jsonl, rag_answers_summary.md
```

| Bước | Đầu vào | Đầu ra | Kiểm tra |
|---|---|---|---|
| `01_download_vihorec` | commit trong config | `data/raw/vihorec/*.csv` | in ra 798 user × 535 khách sạn, 8645/798/798 |
| `02_fetch_wiki` | danh sách trang trong config | `data/raw/wiki/*.json` | bảng số từ mỗi trang, 27/27 trang |
| `03_build_chunks` | `data/raw/wiki/` | `data/processed/chunks.jsonl` | bảng số đoạn theo thành phố × nguồn |
| `04_generate_qa` | `chunks.jsonl`, key của LLM đang chọn | `data/eval/qa_generated.jsonl` | đọc thử vài chục câu; chạy lại thì bỏ qua đoạn đã làm; hết quota thì tự chuyển model trong `rotate_models` |
| `05_eval_recsys` | `data/raw/vihorec/` | `docs/results/recsys_{results,tuning,by_history,by_city,allow_repeat}.*` | số toàn cục khớp bài báo |
| `06_eval_rag` | `chunks.jsonl`, `data/eval/qa_*.jsonl` | `docs/results/rag_retrieval.{csv,md}` | |
| `07_eval_answers` | như 06, key của LLM trả lời và giám khảo | `docs/results/rag_answers.jsonl`, `rag_answers_summary.md` | đọc vài câu trả lời và lý do giám khảo chấm |

## Chi tiết bước 05 (đánh giá gợi ý)

1. Chọn tham số trên **val** (lịch sử = train): k ∈ {10, 20, 50, 100, 200}, độ đo ∈ {cosine, jaccard},
   shrinkage ∈ {0, 5, 20}, theo Recall@10 toàn cục. Bằng điểm thì giữ cấu hình đứng trước trong lưới.
2. Chấm **test một lần** (lịch sử = train) với tham số đã chọn, ở hai kịch bản: toàn cục và theo thành phố.
3. Mỗi mô hình: Recall@5/10/20, NDCG@5/10/20, MRR; CI 95% bootstrap cho Recall@10; p-value Wilcoxon so với MostPop.
4. Chia nhỏ Recall@10 theo số lượt trong train (nhóm 2, 3–4, 5–10, 11+ như bài báo) → `recsys_by_history.*`,
   và theo thành phố của khách sạn cần đoán → `recsys_by_city.*`.
5. Bảng phụ cho phép gợi ý lại khách sạn đã ở → `recsys_allow_repeat.*` (xem ADR-0004).

Không gợi ý lại khách sạn đã có trong lịch sử. Chỉ có một khách sạn đúng mỗi người, nên IDCG = 1.

## Chi tiết bước 06 (so sánh cấu hình tìm kiếm)

Chạy mọi mục trong `rag.experiments` (hoặc chọn bằng `--exp tên1 tên2`). Mỗi mục đổi được cách chia đoạn và/hoặc
retriever:

```yaml
experiments:
  bm25: {retriever: {type: bm25}}
  hybrid_rrf: {retriever: {type: hybrid, fusion: rrf, components: [{type: bm25}, {type: dense}]}}
  bm25_sentence_chunks:
    chunking: {strategy: sentence, size: 150}
    retriever: {type: bm25}
```

Với mỗi câu hỏi có đoạn gốc, lấy 10 đoạn đầu, tính Hit@1/3/5/10 và MRR. Thí nghiệm cần thư viện chưa cài hoặc
key chưa có sẽ bị bỏ qua kèm cảnh báo trong log. Embedding được lưu cache trong `data/processed/emb_*.npy`
theo cả cấu hình model lẫn nội dung đoạn, nên chạy lại không phải tính lại.

## Chi tiết bước 07 (chấm câu trả lời)

Lấy mẫu `rag.answer_eval.per_file` câu từ mỗi bộ câu hỏi trong phạm vi, cộng mọi câu ngoài phạm vi
(`data/eval/qa_out_of_scope.jsonl`). Mỗi câu: tìm đoạn văn và trả lời đúng như web demo (`rag.retriever`, `rag.llm`),
rồi một LLM **khác hãng** làm giám khảo (`rag.answer_eval.judge`, xoay vòng model khi hết quota).

| Chỉ số | Cách tính |
|---|---|
| Tìm được đoạn gốc | Tự động: đoạn gốc có trong các đoạn đưa cho LLM không |
| Đúng / đúng + một phần | Giám khảo so câu trả lời với đáp án chuẩn |
| Đúng khi tìm được đoạn gốc | Tách lỗi do tìm kiếm và lỗi do LLM |
| Bám tài liệu | Giám khảo: mọi thông tin cụ thể đều có trong tài liệu (không bịa) |
| Có trích nguồn | Tự động: câu trả lời có `[n]` |
| Từ chối đúng / từ chối sai | Giám khảo: nói "không có thông tin" với câu ngoài phạm vi / trong phạm vi |
| F1 theo từ | Tự động, so với đáp án chuẩn (tham khảo, vì câu trả lời dài hơn đáp án nhiều) |

Chạy lại thì bỏ qua câu đã chấm với cùng LLM trả lời; đổi `rag.llm` rồi chạy lại để so sánh nhiều LLM.

So sánh nhiều LLM trả lời: liệt kê trong `rag.answer_eval.answer_llms` (mỗi LLM phải khác hãng với giám khảo).
Câu đã chấm được nhận theo cặp (LLM trả lời, giám khảo); đổi giám khảo thì dùng lại câu trả lời cũ.
`--answers-only` chỉ sinh câu trả lời (giám khảo `none`), để chấm sau. Gặp lỗi 429 theo phút thì script chờ
`rate_limit_wait` giây, thử lại tối đa `rate_limit_retries` lần.

**Giám khảo tham chiếu (phiên Claude độc lập):** `python tools/manual_judge.py export` xuất các câu trả lời chưa xuất ra
`data/processed/judge_batch.jsonl` (ẩn tên model, xáo trộn; khoá ở `judge_key.jsonl`); một phiên Claude riêng chỉ đọc
file đó và ghi `judge_claude.jsonl`; `python tools/manual_judge.py import` ghép vào `rag_answers.jsonl` với giám khảo
`claude/phien-doc-lap` và tính lại bảng độ đồng ý giữa các giám khảo.
