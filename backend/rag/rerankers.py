"""Chấm lại mức liên quan của các đoạn văn đã tìm được. Mọi reranker có score(query, passages) -> list[float].

Cấu hình (trong spec của retriever kiểu rerank):
    {provider: cross_encoder, model: BAAI/bge-reranker-v2-m3}
    {provider: llm}                       dùng rag.llm; hoặc {provider: llm, llm: {...}} để chỉ định riêng
"""

import json

from backend.core.registry import Registry
from backend.rag.llm import build_llm

RERANKERS = Registry("Reranker")


@RERANKERS.register("cross_encoder")
class CrossEncoderReranker:
    """Cross-encoder chạy tại máy: đọc câu hỏi và đoạn văn cùng lúc nên chính xác hơn so sánh embedding."""

    def __init__(self, model: str, batch_size: int = 16):
        from sentence_transformers import CrossEncoder

        self.model, self.batch_size = CrossEncoder(model), batch_size

    def score(self, query: str, passages: list[str]) -> list[float]:
        scores = self.model.predict([(query, p) for p in passages], batch_size=self.batch_size)
        return [float(s) for s in scores]


RERANK_PROMPT = """Chấm mức độ mỗi đoạn văn giúp trả lời câu hỏi, thang 0 (không liên quan) đến 10
(trả lời trực tiếp).
Trả về JSON dạng {{"scores": [điểm đoạn 1, điểm đoạn 2, ...]}}, đủ {n} số theo đúng thứ tự.

CÂU HỎI: {query}

{passages}"""


@RERANKERS.register("llm")
class LLMReranker:
    """Nhờ LLM chấm điểm cả danh sách trong một lần gọi."""

    def __init__(self, llm):
        self.llm = llm

    def score(self, query: str, passages: list[str]) -> list[float]:
        listing = "\n\n".join(f"[ĐOẠN {i}]\n{p}" for i, p in enumerate(passages, start=1))
        prompt = RERANK_PROMPT.format(n=len(passages), query=query, passages=listing)
        scores = json.loads(self.llm.generate(prompt, json_mode=True))["scores"]
        if len(scores) != len(passages):
            raise ValueError(f"LLM trả về {len(scores)} điểm cho {len(passages)} đoạn")
        return [float(s) for s in scores]


def build_reranker(cfg: dict, default_llm: dict | None = None):
    params = {k: v for k, v in cfg.items() if k != "provider"}
    if cfg["provider"] == "llm":
        llm_cfg = params.pop("llm", None) or default_llm
        if not llm_cfg:
            raise ValueError("Reranker llm cần cấu hình LLM (rag.llm hoặc reranker.llm)")
        params["llm"] = build_llm(llm_cfg)
    return RERANKERS.build(cfg["provider"], **params)
