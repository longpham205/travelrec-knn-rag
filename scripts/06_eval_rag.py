"""Đánh giá phần tìm kiếm của RAG trên bộ câu hỏi trong data/eval.

Dùng: python scripts/06_eval_rag.py [tên_file.jsonl ...]   (mặc định: mọi file qa_*.jsonl)
Retriever dense/hybrid cần cài sentence-transformers; nếu chưa cài thì chỉ chạy BM25.
"""

import importlib.util
import sys

import numpy as np
import pandas as pd

from backend.core.config import load_config
from backend.core.io import read_jsonl
from backend.core.logging import get_logger
from backend.evaluation.rag_metrics import hit_at_k, reciprocal_rank
from backend.rag.retrievers import build_retriever

KS = [1, 3, 5, 10]

cfg = load_config()
log = get_logger("06_eval_rag", cfg["paths"]["logs"] / "06_eval_rag.log")
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
ids = [c["id"] for c in chunks]
files = [cfg["paths"]["eval"] / n for n in sys.argv[1:]] or sorted(cfg["paths"]["eval"].glob("qa_*.jsonl"))

names = ["bm25"]
if importlib.util.find_spec("sentence_transformers"):
    names += ["dense", "hybrid"]
else:
    log.warning("Chưa cài sentence-transformers → chỉ đánh giá BM25")
retrievers = {n: build_retriever(n, chunks, cfg["rag"], cfg["paths"]["processed"]) for n in names}

rows = []
for path in files:
    qa = pd.read_json(path, lines=True)
    qa = qa[qa["question"].notna() & qa["gold_chunk"].isin(ids)]  # bỏ câu skip và câu không có đáp án
    for name, r in retrievers.items():
        got = [[ids[h.index] for h in r.search(q, max(KS))] for q in qa["question"]]
        pairs = list(zip(got, qa["gold_chunk"], strict=True))
        row = {"bộ câu hỏi": path.name, "n": len(qa), "retriever": name}
        for k in KS:
            row[f"Hit@{k}"] = round(np.mean([hit_at_k(g, t, k) for g, t in pairs]), 4)
        row["MRR"] = round(np.mean([reciprocal_rank(g, t) for g, t in pairs]), 4)
        rows.append(row)

table = pd.DataFrame(rows)
out = cfg["paths"]["results"] / "rag_retrieval.csv"
out.parent.mkdir(parents=True, exist_ok=True)
table.to_csv(out, index=False)
log.info("Kết quả tìm kiếm:\n%s", table.to_string(index=False))
log.info("Đã ghi %s", out)
