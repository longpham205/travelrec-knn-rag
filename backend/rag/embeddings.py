"""Biến văn bản thành vector. Mọi embedder có encode(texts, kind) -> mảng (n, d) đã chuẩn hoá L2.

kind = "query" hoặc "passage": một số model (họ e5) cần tiền tố khác nhau cho câu hỏi và đoạn văn.
Chọn trong config (rag.embedding.provider).
"""

import numpy as np

from backend.core.registry import Registry
from backend.rag.providers import OPENAI_COMPATIBLE, openai_client, require_key

EMBEDDERS = Registry("Embedding")


def _normalize(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32)
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-12)


def _batches(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


@EMBEDDERS.register("sentence_transformers")
class SentenceTransformerEmbedder:
    """Model trên Hugging Face, chạy tại máy (cần cài sentence-transformers)."""

    def __init__(self, model: str, query_prefix: str = "", passage_prefix: str = "", batch_size: int = 32,
                 device: str | None = None):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model, device=device)
        self.prefix = {"query": query_prefix, "passage": passage_prefix}
        self.batch_size = batch_size

    def encode(self, texts: list[str], kind: str = "passage") -> np.ndarray:
        texts = [self.prefix[kind] + t for t in texts]
        vectors = self.model.encode(texts, batch_size=self.batch_size, show_progress_bar=len(texts) > 64)
        return _normalize(vectors)


@EMBEDDERS.register(*OPENAI_COMPATIBLE)
class OpenAIEmbedder:
    """OpenAI và các dịch vụ cùng định dạng (Ollama: ví dụ model nomic-embed-text, bge-m3…)."""

    def __init__(self, model: str, provider: str = "openai", base_url: str | None = None,
                 api_key_env: str | None = None, batch_size: int = 64, dimensions: int | None = None,
                 client=None):
        self.client = client or openai_client(provider, base_url, api_key_env)
        self.model, self.batch_size, self.dimensions = model, batch_size, dimensions

    def encode(self, texts: list[str], kind: str = "passage") -> np.ndarray:
        out = []
        for batch in _batches(texts, self.batch_size):
            kwargs = {"model": self.model, "input": batch}
            if self.dimensions:
                kwargs["dimensions"] = self.dimensions
            out += [d.embedding for d in self.client.embeddings.create(**kwargs).data]
        return _normalize(out)


@EMBEDDERS.register("gemini")
class GeminiEmbedder:
    def __init__(self, model: str = "gemini-embedding-001", api_key_env: str = "GEMINI_API_KEY",
                 batch_size: int = 100, dimensions: int | None = None, client=None):
        if client is None:
            from google import genai

            client = genai.Client(api_key=require_key(api_key_env))
        self.client, self.model, self.batch_size, self.dimensions = client, model, batch_size, dimensions

    def encode(self, texts: list[str], kind: str = "passage") -> np.ndarray:
        from google.genai import types

        config = types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY" if kind == "query" else "RETRIEVAL_DOCUMENT",
            output_dimensionality=self.dimensions,
        )
        out = []
        for batch in _batches(texts, self.batch_size):
            resp = self.client.models.embed_content(model=self.model, contents=batch, config=config)
            out += [e.values for e in resp.embeddings]
        return _normalize(out)


def build_embedder(cfg: dict):
    params = dict(cfg)
    provider = params.pop("provider")
    if EMBEDDERS.get(provider) is OpenAIEmbedder:
        params["provider"] = provider
    return EMBEDDERS.build(provider, **params)
