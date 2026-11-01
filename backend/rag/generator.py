"""Sinh câu trả lời bằng Gemini từ các đoạn văn đã tìm được."""

import os

SYSTEM_PROMPT = """Bạn là trợ lý tư vấn du lịch Việt Nam.
Chỉ trả lời dựa trên các TÀI LIỆU được cung cấp, bằng tiếng Việt, ngắn gọn (tối đa khoảng 200 từ).
- Sau mỗi ý, ghi nguồn dạng [1], [2] theo số thứ tự tài liệu.
- Tài liệu có thể bằng tiếng Anh; hãy dịch ý sang tiếng Việt.
- Nếu tài liệu không có thông tin để trả lời, nói rõ là không có thông tin, không tự bịa.
- Không đưa ra giá cả hay giờ mở cửa nếu tài liệu không ghi."""


def build_prompt(question: str, chunks: list[dict]) -> str:
    docs = "\n\n".join(
        f"[{i}] {c['title']} — {c['section']}\n{c['text']}" for i, c in enumerate(chunks, start=1)
    )
    return f"TÀI LIỆU:\n{docs}\n\nCÂU HỎI: {question}"


class GeminiGenerator:
    def __init__(self, model: str, temperature: float = 0.3, api_key: str | None = None):
        from google import genai

        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("Thiếu GEMINI_API_KEY (đặt trong file .env)")
        self.client = genai.Client(api_key=key)
        self.model, self.temperature = model, temperature

    def generate(self, prompt: str, system: str = SYSTEM_PROMPT, json_mode: bool = False) -> str:
        from google.genai import types

        resp = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=self.temperature,
                response_mime_type="application/json" if json_mode else None,
            ),
        )
        return resp.text
