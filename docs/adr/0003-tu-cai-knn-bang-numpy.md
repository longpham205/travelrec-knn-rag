# ADR-0003: Tự cài KNN bằng numpy thay vì dùng thư viện gợi ý

- Trạng thái: Chấp nhận
- Ngày: 01/11/2026

## Bối cảnh

Có thể dùng thư viện có sẵn (Cornac, implicit, scikit-learn `NearestNeighbors`). Nhưng KNN là trọng tâm đề tài,
nhóm cần giải thích và chỉnh được từng bước (độ đo, số láng giềng, cách loại chính mình, người dùng mới).

## Quyết định

Tự cài `UserKNN` và `ItemKNN` trong `backend/recsys/knn.py` bằng numpy, ma trận tương đồng dạng dense
(dữ liệu chỉ khoảng 800 × 535 nên vừa bộ nhớ). Hỗ trợ cosine, Jaccard, shrinkage, giữ top-k láng giềng.

## Hệ quả

- Code ngắn (khoảng 80 dòng), đọc được, trình bày được từng công thức.
- Kiểm chứng bằng cách tái hiện số liệu bài báo: UserKNN 0.130 so với 0.129, MostPop khớp tuyệt đối.
- Nếu dữ liệu lớn hơn nhiều (hàng trăm nghìn người dùng) thì phải chuyển sang ma trận thưa; hiện chưa cần.
