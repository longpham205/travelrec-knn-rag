# Tổng quan

**Đề tài:** Ứng dụng KNN và RAG trong hệ thống gợi ý khách sạn và tư vấn du lịch thông minh. Môn Khai phá Dữ liệu.

## Bài toán

| Thành phần | Bài toán | Kỹ thuật | Dữ liệu |
|---|---|---|---|
| Gợi ý | Biết các khách sạn người dùng đã ở → đoán khách sạn tiếp theo | UserKNN, ItemKNN (lọc cộng tác) | ViHoRec, dữ liệu thật |
| Tư vấn | Trả lời câu hỏi tự nhiên về điểm đến, ăn uống, đi lại, thời tiết | RAG: tìm đoạn văn liên quan + Gemini sinh câu trả lời | Wikivoyage, Wikipedia |
| Kết nối | Câu hỏi nhắc thành phố nào → gợi ý khách sạn ở thành phố đó | Nhận diện thành phố + KNN lọc theo thành phố | Cột `location` của ViHoRec |

KNN xuất hiện ở cả hai phần:
- Phần gợi ý: k người dùng (hoặc k khách sạn) gần nhất theo lịch sử lưu trú.
- Phần tư vấn: tìm theo vector là tìm k đoạn văn gần câu hỏi nhất trong không gian embedding.

## Phạm vi

9 thành phố có trong ViHoRec: Đà Lạt, Nha Trang, Đà Nẵng, Vũng Tàu, Phan Thiết, Phú Quốc, Hội An, Huế, Quy Nhơn.
Kho tài liệu RAG giới hạn đúng 9 thành phố này để hai phần khớp nhau ([ADR-0002](../adr/0002-gioi-han-9-thanh-pho.md)).

## Mục tiêu đo được

- Phần gợi ý: tái hiện số liệu của bài báo ViHoRec, rồi so KNN với MostPop ở hai kịch bản
  (toàn cục và theo thành phố), có khoảng tin cậy và kiểm định thống kê.
- Phần tư vấn: so các cách tìm kiếm (BM25, Dense, Hybrid) bằng Hit@K và MRR; đánh giá câu trả lời bằng F1,
  độ bám tài liệu và tỉ lệ từ chối đúng với câu hỏi ngoài phạm vi.
- Demo web chạy được từ đầu đến cuối.

## Ngoài phạm vi

- Giá phòng, tình trạng còn phòng, đặt phòng: dữ liệu không có.
- Gợi ý theo nội dung khách sạn (tiện ích, mô tả): ViHoRec không công bố các trường này.
- Thông tin thời sự (giá vé, giờ mở cửa hiện tại): wiki không cập nhật kịp.
