# Cài đặt môi trường

## Cần có

- Python 3.11 trở lên (dự án đang dùng 3.12). Kiểm tra: `python --version`.
- Git.
- API key cho phần tư vấn. Cấu hình mặc định dùng **Groq** (miễn phí: <https://console.groq.com>, mục API Keys).
  Bước sinh câu hỏi dùng Gemini (miễn phí: <https://aistudio.google.com/apikey>). Hoặc dùng Ollama tại máy (không cần key).

## Các bước (Windows)

```bat
git clone <địa chỉ repo>
cd <thư mục repo>
bin\setup.bat
```

`setup.bat` tạo `.venv`, cài thư viện (lần đầu khá lâu vì có PyTorch), cài `backend` ở chế độ editable, và tạo `.env` từ `.env.example`.
Mở `.env`, điền key của nhà cung cấp bạn dùng (không cần điền hết).

```bat
bin\pipeline.bat      :: tải dữ liệu, lấy wiki, chia đoạn, đánh giá (vài phút)
bin\test.bat          :: ruff + pytest
bin\run.bat           :: bật server, mở http://127.0.0.1:8000
```

Linux/macOS hoặc Git Bash: dùng các file `.sh` tương ứng (`bash bin/setup.sh`…).

## Đổi LLM, embedding, retriever, chunking

Tất cả nằm trong `backend/configs/default.yaml`, mục `rag` (có sẵn ví dụ trong comment). Ví dụ dùng Claude:

```yaml
llm: {provider: anthropic, model: claude-opus-5-5, max_tokens: 16000, effort: low}
```

rồi điền `ANTHROPIC_API_KEY` vào `.env` và khởi động lại server.

| Muốn dùng | Cần cài thêm | Key trong `.env` |
|---|---|---|
| Gemini (LLM hoặc embedding) | có sẵn | `GEMINI_API_KEY` |
| OpenAI, Groq, OpenRouter, DeepSeek | có sẵn (`openai`) | `OPENAI_API_KEY`, `GROQ_API_KEY`, … |
| Claude | có sẵn (`anthropic`) | `ANTHROPIC_API_KEY` |
| Ollama tại máy | cài Ollama, `ollama pull <model>` | không cần (đặt `OLLAMA_BASE_URL` nếu khác mặc định) |
| Embedding / reranker chạy tại máy (retriever mặc định cần) | có sẵn trong `requirements.txt` (kéo theo PyTorch, khoảng 1–2 GB); model tải về bộ nhớ đệm Hugging Face lần đầu | không cần |

Sinh bộ câu hỏi đánh giá (tốn quota LLM): `bin\pipeline.bat 04`.

## Dùng trong VS Code

Chọn interpreter `.venv\Scripts\python.exe` (Ctrl+Shift+P → Python: Select Interpreter).
Notebook trong `notebooks/` import được `backend` vì package đã được cài editable.
