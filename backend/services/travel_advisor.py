"""Chức năng tư vấn: tìm đoạn văn → ghép prompt → LLM trả lời kèm nguồn."""

from backend.rag.prompts import SYSTEM_PROMPT, build_prompt
from backend.rag.retrievers import detect_city


class TravelAdvisor:
    def __init__(self, chunks: list[dict], retriever, llm, city_aliases: dict[str, list[str]],
                 top_k: int = 5):
        self.chunks, self.retriever, self.llm = chunks, retriever, llm
        self.city_aliases, self.top_k = city_aliases, top_k

    def answer(self, question: str, k: int | None = None) -> dict:
        hits = self.retriever.search(question, k or self.top_k)
        docs = [self.chunks[h.index] for h in hits]
        return {
            "answer": self.llm.generate(build_prompt(question, docs), system=SYSTEM_PROMPT),
            "city": detect_city(question, self.city_aliases),
            "sources": [
                {"n": n, "title": d["title"], "section": d["section"], "url": d["url"], "score": h.score}
                for n, (d, h) in enumerate(zip(docs, hits, strict=True), start=1)
            ],
        }
