# Quy ước viết code

## Chung

- Python ≥ 3.11, style kiểm bằng `ruff` (cấu hình trong `pyproject.toml`, dòng tối đa 110 ký tự).
  Chạy `bin\test.bat` trước khi commit.
- Tên biến, hàm, class bằng tiếng Anh; docstring và comment bằng tiếng Việt.
- Comment giải thích **vì sao**, không lặp lại code làm gì.
  Ví dụ tốt: `# "đ" không tách dấu được bằng NFKD nên phải thay tay`.
- Tham số thí nghiệm (k, độ đo, kích thước đoạn, tên model…) đặt trong `backend/configs/default.yaml`,
  không viết cứng trong code.
- Đường dẫn lấy từ `cfg["paths"]`, không tự ghép chuỗi đường dẫn.

## Đơn giản trước

- Không thêm tính năng, tham số hay lớp trừu tượng khi chưa có ai cần.
- Hàm chỉ dùng một chỗ thì để tại chỗ đó; dùng từ hai module trở lên mới chuyển vào `backend/core/`.
- Chỉ bắt lỗi ở nơi xử lý được (ví dụ lỗi mạng khi gọi Gemini thì bỏ qua đoạn đó và chạy lại sau).

## Theo từng thư mục

| Thư mục | Quy ước |
|---|---|
| `backend/core/` | Không import module nào khác của `backend/` |
| `backend/recsys/`, `backend/rag/` | Thuật toán thuần: không đọc file, không biết về web |
| `backend/services/` | Ghép thuật toán; chỉ `factory.py` được đọc config và dữ liệu |
| `scripts/` | Mỗi file một bước, đánh số theo thứ tự; dùng `get_logger(tên, cfg["paths"]["logs"] / ...)` thay `print` |
| `frontend/js/` | Mọi `fetch` nằm trong `api.js`; luôn `escapeHtml` trước khi chèn dữ liệu vào HTML |

## Kết quả thí nghiệm

- Bảng kết quả do script ghi vào `docs/results/`, không sửa tay.
- Có ngẫu nhiên thì cố định seed trong config.
- Tập test chỉ chấm một lần, sau khi đã chọn tham số trên val.
