"""Xử lý chuỗi tiếng Việt dùng chung cho thu thập dữ liệu, tìm kiếm và đánh giá."""

import re
import unicodedata


def normalize(text: str) -> str:
    """Chuẩn NFC + chữ thường, để "Huế" gõ kiểu tổ hợp và dựng sẵn so khớp được với nhau."""
    return unicodedata.normalize("NFC", text).lower()


def syllables(text: str) -> list[str]:
    return re.findall(r"\w+", normalize(text))


def slugify(text: str) -> str:
    # "đ" không tách dấu được bằng NFKD nên phải thay tay, nếu không sẽ bị xoá mất
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
