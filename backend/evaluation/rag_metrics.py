"""Chỉ số cho RAG: phần tìm kiếm (Hit@K, MRR theo đoạn văn gốc) và phần trả lời (F1 theo từ)."""

from collections import Counter

from backend.core.text import syllables


def hit_at_k(retrieved: list[str], gold: str, k: int) -> float:
    return float(gold in retrieved[:k])


def reciprocal_rank(retrieved: list[str], gold: str) -> float:
    return 1.0 / (retrieved.index(gold) + 1) if gold in retrieved else 0.0


def token_f1(pred: str, gold: str) -> float:
    p, g = syllables(pred), syllables(gold)
    common = sum((Counter(p) & Counter(g)).values())
    if not p or not g or common == 0:
        return 0.0
    precision, recall = common / len(p), common / len(g)
    return 2 * precision * recall / (precision + recall)
