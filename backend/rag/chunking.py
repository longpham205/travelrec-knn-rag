"""Chia trang wiki thành đoạn theo mục (== Tiêu đề ==), mục dài thì cắt cửa sổ trượt theo số từ."""

import re

HEADING = re.compile(r"^(={2,})\s*(.+?)\s*\1\s*$", re.MULTILINE)


def split_sections(text: str) -> list[tuple[str, str]]:
    """[(đường dẫn mục, nội dung)], ví dụ ("Ăn > Bình dân", "...")."""
    sections, path = [], []
    pos, current = 0, ""
    for m in HEADING.finditer(text):
        sections.append((current, text[pos : m.start()]))
        level = len(m.group(1)) - 2  # "==" là cấp 0
        path = path[:level] + [m.group(2)]
        current, pos = " > ".join(path), m.end()
    sections.append((current, text[pos:]))
    return [(name, body.strip()) for name, body in sections if body.strip()]


def window(words: list[str], size: int, overlap: int) -> list[list[str]]:
    if len(words) <= size:
        return [words]
    step = size - overlap
    return [words[i : i + size] for i in range(0, len(words) - overlap, step)]


def chunk_page(page: dict, size: int, overlap: int, min_words: int, skip_sections: list[str]) -> list[dict]:
    skip = {s.lower() for s in skip_sections}
    chunks = []
    for section, body in split_sections(page["text"]):
        if section.split(" > ")[0].lower() in skip:
            continue
        for part in window(body.split(), size, overlap):
            if len(part) < min_words:
                continue
            chunks.append({
                "id": f"{page['site']}:{page['lang']}:{page['title']}#{len(chunks)}",
                "city": page["city"],
                "site": page["site"],
                "lang": page["lang"],
                "title": page["title"],
                "section": section,
                "url": page["url"],
                "revid": page["revid"],
                "text": " ".join(part),
            })
    return chunks
