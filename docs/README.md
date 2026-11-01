# Tài liệu dự án

Đọc theo thứ tự nếu mới vào dự án:

1. [project/overview.md](project/overview.md): đề tài, mục tiêu, phạm vi
2. [guides/dev-setup.md](guides/dev-setup.md): cài đặt và chạy thử
3. [architecture/architecture.md](architecture/architecture.md): code tổ chức thế nào
4. [project/roadmap.md](project/roadmap.md): đang ở giai đoạn nào, làm gì tiếp

| Thư mục | Nội dung |
|---|---|
| [project/](project/) | Tổng quan, lộ trình, thuật ngữ |
| [architecture/](architecture/) | Kiến trúc, dữ liệu, các bước pipeline |
| [adr/](adr/) | Các quyết định quan trọng và lý do (Architecture Decision Records) |
| [rules/](rules/) | Quy ước code, test, git, pháp lý dữ liệu |
| [guides/](guides/) | Hướng dẫn cài đặt, xử lý lỗi thường gặp |
| [tracking/](tracking/) | Nhật ký làm việc, danh sách việc |
| [results/](results/) | Bảng kết quả do `scripts/` sinh ra (không sửa tay) |

## Quy ước viết tài liệu

- Viết tiếng Việt, ngắn, đi thẳng vào nội dung.
- Khi code thay đổi làm tài liệu sai, sửa tài liệu trong cùng commit.
- Quyết định mới có ảnh hưởng lâu dài (đổi dữ liệu, đổi mô hình, đổi cách đánh giá) thì viết thêm một ADR,
  không sửa ADR cũ; nếu thay thế thì ghi "Thay thế bởi ADR-xxxx" ở ADR cũ.
