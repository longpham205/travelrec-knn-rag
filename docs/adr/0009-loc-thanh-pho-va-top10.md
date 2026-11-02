# ADR-0009: Lọc đoạn văn theo thành phố và đưa 10 đoạn cho LLM

- Trạng thái: Chấp nhận (bổ sung [ADR-0008](0008-retriever-mac-dinh-dense-e5-base.md))
- Ngày: 02/11/2026

## Bối cảnh

Chấm câu trả lời (giai đoạn 6) cho thấy mọi câu sai đều do bước tìm kiếm bỏ lỡ đoạn gốc; khi tìm được, LLM đúng 100%
(giám khảo Claude). Vì vậy cải thiện bước tìm kiếm là cách duy nhất để câu trả lời tốt hơn.

## Thí nghiệm (Hit@5 / Hit@10 trên bộ câu Claude độc lập và bộ Gemini)

| Cấu hình | Hit@5 | Hit@10 |
|---|---|---|
| Dense e5-base (cũ) | 0.48 / 0.62 | 0.57 / 0.73 |
| + lọc theo thành phố | 0.51 / 0.62 | 0.61 / 0.73 |
| + đoạn ngắn (theo câu, 150 từ) | 0.50 / 0.67 | 0.59 / 0.74 |
| + đoạn ngắn + lọc thành phố | 0.51 / 0.67 | 0.60 / 0.75 |
| Hybrid trọng số + lọc thành phố | 0.46 / 0.61 | 0.56 / 0.70 |

Nhận ra thành phố trong câu hỏi đúng 183/186 câu, nhưng lọc theo thành phố chỉ thêm ~0.03: dense vốn đã tìm đúng
thành phố; đoạn bị bỏ lỡ chủ yếu là nhầm giữa các đoạn **trong cùng một thành phố**. Tăng số đoạn từ 5 lên 10 thêm ~0.10.

## Quyết định

Web dùng `{type: city_filter, base: {type: dense}}` với `top_k: 10`, giữ chia đoạn theo mục (ở top 10, chia theo câu
không hơn rõ rệt, và giữ nguyên thì không phải tính lại embedding cả kho).

## Hệ quả

- Chấm lại 50 câu trong phạm vi bằng giám khảo Claude (qwen trả lời): tìm được đoạn gốc 54% → 62%, **trả lời đúng
  54% → 62%**, đúng hoặc một phần 60% → 70%, nói "không có thông tin" 38% → 28%; vẫn đúng 100% khi tìm được đoạn gốc.
- Prompt dài gấp đôi (10 đoạn): tốn quota token của Groq nhanh hơn (gói miễn phí hết sau ~50 câu trả lời liên tiếp).
- Câu hỏi không nhắc thành phố thì không lọc, giữ kết quả dense như cũ.
- Hướng cải thiện tiếp: phân biệt các đoạn trong cùng thành phố (reranker mạnh hơn, model embedding tốt hơn).
