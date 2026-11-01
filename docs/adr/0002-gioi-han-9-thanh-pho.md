# ADR-0002: Giới hạn phạm vi ở 9 thành phố của ViHoRec

- Trạng thái: Chấp nhận
- Ngày: 01/11/2026

## Bối cảnh

ViHoRec chỉ có khách sạn ở 9 thành phố. Nếu kho tài liệu RAG phủ cả nước thì phần lớn câu hỏi về nơi khác
sẽ không gợi ý được khách sạn, hai phần của hệ thống không nối được với nhau.

## Quyết định

Kho tài liệu và bộ câu hỏi đánh giá chỉ gồm 9 thành phố: Đà Lạt, Nha Trang, Đà Nẵng, Vũng Tàu, Phan Thiết,
Phú Quốc, Hội An, Huế, Quy Nhơn. Tên thành phố trong config phải trùng cột `location` của ViHoRec.

## Hệ quả

- Mọi câu hỏi trong phạm vi đều gợi ý được khách sạn cùng thành phố.
- Câu hỏi về nơi khác (Hà Nội, Sa Pa…) nằm ngoài phạm vi; hệ thống phải biết từ chối. Dùng loại câu hỏi này
  để đo tỉ lệ từ chối đúng.
- Kho tài liệu nhỏ (khoảng 1.000 đoạn), tìm vét cạn được, không cần cơ sở dữ liệu vector.
