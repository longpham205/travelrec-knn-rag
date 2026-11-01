# Thuật ngữ

| Thuật ngữ | Nghĩa trong dự án |
|---|---|
| **KNN** (k-nearest neighbors) | Tìm k phần tử gần nhất theo một độ đo tương đồng |
| **Lọc cộng tác** (collaborative filtering, CF) | Gợi ý dựa trên hành vi của nhiều người dùng, không cần mô tả nội dung khách sạn |
| **UserKNN** | Tìm k người dùng có lịch sử giống mình nhất, gợi ý những nơi họ đã ở |
| **ItemKNN** | Với mỗi khách sạn mình đã ở, lấy k khách sạn hay được ở cùng nhất |
| **MostPop** | Mô hình mốc: gợi ý khách sạn nhiều người ở nhất |
| **Phản hồi ngầm** (implicit feedback) | Chỉ biết "đã ở", không dùng điểm số; ViHoRec coi mọi lượt đánh giá là tín hiệu dương |
| **Cold-start** | Người dùng mới, chưa có (hoặc rất ít) lịch sử |
| **Leave-one-out theo thời gian** | Mỗi người dùng: khách sạn cuối cùng là test, áp chót là val, còn lại là train |
| **Kịch bản toàn cục** | Xếp hạng trên cả 535 khách sạn |
| **Kịch bản theo thành phố** | Chỉ xếp hạng khách sạn cùng thành phố với khách sạn cần đoán (giả định đã biết điểm đến) |
| **Recall@K** | Tỉ lệ người dùng có khách sạn đúng nằm trong top K |
| **NDCG@K** | Như Recall@K nhưng thưởng nhiều hơn khi khách sạn đúng ở thứ hạng cao |
| **MRR** | Trung bình của 1/hạng của khách sạn (hoặc đoạn văn) đúng |
| **Bootstrap CI** | Khoảng tin cậy 95% tính bằng lấy mẫu lại người dùng 10.000 lần |
| **Wilcoxon** | Kiểm định cặp theo từng người dùng, xem chênh lệch giữa hai mô hình có ý nghĩa không |
| **RAG** (Retrieval-Augmented Generation) | Tìm tài liệu liên quan rồi đưa cho mô hình ngôn ngữ trả lời dựa trên đó |
| **Chunk** (đoạn) | Một mẩu tài liệu khoảng 250 từ, đơn vị để tìm kiếm |
| **BM25** | Tìm kiếm theo từ khoá, chấm điểm theo tần suất từ |
| **Dense retrieval** | Biến câu hỏi và đoạn văn thành vector, tìm k đoạn gần nhất (chính là KNN) |
| **Hybrid / RRF** | Gộp thứ hạng của nhiều cách tìm: điểm = Σ 1/(60 + hạng) |
| **Hit@K** | Tỉ lệ câu hỏi có đoạn văn gốc nằm trong top K kết quả tìm kiếm |
| **Gold chunk** | Đoạn văn mà câu hỏi đánh giá được sinh ra từ đó (đáp án của phần tìm kiếm) |
| **Faithfulness** (độ bám tài liệu) | Câu trả lời có đúng với tài liệu đã tìm, không bịa thêm |
