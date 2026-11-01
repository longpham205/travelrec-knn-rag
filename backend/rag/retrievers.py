"""Ba cách tìm đoạn văn cho RAG: BM25 (từ khoá), Dense (KNN trên embedding) và Hybrid (gộp hạng RRF)."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from backend.core.text import normalize, syllables


@dataclass
class Hit:
    index: int  # vị trí đoạn trong danh sách chunks
    score: float


def passage_text(chunk: dict) -> str:
    return f"{chunk['title']} — {chunk['section']}\n{chunk['text']}"


def tokenize(text: str) -> list[str]:
    """Âm tiết + cặp âm tiết liền kề. Tiếng Việt nhiều từ ghép 2 âm tiết ("khách sạn", "bãi biển"),
    nên thêm bigram giúp BM25 bắt được từ ghép mà không cần bộ tách từ."""
    s = syllables(text)
    return s + [f"{a}_{b}" for a, b in zip(s, s[1:], strict=False)]


def _top(scores: np.ndarray, k: int) -> list[Hit]:
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    idx = idx[np.argsort(-scores[idx])]
    return [Hit(int(i), float(scores[i])) for i in idx]


class BM25Retriever:
    def __init__(self, chunks: list[dict]):
        self.bm25 = BM25Okapi([tokenize(passage_text(c)) for c in chunks])

    def search(self, query: str, k: int) -> list[Hit]:
        return _top(self.bm25.get_scores(tokenize(query)), k)


class DenseRetriever:
    """KNN trong không gian embedding: vector đã chuẩn hoá L2 nên tích vô hướng = cosine.
    Kho chỉ vài nghìn đoạn nên tìm vét cạn (brute force), không cần FAISS."""

    def __init__(
        self,
        chunks: list[dict],
        model_name: str,
        query_prefix: str = "",
        passage_prefix: str = "",
        cache: Path | None = None,
    ):
        from sentence_transformers import SentenceTransformer  # import muộn vì thư viện nặng

        self.model = SentenceTransformer(model_name)
        self.query_prefix = query_prefix
        if cache is not None and cache.exists():
            self.emb = np.load(cache)
        else:
            texts = [passage_prefix + passage_text(c) for c in chunks]
            self.emb = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=True)
            if cache is not None:
                cache.parent.mkdir(parents=True, exist_ok=True)
                np.save(cache, self.emb)
        assert len(self.emb) == len(chunks), "Cache embedding không khớp số đoạn, hãy xoá cache"

    def search(self, query: str, k: int) -> list[Hit]:
        q = self.model.encode(self.query_prefix + query, normalize_embeddings=True)
        return _top(self.emb @ q, k)


class HybridRetriever:
    """Reciprocal Rank Fusion: score(d) = Σ_r 1 / (rrf_k + hạng_r(d))."""

    def __init__(self, retrievers: list, rrf_k: int = 60, depth: int = 50):
        self.retrievers, self.rrf_k, self.depth = retrievers, rrf_k, depth

    def search(self, query: str, k: int) -> list[Hit]:
        fused: dict[int, float] = {}
        for r in self.retrievers:
            for rank, hit in enumerate(r.search(query, self.depth), start=1):
                fused[hit.index] = fused.get(hit.index, 0.0) + 1.0 / (self.rrf_k + rank)
        best = sorted(fused.items(), key=lambda x: -x[1])[:k]
        return [Hit(i, s) for i, s in best]


def build_retriever(name: str, chunks: list[dict], rag_cfg: dict, processed_dir: Path):
    def dense():
        d = rag_cfg["dense"]
        cache = processed_dir / f"emb_{d['model'].replace('/', '__')}.npy"
        return DenseRetriever(chunks, d["model"], d["query_prefix"], d["passage_prefix"], cache)

    if name == "bm25":
        return BM25Retriever(chunks)
    if name == "dense":
        return dense()
    if name == "hybrid":
        return HybridRetriever([BM25Retriever(chunks), dense()], rrf_k=rag_cfg["rrf_k"])
    raise ValueError(f"Retriever không hỗ trợ: {name}")


def detect_city(query: str, aliases: dict[str, list[str]]) -> str | None:
    """Tìm thành phố được nhắc trong câu hỏi; ưu tiên alias dài nhất để "Đà Nẵng" không khớp nhầm."""
    q = normalize(query)
    found = [(len(a), city) for city, names in aliases.items() for a in names if normalize(a) in q]
    return max(found)[1] if found else None
