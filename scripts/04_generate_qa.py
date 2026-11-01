"""Sinh bộ câu hỏi đánh giá RAG bằng Gemini → data/eval/qa_generated.jsonl.

Mỗi câu hỏi gắn với đoạn văn sinh ra nó (gold_chunk), nên đo được phần tìm kiếm bằng Hit@K / MRR.
Chạy lại được: các đoạn đã xử lý sẽ bỏ qua. Sau khi chạy, nhóm duyệt một mẫu và lưu câu đạt vào
qa_verified.jsonl (thêm trường "verified_by").
"""

import json
import random

from backend.core.config import load_config
from backend.core.io import append_jsonl, read_jsonl
from backend.core.logging import get_logger
from backend.rag.generator import GeminiGenerator

PROMPT = """Dưới đây là một đoạn văn về du lịch {city}.
Hãy viết 1 câu hỏi mà một khách du lịch Việt Nam có thể hỏi, và đoạn văn trả lời được.
Yêu cầu:
- Câu hỏi bằng tiếng Việt tự nhiên, diễn đạt lại bằng lời của khách, KHÔNG chép nguyên cụm từ trong đoạn.
- Câu hỏi phải nêu tên thành phố hoặc địa danh để hiểu được khi đứng riêng.
- Đáp án ngắn (dưới 30 từ), lấy từ đoạn văn, bằng tiếng Việt.
- Nếu đoạn văn không có thông tin hữu ích cho khách du lịch, trả về {{"skip": true}}.
Trả về JSON: {{"question": "...", "answer": "..."}}

ĐOẠN VĂN ({title} — {section}):
{text}"""

cfg = load_config()
log = get_logger("04_generate_qa", cfg["paths"]["logs"] / "04_generate_qa.log")
rag = cfg["rag"]
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
out = cfg["paths"]["eval"] / "qa_generated.jsonl"
done = {r["gold_chunk"] for r in read_jsonl(out)} if out.exists() else set()

# Lấy mẫu phân tầng theo thành phố để thành phố có nhiều tài liệu không lấn át
rng = random.Random(rag["qa_generation"]["seed"])
sample = []
for city in cfg["cities"]:
    pool = [c for c in chunks if c["city"] == city]
    sample += rng.sample(pool, min(rag["qa_generation"]["per_city"], len(pool)))

gen = GeminiGenerator(rag["gemini"]["model"], temperature=0.7)
for i, c in enumerate(sample, start=1):
    if c["id"] in done:
        continue
    try:
        qa = json.loads(gen.generate(PROMPT.format(**c), system="", json_mode=True))
    except Exception as e:  # lỗi mạng / quota / JSON hỏng: bỏ qua đoạn này, chạy lại sau
        log.warning("[%d/%d] lỗi %s: %s", i, len(sample), c["id"], e)
        continue
    if qa.get("skip") or not qa.get("question"):
        qa = {"question": None, "answer": None}
    append_jsonl(out, {"gold_chunk": c["id"], "city": c["city"], "source": "gemini", **qa})
    log.info("[%d/%d] %s", i, len(sample), qa["question"])
