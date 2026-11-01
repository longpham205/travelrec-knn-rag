"""Chia các trang wiki đã tải thành đoạn theo rag.chunking → data/processed/chunks.jsonl."""

from collections import Counter

from backend.core.config import load_config
from backend.core.io import write_jsonl
from backend.core.logging import get_logger
from backend.data.wiki import load_pages
from backend.rag.chunking import build_chunker, chunk_pages

cfg = load_config()
log = get_logger("03_build_chunks", cfg["paths"]["logs"] / "03_build_chunks.log")
rag = cfg["rag"]
log.info("Chia đoạn: %s", rag["chunking"])
pages = load_pages(cfg["paths"]["wiki"], cfg["cities"])
chunks = chunk_pages(pages, build_chunker(rag["chunking"], rag["embedding"]))

out = cfg["paths"]["processed"] / "chunks.jsonl"
write_jsonl(out, chunks)

counts = Counter((c["city"], f"{c['site']}_{c['lang']}") for c in chunks)
sources = sorted({s for _, s in counts})
lines = [f"{'thành phố':<12}" + "".join(f"{s:>16}" for s in sources)]
for city in cfg["cities"]:
    lines.append(f"{city:<12}" + "".join(f"{counts.get((city, s), 0):>16}" for s in sources))
log.info("Số đoạn theo thành phố và nguồn:\n%s", "\n".join(lines))
log.info("Tổng %d đoạn → %s", len(chunks), out)
