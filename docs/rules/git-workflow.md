# Quy trình git

## Nhánh

- `main`: luôn chạy được, test pass.
- Mỗi việc một nhánh: `feat/<việc>`, `fix/<lỗi>`, `docs/<chủ đề>`, `exp/<thí nghiệm>`.
  Ví dụ `feat/dense-retriever`, `exp/itemknn-shrinkage`.
- Xong việc thì mở Pull Request vào `main`, ít nhất một bạn khác trong nhóm xem rồi mới merge.

## Commit

- Mỗi commit một thay đổi có nghĩa; message dạng `<loại>: <mô tả ngắn>`, tiếng Việt được.
  Loại: `feat`, `fix`, `docs`, `refactor`, `test`, `exp`, `chore`.
  Ví dụ: `feat: thêm retriever dense dùng multilingual-e5`.
- Chạy `bin\test.bat` trước khi commit.
- Kết quả thí nghiệm (`docs/results/`) commit cùng code sinh ra nó.

## Không bao giờ commit

- `.env` (chứa API key). Lỡ commit thì phải tạo key mới, xoá khỏi git chưa đủ.
- `data/raw/`, `data/processed/`, `data/logs/` (đã có trong `.gitignore`).
- File lớn hơn vài MB.
