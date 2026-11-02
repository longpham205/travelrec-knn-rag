"""So sánh các cấu hình tìm kiếm (rag.experiments) trên bộ câu hỏi trong data/eval.

Mỗi thí nghiệm có thể đổi cách chia đoạn và/hoặc retriever. Đoạn tìm được tính là đúng nếu cùng trang và
trùng phần lớn nội dung với đoạn gốc của câu hỏi (xem backend/evaluation/rag_metrics.py), nên các cách chia
đoạn khác nhau vẫn so được với nhau.

Dùng:
    python scripts/06_eval_rag.py                         mọi thí nghiệm, mọi file qa_*.jsonl
    python scripts/06_eval_rag.py --exp bm25 hybrid_rrf   chỉ vài thí nghiệm
    python scripts/06_eval_rag.py --files qa_verified.jsonl
"""

import argparse
import json
import time

import numpy as np
import pandas as pd

from backend.core.config import load_config
from backend.core.io import read_jsonl
from backend.core.logging import get_logger
from backend.data.wiki import load_pages
from backend.evaluation.rag_metrics import hit_at_k, is_relevant, reciprocal_rank
from backend.rag.chunking import build_chunker, chunk_pages, resolve_chunking
from backend.rag.retrievers import RetrieverContext, build_retriever

KS = [1, 3, 5, 10]

parser = argparse.ArgumentParser()
parser.add_argument("--exp", nargs="*", help="tên thí nghiệm trong rag.experiments (mặc định: tất cả)")
parser.add_argument("--files", nargs="*", help="file trong data/eval (mặc định: mọi qa_*.jsonl)")
args = parser.parse_args()

cfg = load_config()
rag = cfg["rag"]
log = get_logger("06_eval_rag", cfg["paths"]["logs"] / "06_eval_rag.log")
eval_dir = cfg["paths"]["eval"]
files = [eval_dir / f for f in args.files] if args.files else sorted(eval_dir.glob("qa_*.jsonl"))
experiments = {n: e for n, e in rag["experiments"].items() if not args.exp or n in args.exp}
if not files:
    raise SystemExit(f"Chưa có bộ câu hỏi trong {eval_dir} (chạy scripts/04_generate_qa.py trước)")

# Chỉ chấm câu có đoạn gốc; câu ngoài phạm vi (gold_text rỗng) dùng cho đánh giá phần trả lời
questions = {
    f.name: [q for q in read_jsonl(f) if q.get("question") and q.get("gold_text")] for f in files
}
pages = load_pages(cfg["paths"]["wiki"], cfg["cities"])
ctx = RetrieverContext(embedding=rag["embedding"], llm=rag["llm"], cache_dir=cfg["paths"]["processed"],
                       cities={c: i["aliases"] for c, i in cfg["cities"].items()})
chunk_cache: dict[str, list[dict]] = {}

out_csv = cfg["paths"]["results"] / "rag_retrieval.csv"
out_csv.parent.mkdir(parents=True, exist_ok=True)
# Chạy một phần (--exp) thì giữ kết quả cũ của các thí nghiệm khác
previous = pd.read_csv(out_csv) if args.exp and out_csv.exists() else pd.DataFrame()
if not previous.empty:  # bỏ dòng sắp chạy lại và dòng của thí nghiệm đã xoá khỏi config
    keep = previous["thí nghiệm"].isin(rag["experiments"]) & ~previous["thí nghiệm"].isin(experiments)
    previous = previous[keep]


def save(rows: list[dict]) -> None:
    table = pd.concat([previous, pd.DataFrame(rows)], ignore_index=True)
    table.to_csv(out_csv, index=False)
    lines = ["| " + " | ".join(table.columns) + " |", "|" + "---|" * len(table.columns)]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in table.itertuples(index=False)]
    out_csv.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")


rows = []
for name, exp in experiments.items():
    chunk_cfg = resolve_chunking(rag["chunking"], exp.get("chunking"))
    retriever_spec = exp.get("retriever", rag["retriever"])
    try:
        key = json.dumps(chunk_cfg, sort_keys=True)
        if key not in chunk_cache:
            chunk_cache[key] = chunk_pages(pages, build_chunker(chunk_cfg, rag["embedding"]))
        chunks = chunk_cache[key]
        retriever = build_retriever(retriever_spec, chunks, ctx)
    except (ImportError, RuntimeError) as e:  # thiếu thư viện hoặc thiếu API key: bỏ qua thí nghiệm này
        log.warning("Bỏ qua %s: %s", name, e)
        continue
    log.info("%s: %d đoạn, retriever %s", name, len(chunks), retriever_spec)
    for fname, qs in questions.items():
        if not qs:  # file chỉ có câu ngoài phạm vi (không có đoạn gốc để chấm tìm kiếm)
            continue
        rel, start = [], time.perf_counter()
        for q in qs:
            hits = retriever.search(q["question"], max(KS))
            rel.append([is_relevant(chunks[h.index], q["gold_page"], q["gold_text"]) for h in hits])
        ms = (time.perf_counter() - start) * 1000 / max(len(qs), 1)
        row = {"thí nghiệm": name, "bộ câu hỏi": fname, "n": len(qs), "số đoạn": len(chunks)}
        for k in KS:
            row[f"Hit@{k}"] = round(float(np.mean([hit_at_k(r, k) for r in rel])), 4) if rel else None
        row["MRR"] = round(float(np.mean([reciprocal_rank(r) for r in rel])), 4) if rel else None
        row["ms/câu"] = round(ms, 1)
        rows.append(row)
    save(rows)  # ghi sau mỗi thí nghiệm, để chạy dở vẫn giữ được kết quả

log.info("Kết quả tìm kiếm:\n%s", pd.DataFrame(rows).to_string(index=False))
log.info("Đã ghi %s", out_csv)
