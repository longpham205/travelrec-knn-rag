"""Chia các trang wiki đã tải thành đoạn → data/processed/chunks.jsonl."""

import json
from collections import Counter

from backend.core.config import load_config
from backend.core.io import write_jsonl
from backend.core.logging import get_logger
from backend.rag.chunking import chunk_page

cfg = load_config()
log = get_logger("03_build_chunks", cfg["paths"]["logs"] / "03_build_chunks.log")
rag = cfg["rag"]
chunks = []
for path in sorted(cfg["paths"]["wiki"].glob("*.json")):
    page = json.loads(path.read_text(encoding="utf-8"))
    chunks += chunk_page(page, **rag["chunk"], skip_sections=rag["skip_sections"])

out = cfg["paths"]["processed"] / "chunks.jsonl"
write_jsonl(out, chunks)

counts = Counter((c["city"], f"{c['site']}_{c['lang']}") for c in chunks)
sources = sorted({s for _, s in counts})
lines = [f"{'thành phố':<12}" + "".join(f"{s:>16}" for s in sources)]
for city in cfg["cities"]:
    lines.append(f"{city:<12}" + "".join(f"{counts.get((city, s), 0):>16}" for s in sources))
log.info("Số đoạn theo thành phố và nguồn:\n%s", "\n".join(lines))
log.info("Tổng %d đoạn → %s", len(chunks), out)
