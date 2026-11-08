"""Bảng so sánh các LLM trả lời của đợt llm_bench: độ chính xác, thời gian phản hồi, token, chi phí.

    python tools/llm_benchmark_report.py   → docs/results/llm_benchmark.{csv,md}, figures/llm_benchmark.png

Độ chính xác lấy từ giám khảo Claude độc lập (tools/manual_judge.py); thời gian và token do
scripts/07_eval_answers.py ghi lúc sinh câu trả lời. Giá là giá công bố ngày 08/11/2026 (USD / 1 triệu token).
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from backend.core.config import load_config
from backend.core.io import read_jsonl
from backend.core.logging import get_logger
from backend.evaluation.answer_judging import _md_table

VARIANT = "@llm_bench"
JUDGE = "claude/phien-doc-lap"
PRICES = {  # model: (vào, ra) USD / 1 triệu token
    "qwen/qwen3.8-27b": (0.80, 4.00),
    "gpt-5.6-luna": (0.20, 1.20),
    "gpt-5.4-nano": (0.20, 1.25),
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-5.6-terra": (2.00, 12.00),
    "gpt-5.6-sol": (5.00, 30.00),
    "gpt-5.5": (5.00, 30.00),
}

cfg = load_config()
log = get_logger("llm_benchmark_report", cfg["paths"]["logs"] / "llm_benchmark_report.log")
res = cfg["paths"]["results"]
rows = pd.DataFrame([r for r in read_jsonl(res / "rag_answers.jsonl") if r["llm"].endswith(VARIANT)])
rows["model"] = rows["llm"].str.removesuffix(" " + VARIANT).str.split("/", n=1).str[1]

# Thời gian và token: mỗi câu trả lời một lần (dòng chưa chấm)
gen = rows.drop_duplicates(["model", "file", "question"])
judged = rows[rows["judge_cfg"] == JUDGE]

out = []
for model, g in gen.groupby("model"):
    price_in, price_out = PRICES.get(model, (float("nan"), float("nan")))
    j = judged[judged["model"] == model]
    ins, oos = j[j["in_scope"]], j[~j["in_scope"]]
    cost = (g["tokens_in"].mean() * price_in + g["tokens_out"].mean() * price_out) / 1e6 * 1000
    out.append({
        "model": model, "n": len(g), "n_chấm": len(j),
        "đúng": ins["dung"].eq("co").mean() if len(ins) else None,
        "đúng + một phần": ins["dung"].isin(["co", "mot_phan"]).mean() if len(ins) else None,
        "đúng khi có đoạn gốc": ins[ins["retrieved_gold"]]["dung"].eq("co").mean() if len(ins) else None,
        "bám tài liệu": j["bam_tai_lieu"].mean() if len(j) else None,
        "từ chối đúng (ngoài phạm vi)": oos["tu_choi"].mean() if len(oos) else None,
        "từ chối sai (trong phạm vi)": ins["tu_choi"].mean() if len(ins) else None,
        "giây TB": g["latency_s"].mean(), "giây trung vị": g["latency_s"].median(),
        "giây p95": g["latency_s"].quantile(0.95),
        "token vào TB": g["tokens_in"].mean(), "token ra TB": g["tokens_out"].mean(),
        "token suy luận TB": g["tokens_reasoning"].mean(),
        "USD / 1000 câu": cost,
    })
table = pd.DataFrame(out).sort_values("USD / 1000 câu").round(3)
table.to_csv(res / "llm_benchmark.csv", index=False)
(res / "llm_benchmark.md").write_text("\n".join(_md_table(table)) + "\n", encoding="utf-8")
log.info("So sánh %d LLM:\n%s", len(table), table.to_string(index=False))

# Hình: độ chính xác theo chi phí, kích thước điểm theo thời gian trung vị
t = table.dropna(subset=["đúng"])
if len(t):
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    ax.scatter(t["USD / 1000 câu"], t["đúng"], s=60 + 40 * t["giây trung vị"], color="#2a7ad5", alpha=0.7)
    for _, r in t.iterrows():
        ax.annotate(f"{r['model']} ({r['giây trung vị']:.1f}s)", (r["USD / 1000 câu"], r["đúng"]),
                    xytext=(6, 4), textcoords="offset points", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlabel("Chi phí ước tính cho 1.000 câu hỏi (USD, thang log)")
    ax.set_ylabel("Tỉ lệ trả lời đúng (các câu trong phạm vi đã chấm)")
    ax.set_title("Độ chính xác và chi phí của các LLM trả lời (cùng bước tìm kiếm)")
    ax.grid(alpha=0.3)
    fig.savefig(res / "figures" / "llm_benchmark.png", bbox_inches="tight", facecolor="white")
