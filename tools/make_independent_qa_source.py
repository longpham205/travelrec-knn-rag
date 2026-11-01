"""Chọn đoạn văn cho bộ câu hỏi do một phiên Claude độc lập viết (data/eval/qa_claude.jsonl).

Lấy 14 đoạn mỗi thành phố (seed 2026), bỏ các đoạn đã dùng trong qa_generated.jsonl, xen kẽ thành phố.
Ghi ra data/processed/qa_claude_source.jsonl; yêu cầu giao cho phiên ra đề nằm trong data/eval/README.md.
"""

import itertools
import random

from backend.core.config import load_config
from backend.core.io import read_jsonl, write_jsonl
from backend.core.logging import get_logger
from backend.evaluation.rag_metrics import page_id

cfg = load_config()
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
used = {r["gold_chunk"] for r in read_jsonl(cfg["paths"]["eval"] / "qa_generated.jsonl")}
rng = random.Random(2026)
groups = []
for city in cfg["cities"]:
    pool = [c for c in chunks if c["city"] == city and c["id"] not in used]
    groups.append(rng.sample(pool, min(14, len(pool))))
sample = [c for g in itertools.zip_longest(*groups) for c in g if c]
rows = [{"gold_chunk": c["id"], "gold_page": page_id(c), "city": c["city"], "title": c["title"],
         "section": c["section"], "lang": c["lang"], "text": c["text"]} for c in sample]
out = cfg["paths"]["processed"] / "qa_claude_source.jsonl"
write_jsonl(out, rows)
get_logger("make_independent_qa_source").info("%d đoạn → %s", len(rows), out)
