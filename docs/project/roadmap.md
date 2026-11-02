# Lộ trình

Làm từng giai đoạn; xong một giai đoạn thì nhóm xem kết quả rồi mới sang giai đoạn sau.
Phần A (giai đoạn 1–2) và phần B (giai đoạn 3–6) độc lập, có thể chia hai nhóm nhỏ làm song song.

Trạng thái: ✅ xong · 🟡 đang làm / còn thiếu · ⬜ chưa bắt đầu

| # | Giai đoạn | Việc | Xong khi | Trạng thái |
|---|---|---|---|---|
| 0 | Khung dự án | cấu trúc thư mục, config, logger, bin/, test, docs | test pass, ruff sạch | ✅ |
| 1 | ViHoRec + baseline | tải dữ liệu, EDA, Random/MostPop, chỉ số | MostPop R@10 ≈ 0.110 như bài báo | ✅ |
| 2 | KNN | UserKNN/ItemKNN, chọn tham số (k, độ đo, shrinkage) trên val, CI, Wilcoxon, chia theo độ dài lịch sử và thành phố | UserKNN ≈ 0.129 toàn cục; bảng hai kịch bản | ✅ |
| 3 | Kho tài liệu | lấy wiki 9 thành phố, chia đoạn | đủ tài liệu cho cả 9 thành phố | ✅ 34 trang, 1.267 đoạn |
| 4 | Bộ câu hỏi | LLM sinh, nhóm duyệt, tự viết, câu ngoài phạm vi | ≥150 câu đã duyệt, có tỉ lệ loại | 🟡 186 câu do LLM sinh (Gemini 84, Claude độc lập 102), chưa duyệt |
| 5 | Tìm kiếm | BM25, TF-IDF, Dense, Hybrid, rerank, cách chia đoạn | bảng Hit@K/MRR so sánh | ✅ chọn dense e5-base (ADR-0008) |
| 6 | Sinh câu trả lời | prompt, chấm câu trả lời bằng LLM khác hãng | bảng đúng, bám tài liệu, tỉ lệ từ chối | ✅ 70 câu qwen, 3 giám khảo (Claude, Gemini, gpt-oss-120b) |
| 7 | API + web | endpoint, giao diện, nối hai phần | integration test pass, demo end-to-end | ✅ chạy thật với Gemini |
| 8 | Báo cáo | notebook kết quả, README, slide | chạy lại từ đầu ra đúng số | 🟡 có notebook kết quả + 5 hình |

## Kết quả đã có

Xem [results/recsys_results.md](../results/recsys_results.md). Tóm tắt Recall@10 trên test:

| Kịch bản | MostPop | UserKNN | ItemKNN |
|---|---|---|---|
| Toàn cục (535 khách sạn) | 0.110 | 0.130 (p = 0.08) | 0.107 (p = 0.74) |
| Theo thành phố | 0.378 | 0.520 (p < 0.001) | 0.479 (p < 0.001) |

## Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| Wikivoyage tiếng Việt mỏng ở vài thành phố | Thêm Wikivoyage tiếng Anh, trang điểm tham quan (Mũi Né…), model embedding đa ngôn ngữ |
| Gemini bản miễn phí giới hạn số lần gọi | Sinh câu hỏi theo lô, lưu kết quả từng câu, chạy lại được |
| Câu hỏi sinh tự động giống nguyên văn tài liệu → BM25 điểm ảo | Yêu cầu diễn đạt lại; báo cáo riêng điểm trên câu hỏi tự viết |
| KNN không hơn MostPop ở kịch bản toàn cục | Kết quả hợp lệ (bài báo cũng vậy); phân tích theo độ dài lịch sử |
