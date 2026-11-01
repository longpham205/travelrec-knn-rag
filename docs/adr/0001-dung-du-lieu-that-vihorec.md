# ADR-0001: Dùng dữ liệu thật ViHoRec cho phần gợi ý

- Trạng thái: Chấp nhận
- Ngày: 01/11/2026

## Bối cảnh

Bản demo trước của nhóm dùng `reviews.csv` sinh ngẫu nhiên (200 người dùng giả) từ chính các đặc trưng mà KNN
dùng để gợi ý. Kết quả đánh giá vì thế khó diễn giải, và khi so với các mốc thì KNN theo nội dung chỉ ngang MostPop.
Không tìm được bộ dữ liệu công khai nào về đánh giá **điểm tham quan** ở Việt Nam có mã người dùng.

## Quyết định

Dùng ViHoRec: 18 nghìn lượt đánh giá thật từ Booking.com, Traveloka, Ivivu cho 560 khách sạn, đã ẩn danh,
có sẵn split train/val/test và kết quả baseline trong bài báo (arXiv:2607.12946).
Đối tượng gợi ý chuyển từ điểm tham quan sang **khách sạn**.

## Hệ quả

- Có số liệu của bài báo để kiểm chứng code (MostPop R@10 = 0.1103, UserKNN = 0.1291).
- Khách sạn chỉ có tên và thành phố, nên phần gợi ý là lọc cộng tác; không làm được gợi ý theo nội dung.
- Giấy phép CC BY-NC 4.0: chỉ dùng cho học tập, không thương mại, phải ghi nguồn.
- Điểm tham quan vẫn có mặt trong hệ thống qua phần tư vấn (RAG).
