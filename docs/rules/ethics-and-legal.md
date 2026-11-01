# Pháp lý và đạo đức dữ liệu

| Nguồn | Giấy phép | Điều cần làm |
|---|---|---|
| ViHoRec | CC BY-NC 4.0 | Chỉ dùng học tập, không thương mại; ghi nguồn bài báo arXiv:2607.12946; không phát tán lại dữ liệu (tải bằng script) |
| Wikivoyage, Wikipedia | CC BY-SA | Ghi nguồn (giao diện hiện link tới trang gốc); nội dung trích dẫn giữ cùng giấy phép |
| Gemini | Điều khoản của Google | Không gửi dữ liệu cá nhân trong prompt; key để trong `.env` |

## Nguyên tắc

- **Không thu thập thêm dữ liệu cá nhân.** ViHoRec đã ẩn danh; không tìm cách liên kết mã người dùng với người thật.
- **Không crawl Booking, Traveloka, Google Maps…** Điều khoản của các trang này cấm thu thập tự động.
- **Gọi API wiki lịch sự:** có User-Agent, nghỉ giữa các lần gọi, tôn trọng lỗi 429.
- **Không bịa thông tin trong câu trả lời:** prompt yêu cầu nói rõ khi tài liệu không có, nhất là giá cả và giờ mở cửa.
- **Trung thực khi báo cáo:** nêu rõ giả định của kịch bản theo thành phố, tỉ lệ câu hỏi bị loại khi duyệt,
  và những kết quả không có ý nghĩa thống kê.
