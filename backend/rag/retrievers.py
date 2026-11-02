"""Tìm đoạn văn cho RAG. Mọi retriever có search(query, k) -> list[Hit].

Các loại (khai báo trong config bằng `type`, lồng nhau được):

    {type: bm25, k1: 1.5, b: 0.75}                 từ khoá, chấm điểm BM25
    {type: tfidf}                                    từ khoá, cosine trên vector TF-IDF
    {type: dense, embedding: {...}}                  KNN trên embedding (bỏ embedding: dùng rag.embedding)
    {type: hybrid, fusion: rrf | weighted, components: [...], weights: [...]}
    {type: rerank, base: {...}, reranker: {...}, depth: 20}
    {type: city_filter, base: {...}}              chỉ giữ đoạn của thành phố được nhắc trong câu hỏi

Thêm loại mới: viết hàm build(spec, chunks, ctx) và đăng ký bằng @RETRIEVERS.register("tên").
"""

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from backend.core.registry import Registry
from backend.core.text import normalize, syllables
from backend.rag.embeddings import build_embedder
from backend.rag.rerankers import build_reranker

RETRIEVERS = Registry("Retriever")


@dataclass
class Hit:
    index: int  # vị trí đoạn trong danh sách chunks
    score: float


@dataclass
class RetrieverContext:
    """Những gì retriever cần ngoài danh sách đoạn văn: cấu hình mặc định và chỗ lưu cache."""

    embedding: dict | None = None  # rag.embedding, dùng khi spec dense không tự khai báo
    llm: dict | None = None  # rag.llm, dùng cho reranker kiểu llm
    cache_dir: Path | None = None
    cities: dict[str, list[str]] | None = None  # thành phố → tên gọi khác, dùng cho city_filter
    _embedders: dict = field(default_factory=dict)

    def embedder(self, cfg: dict):
        """Mỗi cấu hình embedding chỉ nạp model một lần, dù nhiều retriever cùng dùng."""
        key = json.dumps(cfg, sort_keys=True)
        if key not in self._embedders:
            self._embedders[key] = build_embedder(cfg)
        return self._embedders[key]


def passage_text(chunk: dict) -> str:
    return f"{chunk['title']} — {chunk['section']}\n{chunk['text']}"


def tokenize(text: str) -> list[str]:
    """Âm tiết + cặp âm tiết liền kề. Tiếng Việt nhiều từ ghép 2 âm tiết ("khách sạn", "bãi biển"),
    nên thêm bigram giúp tìm theo từ khoá bắt được từ ghép mà không cần bộ tách từ."""
    s = syllables(text)
    return s + [f"{a}_{b}" for a, b in zip(s, s[1:], strict=False)]


def top_k(scores: np.ndarray, k: int) -> list[Hit]:
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    idx = idx[np.argsort(-scores[idx])]
    return [Hit(int(i), float(scores[i])) for i in idx]


class BM25Retriever:
    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        from rank_bm25 import BM25Okapi

        self.bm25 = BM25Okapi([tokenize(passage_text(c)) for c in chunks], k1=k1, b=b)

    def search(self, query: str, k: int) -> list[Hit]:
        return top_k(self.bm25.get_scores(tokenize(query)), k)


class TfidfRetriever:
    def __init__(self, chunks: list[dict], sublinear_tf: bool = True):
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vec = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None,
                                   sublinear_tf=sublinear_tf)
        self.matrix = self.vec.fit_transform([passage_text(c) for c in chunks])

    def search(self, query: str, k: int) -> list[Hit]:
        # Vector TF-IDF đã chuẩn hoá L2 nên tích vô hướng chính là cosine
        return top_k((self.matrix @ self.vec.transform([query]).T).toarray().ravel(), k)


class DenseRetriever:
    """KNN trong không gian embedding, tìm vét cạn (kho chỉ vài nghìn đoạn, không cần FAISS).

    Vector đã chuẩn hoá L2 nên cosine, tích vô hướng và khoảng cách Euclid cho cùng thứ hạng
    (‖a − b‖² = 2 − 2·cos(a, b)); vì vậy chỉ cần một độ đo.
    """

    def __init__(self, chunks: list[dict], embedder, cache_dir: Path | None = None, cache_key: str = ""):
        self.embedder = embedder
        texts = [passage_text(c) for c in chunks]
        cache = None
        if cache_dir is not None:
            # Khoá cache theo cả cấu hình embedding lẫn nội dung đoạn, nên đổi cách chia đoạn không dùng nhầm
            digest = hashlib.sha1((cache_key + "\n".join(texts)).encode("utf-8")).hexdigest()[:16]
            cache = cache_dir / f"emb_{digest}.npy"
        if cache is not None and cache.exists():
            self.emb = np.load(cache)
        else:
            self.emb = embedder.encode(texts, kind="passage")
            if cache is not None:
                cache.parent.mkdir(parents=True, exist_ok=True)
                np.save(cache, self.emb)

    def search(self, query: str, k: int) -> list[Hit]:
        return top_k(self.emb @ self.embedder.encode([query], kind="query")[0], k)


class HybridRetriever:
    """Gộp nhiều retriever.

    - rrf: score(d) = Σ_r 1 / (rrf_k + hạng_r(d)), không cần điểm cùng thang đo.
    - weighted: chuẩn hoá điểm của từng retriever về [0, 1] (min-max trên `depth` kết quả)
      rồi cộng có trọng số.
    """

    def __init__(self, retrievers: list, fusion: str = "rrf", weights: list[float] | None = None,
                 rrf_k: int = 60, depth: int = 50):
        if fusion not in ("rrf", "weighted"):
            raise ValueError(f"fusion không hỗ trợ: {fusion!r}. Có: rrf, weighted")
        self.retrievers, self.fusion, self.rrf_k, self.depth = retrievers, fusion, rrf_k, depth
        self.weights = weights or [1.0] * len(retrievers)
        if len(self.weights) != len(retrievers):
            raise ValueError("Số trọng số phải bằng số retriever thành phần")

    def search(self, query: str, k: int) -> list[Hit]:
        fused: dict[int, float] = {}
        for r, w in zip(self.retrievers, self.weights, strict=True):
            hits = r.search(query, self.depth)
            if self.fusion == "rrf":
                contrib = {h.index: w / (self.rrf_k + rank) for rank, h in enumerate(hits, start=1)}
            else:
                s = np.array([h.score for h in hits])
                span = s.max() - s.min() if len(s) else 0
                norm = (s - s.min()) / span if span > 0 else np.ones_like(s)
                contrib = {h.index: w * v for h, v in zip(hits, norm, strict=True)}
            for i, v in contrib.items():
                fused[i] = fused.get(i, 0.0) + v
        return [Hit(i, s) for i, s in sorted(fused.items(), key=lambda x: -x[1])[:k]]


class RerankRetriever:
    """Lấy `depth` đoạn từ retriever gốc, chấm lại bằng reranker (cross-encoder hoặc LLM), giữ top k."""

    def __init__(self, base, reranker, chunks: list[dict], depth: int = 20):
        self.base, self.reranker, self.chunks, self.depth = base, reranker, chunks, depth

    def search(self, query: str, k: int) -> list[Hit]:
        hits = self.base.search(query, max(k, self.depth))
        scores = self.reranker.score(query, [passage_text(self.chunks[h.index]) for h in hits])
        ranked = sorted(zip(hits, scores, strict=True), key=lambda x: -x[1])[:k]
        return [Hit(h.index, float(s)) for h, s in ranked]


class CityFilterRetriever:
    """Nhận ra thành phố trong câu hỏi rồi chỉ giữ các đoạn của thành phố đó trong kết quả của retriever gốc.

    Cùng ý tưởng với kịch bản "theo thành phố" của phần gợi ý khách sạn: biết điểm đến thì loại hẳn tài liệu
    của nơi khác. Câu hỏi không nhắc thành phố nào thì giữ nguyên kết quả của retriever gốc.
    """

    def __init__(self, base, chunks: list[dict], aliases: dict[str, list[str]], depth: int | None = None):
        self.base, self.chunks, self.aliases = base, chunks, aliases
        self.depth = depth or len(chunks)  # mặc định lấy cả kho rồi lọc, để luôn đủ k đoạn của thành phố

    def search(self, query: str, k: int) -> list[Hit]:
        city = detect_city(query, self.aliases)
        if city is None:
            return self.base.search(query, k)
        hits = self.base.search(query, max(k, self.depth))
        return [h for h in hits if self.chunks[h.index]["city"] == city][:k]


# ---- Dựng retriever từ config -------------------------------------------------------------------

def _params(spec: dict) -> dict:
    return {k: v for k, v in spec.items() if k != "type"}


@RETRIEVERS.register("bm25")
def _bm25(spec, chunks, ctx):
    return BM25Retriever(chunks, **_params(spec))


@RETRIEVERS.register("tfidf")
def _tfidf(spec, chunks, ctx):
    return TfidfRetriever(chunks, **_params(spec))


@RETRIEVERS.register("dense")
def _dense(spec, chunks, ctx):
    emb_cfg = spec.get("embedding") or ctx.embedding
    if not emb_cfg:
        raise ValueError("Retriever dense cần cấu hình embedding (trong spec hoặc rag.embedding)")
    return DenseRetriever(chunks, ctx.embedder(emb_cfg), ctx.cache_dir, json.dumps(emb_cfg, sort_keys=True))


@RETRIEVERS.register("hybrid")
def _hybrid(spec, chunks, ctx):
    params = _params(spec)
    parts = [build_retriever(s, chunks, ctx) for s in params.pop("components")]
    return HybridRetriever(parts, **params)


@RETRIEVERS.register("rerank")
def _rerank(spec, chunks, ctx):
    base = build_retriever(spec["base"], chunks, ctx)
    return RerankRetriever(base, build_reranker(spec["reranker"], ctx.llm), chunks, spec.get("depth", 20))


@RETRIEVERS.register("city_filter")
def _city_filter(spec, chunks, ctx):
    if not ctx.cities:
        raise ValueError("Retriever city_filter cần danh sách thành phố (RetrieverContext.cities)")
    base = build_retriever(spec["base"], chunks, ctx)
    return CityFilterRetriever(base, chunks, ctx.cities, spec.get("depth"))


def build_retriever(spec: dict | str, chunks: list[dict], ctx: RetrieverContext | None = None):
    """spec là dict có `type`, hoặc chỉ tên loại (ví dụ "bm25")."""
    if isinstance(spec, str):
        spec = {"type": spec}
    return RETRIEVERS.get(spec["type"])(spec, chunks, ctx or RetrieverContext())


def detect_city(query: str, aliases: dict[str, list[str]]) -> str | None:
    """Tìm thành phố được nhắc trong câu hỏi; ưu tiên alias dài nhất để "Đà Nẵng" không khớp nhầm."""
    q = normalize(query)
    found = [(len(a), city) for city, names in aliases.items() for a in names if normalize(a) in q]
    return max(found)[1] if found else None
