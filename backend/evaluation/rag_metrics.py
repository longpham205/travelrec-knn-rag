"""Chỉ số cho RAG: phần tìm kiếm (Hit@K, MRR) và phần trả lời (F1 theo từ).

Một đoạn tìm được tính là đúng nếu **cùng trang** với đoạn gốc của câu hỏi và **trùng phần lớn nội dung**
(tỉ lệ âm tiết chung so với đoạn ngắn hơn ≥ `min_overlap`). Nhờ vậy so được các cách chia đoạn khác nhau,
vì mã đoạn (id) thay đổi mỗi khi chia lại.
"""

from collections import Counter

from backend.core.text import syllables


def page_id(chunk: dict) -> str:
    return f"{chunk['site']}:{chunk['lang']}:{chunk['title']}"


def overlap(a: str, b: str) -> float:
    sa, sb = set(syllables(a)), set(syllables(b))
    return len(sa & sb) / min(len(sa), len(sb)) if sa and sb else 0.0


def is_relevant(chunk: dict, gold_page: str, gold_text: str, min_overlap: float = 0.5) -> bool:
    return page_id(chunk) == gold_page and overlap(chunk["text"], gold_text) >= min_overlap


def hit_at_k(relevant: list[bool], k: int) -> float:
    return float(any(relevant[:k]))


def reciprocal_rank(relevant: list[bool]) -> float:
    return next((1.0 / r for r, ok in enumerate(relevant, start=1) if ok), 0.0)


def token_f1(pred: str, gold: str) -> float:
    p, g = syllables(pred), syllables(gold)
    common = sum((Counter(p) & Counter(g)).values())
    if not p or not g or common == 0:
        return 0.0
    precision, recall = common / len(p), common / len(g)
    return 2 * precision * recall / (precision + recall)
