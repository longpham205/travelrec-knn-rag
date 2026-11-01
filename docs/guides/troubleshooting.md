# Xử lý lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `UnicodeEncodeError: 'charmap' codec` khi in tiếng Việt | Terminal Windows mặc định cp1252 | Script trong dự án đã dùng `get_logger` (tự chuyển UTF-8). Code tự viết thì chạy `python -X utf8 ...` |
| `ModuleNotFoundError: No module named 'backend'` | Chưa cài package hoặc sai interpreter | Chạy `bin\setup.bat`; trong VS Code chọn `.venv` |
| `429 Too Many Requests` khi chạy bước 02 | Wikipedia giới hạn tần suất gọi | Code tự chờ và thử lại; nếu vẫn lỗi, đợi vài phút rồi chạy lại (trang đã tải sẽ bỏ qua) |
| Web báo "Chưa có kho tài liệu…" (503) | Thiếu `chunks.jsonl`, thiếu key của LLM đang chọn, hoặc thiếu thư viện | Xem dòng "Tắt phần tư vấn: …" trong log server; chạy `bin\pipeline.bat 02 03` hoặc điền key vào `.env` |
| Web báo "LLM lỗi…" (502) | Sai tên model, hết quota, mất mạng | Đọc chi tiết trong thông báo; sửa `rag.llm.model` |
| `TypeError: ... unexpected keyword argument` khi khởi động | Gõ sai tên tham số trong config, hoặc tham số không áp dụng cho provider đó | Xem docstring của class tương ứng trong `backend/rag/` |
| `FileNotFoundError: ... data/raw/vihorec/train.csv` | Chưa tải ViHoRec | `bin\pipeline.bat 01` |
| Nhà cung cấp báo model không tồn tại | Tên model trong config đã cũ (ví dụ `gemini-2.5-flash` không còn mở cho người dùng mới từ 11/2026) | Xem danh sách model của nhà cung cấp, sửa `rag.llm.model` |
| `429 RESOURCE_EXHAUSTED` từ Gemini | Gói miễn phí: 20 lượt gọi/ngày cho mỗi model (11/2026) | Đợi sang ngày, đổi sang model Gemini khác (quota tính riêng từng model), dùng nhà cung cấp khác, hoặc bật tính phí |
| `503 UNAVAILABLE` từ Gemini | Model đang quá tải | Chạy lại sau; script 04 tự bỏ qua đoạn đã làm |
| Server khởi động mất ~30 giây | Nạp model embedding e5-base (embedding của kho đã lưu cache trong `data/processed/emb_*.npy`) | Bình thường; lần đầu lâu hơn vì phải tải model và tính embedding |
| Cảnh báo `symlinks on Windows` khi tải model | Hugging Face không tạo được liên kết tắt trên Windows | Bỏ qua được; chỉ tốn thêm dung lượng bộ nhớ đệm |
| Cổng 8000 đang bị dùng | Server cũ chưa tắt | Tắt cửa sổ cũ, hoặc chạy uvicorn với `--port 8001` |
