"""Chia trang wiki thành đoạn. Mọi chunker có split(page) -> list[dict].

Chọn trong config (rag.chunking.strategy):
    section   theo mục wiki (== Tiêu đề ==), mục dài thì cắt cửa sổ trượt theo số từ
    fixed     bỏ qua ranh giới mục, cắt cả trang thành cửa sổ cố định theo số từ
    sentence  gom câu liên tiếp trong một mục cho đến khi đủ `size` từ
    semantic  gom câu, cắt ở chỗ hai câu liền nhau khác nghĩa nhiều (embedding cách xa)
"""

import re

import numpy as np

from backend.core.registry import Registry
from backend.rag.embeddings import build_embedder

CHUNKERS = Registry("Chunker")

HEADING = re.compile(r"^(={2,})\s*(.+?)\s*\1\s*$", re.MULTILINE)
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+|\n+")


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


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_END.split(text) if s.strip()]


def window(words: list, size: int, overlap: int) -> list[list]:
    if len(words) <= size:
        return [words]
    step = size - overlap
    return [words[i : i + size] for i in range(0, len(words) - overlap, step)]


class _Base:
    def __init__(self, min_words: int = 30, skip_sections: list[str] = ()):
        self.min_words = min_words
        self.skip = {s.lower() for s in skip_sections}

    def sections(self, page: dict) -> list[tuple[str, str]]:
        return [(n, b) for n, b in split_sections(page["text"]) if n.split(" > ")[0].lower() not in self.skip]

    def pieces(self, page: dict) -> list[tuple[str, str]]:
        """[(mục, văn bản của đoạn)]; lớp con cài đặt."""
        raise NotImplementedError

    def split(self, page: dict) -> list[dict]:
        chunks = []
        for section, text in self.pieces(page):
            if len(text.split()) < self.min_words:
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
                "text": text,
            })
        return chunks


@CHUNKERS.register("section")
class SectionChunker(_Base):
    def __init__(self, size: int = 250, overlap: int = 50, **kw):
        super().__init__(**kw)
        self.size, self.overlap = size, overlap

    def pieces(self, page):
        return [(name, " ".join(w)) for name, body in self.sections(page)
                for w in window(body.split(), self.size, self.overlap)]


@CHUNKERS.register("fixed")
class FixedChunker(_Base):
    def __init__(self, size: int = 250, overlap: int = 50, **kw):
        super().__init__(**kw)
        self.size, self.overlap = size, overlap

    def pieces(self, page):
        # Mỗi từ mang theo tên mục của nó; đoạn lấy tên mục của từ đầu tiên
        words = [(w, name) for name, body in self.sections(page) for w in body.split()]
        return [(w[0][1], " ".join(x for x, _ in w)) for w in window(words, self.size, self.overlap) if w]


@CHUNKERS.register("sentence")
class SentenceChunker(_Base):
    def __init__(self, size: int = 250, overlap_sentences: int = 1, **kw):
        super().__init__(**kw)
        self.size, self.overlap = size, overlap_sentences

    def pieces(self, page):
        out = []
        for name, body in self.sections(page):
            sents, start = split_sentences(body), 0
            while start < len(sents):
                end, n = start, 0
                while end < len(sents) and (n == 0 or n + len(sents[end].split()) <= self.size):
                    n += len(sents[end].split())
                    end += 1
                out.append((name, " ".join(sents[start:end])))
                if end >= len(sents):
                    break
                start = max(end - self.overlap, start + 1)
        return out


@CHUNKERS.register("semantic")
class SemanticChunker(_Base):
    """Cắt ở chỗ khoảng cách embedding giữa hai câu liền nhau vượt bách phân vị `breakpoint_percentile`
    (tính trong từng trang), hoặc khi đoạn đã đủ `max_size` từ."""

    def __init__(self, embedder, breakpoint_percentile: float = 90, max_size: int = 300, **kw):
        super().__init__(**kw)
        self.embedder, self.percentile, self.max_size = embedder, breakpoint_percentile, max_size

    def pieces(self, page):
        sections = [(name, split_sentences(body)) for name, body in self.sections(page)]
        flat = [s for _, sents in sections for s in sents]
        if not flat:
            return []
        emb = self.embedder.encode(flat, kind="passage")
        dist = 1 - np.sum(emb[:-1] * emb[1:], axis=1)  # khoảng cách cosine giữa câu i và i+1
        threshold = np.percentile(dist, self.percentile) if len(dist) else 0
        out, pos = [], 0
        for name, sents in sections:
            current, n = [], 0
            for j, s in enumerate(sents):
                current.append(s)
                n += len(s.split())
                is_last = j == len(sents) - 1
                if is_last or n >= self.max_size or dist[pos + j] > threshold:
                    out.append((name, " ".join(current)))
                    current, n = [], 0
            pos += len(sents)
        return out


def resolve_chunking(default: dict, override: dict | None) -> dict:
    """Cấu hình chia đoạn của một thí nghiệm: lấy override, chỉ kế thừa các khoá chung (min_words,
    skip_sections) từ mặc định, vì tham số riêng của từng strategy (overlap, overlap_sentences…) khác nhau."""
    if not override:
        return default
    shared = {k: default[k] for k in ("min_words", "skip_sections") if k in default}
    return {**shared, **override}


def chunk_pages(pages: list[dict], chunker) -> list[dict]:
    return [c for page in pages for c in chunker.split(page)]


def build_chunker(cfg: dict, default_embedding: dict | None = None):
    params = {k: v for k, v in cfg.items() if k != "strategy"}
    if cfg["strategy"] == "semantic":
        emb_cfg = params.pop("embedding", None) or default_embedding
        if not emb_cfg:
            raise ValueError("Chunking semantic cần cấu hình embedding")
        params["embedder"] = build_embedder(emb_cfg)
    return CHUNKERS.build(cfg["strategy"], **params)
