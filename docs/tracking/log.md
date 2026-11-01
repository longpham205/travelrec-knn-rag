# Nhật ký làm việc

Ghi mới nhất lên trên. Mỗi mục: làm gì, kết quả (kèm số nếu có), vấn đề còn lại.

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
