"""Tiêu chí chấm câu trả lời RAG và bảng tổng hợp, dùng chung cho mọi giám khảo.

Giám khảo có thể là LLM gọi qua API (scripts/07_eval_answers.py) hoặc một phiên Claude chấm độc lập
(tools/manual_judge.py); cả hai dùng đúng JUDGE_PROMPT bên dưới để kết quả so được với nhau.
"""

from pathlib import Path

import pandas as pd

from backend.core.io import read_jsonl

JUDGE_PROMPT = """Bạn là giám khảo chấm câu trả lời của một trợ lý du lịch.
Trợ lý chỉ được dùng các TÀI LIỆU bên dưới.

CÂU HỎI: {question}
ĐÁP ÁN CHUẨN: {gold}

TÀI LIỆU ĐƯA CHO TRỢ LÝ:
{docs}

CÂU TRẢ LỜI CỦA TRỢ LÝ:
{answer}

Chấm theo 3 tiêu chí:
- "dung": câu trả lời có chứa ý chính của ĐÁP ÁN CHUẨN không: "co", "mot_phan" hoặc "khong".
  Nếu ĐÁP ÁN CHUẨN là "(không có)" thì câu hỏi nằm ngoài phạm vi; ghi "khong_ap_dung".
- "bam_tai_lieu": mọi thông tin cụ thể trong câu trả lời đều có trong TÀI LIỆU (true/false).
  Câu trả lời chỉ nói "không có thông tin" thì tính là true.
- "tu_choi": trợ lý có nói rằng tài liệu không có thông tin để trả lời không (true/false).
Trả về JSON:
{{"dung": "...", "bam_tai_lieu": true/false, "tu_choi": true/false, "ly_do": "một câu ngắn"}}"""


def format_docs(docs: list[dict]) -> str:
    return "\n\n".join(f"[{n}] {d['title']} — {d['section']}\n{d['text']}" for n, d in enumerate(docs, 1))


def _md_table(t: pd.DataFrame) -> list[str]:
    lines = ["| " + " | ".join(t.columns) + " |", "|" + "---|" * len(t.columns)]
    return lines + ["| " + " | ".join(str(v) for v in r) + " |" for r in t.itertuples(index=False)]


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Một dòng cho mỗi (LLM trả lời, giám khảo, bộ câu hỏi)."""
    rows = []
    for (llm, judge_cfg, file), g in df.groupby(["llm", "judge_cfg", "file"]):
        ins, oos = g[g["in_scope"]], g[~g["in_scope"]]
        hit = ins[ins["retrieved_gold"]]
        rows.append({
            "LLM trả lời": llm, "giám khảo": judge_cfg, "bộ câu hỏi": file, "n": len(g),
            "tìm được đoạn gốc": round(ins["retrieved_gold"].mean(), 3) if len(ins) else None,
            "đúng": round((ins["dung"] == "co").mean(), 3) if len(ins) else None,
            "đúng + một phần": round(ins["dung"].isin(["co", "mot_phan"]).mean(), 3) if len(ins) else None,
            "đúng khi tìm được đoạn gốc": round((hit["dung"] == "co").mean(), 3) if len(hit) else None,
            "bám tài liệu": round(g["bam_tai_lieu"].mean(), 3),
            "có trích nguồn": round(g["cites"].mean(), 3),
            "từ chối sai (trong phạm vi)": round(ins["tu_choi"].mean(), 3) if len(ins) else None,
            "từ chối đúng (ngoài phạm vi)": round(oos["tu_choi"].mean(), 3) if len(oos) else None,
            "F1 theo từ": round(ins["f1"].mean(), 3) if len(ins) else None,
        })
    return pd.DataFrame(rows)


def judge_agreement(df: pd.DataFrame) -> pd.DataFrame:
    """Tỉ lệ hai giám khảo cho cùng kết luận trên cùng một câu trả lời."""
    key = ["llm", "file", "question"]
    judges = sorted(df["judge_cfg"].unique())
    rows = []
    for i, a in enumerate(judges):
        for b in judges[i + 1:]:
            m = df[df["judge_cfg"] == a].merge(df[df["judge_cfg"] == b], on=key, suffixes=("_a", "_b"))
            if m.empty:
                continue
            rows.append({
                "giám khảo A": a, "giám khảo B": b, "số câu chung": len(m),
                "đồng ý 'đúng'": round((m["dung_a"] == m["dung_b"]).mean(), 3),
                "đồng ý 'bám tài liệu'": round((m["bam_tai_lieu_a"] == m["bam_tai_lieu_b"]).mean(), 3),
                "đồng ý 'từ chối'": round((m["tu_choi_a"] == m["tu_choi_b"]).mean(), 3),
            })
    return pd.DataFrame(rows)


def write_summary(answers_path: Path, md_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.DataFrame(read_jsonl(answers_path))
    df = df[df["judge_cfg"] != "none"]  # câu trả lời chưa chấm (07_eval_answers.py --answers-only)
    summary, agree = summarize(df), judge_agreement(df)
    text = _md_table(summary)
    if not agree.empty:
        text += ["", "Độ đồng ý giữa các giám khảo (cùng câu trả lời):", ""] + _md_table(agree)
    md_path.write_text("\n".join(text) + "\n", encoding="utf-8")
    return summary, agree
