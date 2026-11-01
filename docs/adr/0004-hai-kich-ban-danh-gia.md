# ADR-0004: Đánh giá gợi ý ở hai kịch bản: toàn cục và theo thành phố

- Trạng thái: Chấp nhận
- Ngày: 01/11/2026

## Bối cảnh

Theo protocol của bài báo (xếp hạng trên cả 535 khách sạn), UserKNN chỉ hơn MostPop khoảng 20% và chưa có ý nghĩa
thống kê (p = 0.08). Nhưng hệ thống thật luôn biết điểm đến trước: người dùng hỏi về Đà Lạt hoặc chọn bộ lọc
thành phố, rồi mới cần gợi ý khách sạn.

## Quyết định

Báo cáo song song hai kịch bản trên cùng tham số (chọn trên val ở kịch bản toàn cục):

1. **Toàn cục**: đúng protocol bài báo, để so sánh trực tiếp.
2. **Theo thành phố**: chỉ xếp hạng khách sạn cùng thành phố với khách sạn cần đoán.

## Hệ quả

- Ở kịch bản theo thành phố, UserKNN 0.520 so với MostPop 0.378 (p < 0.001), ItemKNN cũng vượt MostPop.
- Kịch bản 2 dùng thành phố của khách sạn đúng, tức giả định đã biết điểm đến. Báo cáo phải nói rõ giả định này,
  và không được so số của kịch bản 2 với số trong bài báo.
