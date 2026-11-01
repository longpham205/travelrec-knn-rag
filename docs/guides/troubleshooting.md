# Xử lý lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `UnicodeEncodeError: 'charmap' codec` khi in tiếng Việt | Terminal Windows mặc định cp1252 | Script trong dự án đã dùng `get_logger` (tự chuyển UTF-8). Code tự viết thì chạy `python -X utf8 ...` |
| `ModuleNotFoundError: No module named 'backend'` | Chưa cài package hoặc sai interpreter | Chạy `bin\setup.bat`; trong VS Code chọn `.venv` |
| `429 Too Many Requests` khi chạy bước 02 | Wikipedia giới hạn tần suất gọi | Code tự chờ và thử lại; nếu vẫn lỗi, đợi vài phút rồi chạy lại (trang đã tải sẽ bỏ qua) |
| Web báo "Chưa có kho tài liệu hoặc GEMINI_API_KEY" | Thiếu `data/processed/chunks.jsonl` hoặc key | Chạy `bin\pipeline.bat 02 03`; điền key vào `.env` rồi khởi động lại server |
| `FileNotFoundError: ... data/raw/vihorec/train.csv` | Chưa tải ViHoRec | `bin\pipeline.bat 01` |
| `AssertionError: Cache embedding không khớp số đoạn` | Đã chia đoạn lại sau khi tạo embedding | Xoá `data/processed/emb_*.npy` rồi chạy lại |
| Gemini báo model không tồn tại | Tên model trong config đã cũ | Xem tên mới trên Google AI Studio, sửa `rag.gemini.model` |
| Cổng 8000 đang bị dùng | Server cũ chưa tắt | Tắt cửa sổ cũ, hoặc chạy uvicorn với `--port 8001` |
