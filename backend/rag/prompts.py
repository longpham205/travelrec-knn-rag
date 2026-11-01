"""Prompt dùng chung cho mọi LLM."""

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
