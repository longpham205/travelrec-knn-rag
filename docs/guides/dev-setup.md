# Cài đặt môi trường

## Cần có

- Python 3.11 trở lên (dự án đang dùng 3.12). Kiểm tra: `python --version`.
- Git.
- Gemini API key (miễn phí) tại <https://aistudio.google.com/apikey>, cho phần tư vấn.

## Các bước (Windows)

```bat
git clone <địa chỉ repo>
cd <thư mục repo>
bin\setup.bat
```

`setup.bat` tạo `.venv`, cài thư viện, cài `backend` ở chế độ editable, và tạo `.env` từ `.env.example`.
Mở `.env`, điền `GEMINI_API_KEY=...`.

```bat
bin\pipeline.bat      :: tải dữ liệu, lấy wiki, chia đoạn, đánh giá (vài phút)
bin\test.bat          :: ruff + pytest
bin\run.bat           :: bật server, mở http://127.0.0.1:8000
```

Linux/macOS hoặc Git Bash: dùng các file `.sh` tương ứng (`bash bin/setup.sh`…).

## Tuỳ chọn

- Retriever dense/hybrid: `.venv\Scripts\pip install sentence-transformers` (kéo theo PyTorch, khoảng 1–2 GB),
  rồi đổi `rag.retriever` trong `backend/configs/default.yaml`.
- Sinh bộ câu hỏi đánh giá (tốn quota Gemini): `bin\pipeline.bat 04`.

## Dùng trong VS Code

Chọn interpreter `.venv\Scripts\python.exe` (Ctrl+Shift+P → Python: Select Interpreter).
Notebook trong `notebooks/` import được `backend` vì package đã được cài editable.
