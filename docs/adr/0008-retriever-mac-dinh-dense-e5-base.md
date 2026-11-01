# ADR-0008: Retriever mặc định của web là dense với multilingual-e5-base

- Trạng thái: Chấp nhận
- Ngày: 02/11/2026

## Bối cảnh

Đã chạy 10 cấu hình tìm kiếm trên kho 1.267 đoạn và hai bộ câu hỏi (102 câu do phiên Claude độc lập viết, 84 câu do
Gemini sinh). Kết quả đầy đủ: [results/rag_retrieval.md](../results/rag_retrieval.md).

| Cấu hình | Hit@5 (Claude / Gemini) | MRR (Claude / Gemini) | ms/câu (CPU) |
|---|---|---|---|
| BM25 | 0.38 / 0.49 | 0.33 / 0.38 | 7 |
| TF-IDF | 0.39 / 0.48 | 0.33 / 0.35 | 1 |
| Dense MiniLM | 0.41 / 0.50 | 0.29 / 0.35 | 15 |
| Dense e5-small | 0.46 / 0.56 | 0.36 / 0.43 | 15 |
| **Dense e5-base** | **0.48 / 0.62** | **0.38 / 0.52** | **27** |
| Hybrid RRF (BM25 + e5-base) | 0.43 / 0.58 | 0.36 / 0.42 | 38 |
| Hybrid trọng số 0.3 / 0.7 | 0.47 / 0.63 | 0.38 / 0.50 | 38 |
| Hybrid RRF + rerank (mMARCO MiniLM) | 0.49 / 0.64 | 0.46 / 0.56 | 1.280 |
| Hybrid RRF, chia đoạn theo câu | 0.48 / 0.56 | 0.40 / 0.47 | 44 |
| Hybrid RRF, cửa sổ cố định | 0.42 / 0.52 | 0.36 / 0.41 | 37 |

## Quyết định

Web demo dùng `{type: dense}` với `intfloat/multilingual-e5-base`, chia đoạn theo mục (mặc định).

## Lý do

- Dense vượt hẳn tìm theo từ khoá, rõ nhất với câu hỏi diễn đạt lại (bộ Claude: 0.38 → 0.48).
- e5-base ngang các cấu hình phức tạp hơn về Hit@5 (chênh ≤ 0.02, trong khoảng dao động với ~100 câu) mà đơn giản
  và nhanh nhất trong nhóm dẫn đầu.
- Rerank cho MRR cao nhất (đẩy đoạn đúng lên đầu), nhưng chậm ~45 lần trên CPU; LLM luôn nhận cả 5 đoạn nên thứ tự
  trong top 5 ít quan trọng hơn việc có đoạn đúng trong top 5.
- Hybrid RRF kém dense đơn thuần: BM25 yếu kéo thứ hạng chung xuống. Gộp có trọng số nghiêng về dense thì bù được.

## Hệ quả

- `sentence-transformers` (kéo theo PyTorch) thành thư viện bắt buộc; server khởi động mất ~30 giây để nạp model.
- Hai bộ câu hỏi cho cùng thứ tự giữa các cấu hình, nên kết luận không phụ thuộc người ra đề. Tuy vậy chưa có tập
  câu hỏi riêng để chọn cấu hình, nên con số trên là kết quả trên chính tập dùng để chọn (lạc quan nhẹ).
- Chưa thử: embedding qua API (OpenAI, Gemini), model tiếng Việt cần tách từ (vietnamese-bi-encoder), reranker lớn
  (bge-reranker-v2-m3).
