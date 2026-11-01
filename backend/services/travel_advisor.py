"""Chức năng tư vấn: tìm đoạn văn → ghép prompt → Gemini trả lời kèm nguồn."""

from backend.rag.generator import build_prompt
from backend.rag.retrievers import detect_city


class TravelAdvisor:
    def __init__(self, chunks: list[dict], retriever, generator, city_aliases: dict[str, list[str]]):
        self.chunks, self.retriever, self.generator = chunks, retriever, generator
        self.city_aliases = city_aliases

    def answer(self, question: str, k: int = 5) -> dict:
        hits = self.retriever.search(question, k)
        docs = [self.chunks[h.index] for h in hits]
        return {
            "answer": self.generator.generate(build_prompt(question, docs)),
            "city": detect_city(question, self.city_aliases),
            "sources": [
                {"n": n, "title": d["title"], "section": d["section"], "url": d["url"], "score": h.score}
                for n, (d, h) in enumerate(zip(docs, hits, strict=True), start=1)
            ],
        }
