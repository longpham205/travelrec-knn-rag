"""Chấm câu trả lời của phần tư vấn: hệ thống trả lời bằng rag.llm, một LLM khác làm giám khảo.

Với mỗi câu hỏi (lấy mẫu từ data/eval/qa_*.jsonl, kèm mọi câu ngoài phạm vi):
1. Tìm đoạn văn bằng rag.retriever, trả lời bằng rag.llm (giống hệt web demo).
2. Chấm tự động: đoạn gốc có trong các đoạn đưa cho LLM không, câu trả lời có trích nguồn [n] không,
   F1 theo từ so với đáp án.
3. Giám khảo (rag.answer_eval.judge, nên khác hãng với rag.llm) chấm: đúng / một phần / sai so với đáp án,
   có bám tài liệu (không bịa) không, có từ chối không.

Kết quả từng câu: docs/results/rag_answers.jsonl (chạy lại thì bỏ qua câu đã chấm với cùng LLM).
Bảng tổng hợp: docs/results/rag_answers_summary.md.
"""

import json
import random
import re

import pandas as pd

from backend.core.config import load_config
from backend.core.io import append_jsonl, read_jsonl
from backend.core.logging import get_logger
from backend.evaluation.rag_metrics import is_relevant, token_f1
from backend.rag.llm import QuotaExhausted, RotatingLLM, build_llm
from backend.rag.prompts import SYSTEM_PROMPT, build_prompt
from backend.rag.retrievers import RetrieverContext, build_retriever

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

cfg = load_config()
rag, ev = cfg["rag"], cfg["rag"]["answer_eval"]
log = get_logger("07_eval_answers", cfg["paths"]["logs"] / "07_eval_answers.log")
out = cfg["paths"]["results"] / "rag_answers.jsonl"

# Câu hỏi: mỗi file trong phạm vi lấy mẫu per_file câu; file ngoài phạm vi lấy hết
rng = random.Random(ev["seed"])
questions = []
for f in sorted(cfg["paths"]["eval"].glob("qa_*.jsonl")):
    rows = [q for q in read_jsonl(f) if q.get("question")]
    if not any(q.get("gold_text") for q in rows):
        picked = rows
    else:
        picked = rng.sample(rows, min(ev["per_file"], len(rows)))
    questions += [{**q, "file": f.name} for q in picked]

answer_llm = build_llm(rag["llm"])
llm_name = f"{rag['llm']['provider']}/{rag['llm']['model']}"
judge = RotatingLLM(ev["judge"], ev.get("judge_rotate_models", []), delay=ev.get("delay", 0))
previous = read_jsonl(out) if out.exists() else []
done = {(r["file"], r["question"]) for r in previous if r["llm"] == llm_name}
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
retriever = build_retriever(rag["retriever"], chunks, RetrieverContext(
    embedding=rag["embedding"], llm=rag["llm"], cache_dir=cfg["paths"]["processed"]))
log.info("Chấm %d câu (%d đã chấm sẽ bỏ qua); trả lời: %s; giám khảo: %s",
         len(questions), sum((q["file"], q["question"]) in done for q in questions), llm_name, judge.models)

for i, q in enumerate(questions, start=1):
    if (q["file"], q["question"]) in done:
        continue
    docs = [chunks[h.index] for h in retriever.search(q["question"], rag["top_k"])]
    try:
        answer = answer_llm.generate(build_prompt(q["question"], docs), system=SYSTEM_PROMPT)
    except Exception as e:  # lỗi mạng / quota của LLM trả lời: bỏ qua câu này, lần chạy sau làm lại
        log.warning("[%d] lỗi khi trả lời: %s", i, str(e)[:200])
        continue
    in_scope = bool(q.get("gold_text"))
    gold = q.get("answer") or "(không có)"
    listing = "\n\n".join(f"[{n}] {d['title']} — {d['section']}\n{d['text']}" for n, d in enumerate(docs, 1))
    prompt = JUDGE_PROMPT.format(question=q["question"], gold=gold, docs=listing, answer=answer)
    try:
        verdict = json.loads(judge.generate(prompt, json_mode=True))
        if isinstance(verdict, list) and verdict:  # có model trả về [{...}] thay vì {...}
            verdict = verdict[0]
        if not isinstance(verdict, dict):
            raise ValueError(f"giám khảo trả về không đúng dạng: {verdict!r}"[:200])
    except QuotaExhausted:
        log.warning("Giám khảo hết quota mọi model; dừng ở câu %d/%d", i, len(questions))
        break
    except Exception as e:
        log.warning("[%d] lỗi khi chấm: %s", i, str(e)[:200])
        continue
    append_jsonl(out, {
        "file": q["file"], "city": q.get("city"), "question": q["question"],
        "gold_answer": q.get("answer"),
        "in_scope": in_scope, "llm": llm_name, "judge": judge.model, "answer": answer,
        "retrieved_gold": in_scope and any(is_relevant(d, q["gold_page"], q["gold_text"]) for d in docs),
        "cites": bool(re.search(r"\[\d+\]", answer)),
        "f1": round(token_f1(answer, q["answer"]), 4) if in_scope else None,
        **{k: verdict.get(k) for k in ("dung", "bam_tai_lieu", "tu_choi", "ly_do")},
    })
    log.info("[%d/%d] %s → %s", i, len(questions), q["question"][:60], verdict.get("dung"))

# Tổng hợp theo LLM trả lời và bộ câu hỏi
df = pd.DataFrame(read_jsonl(out))
rows = []
for (llm, file), g in df.groupby(["llm", "file"]):
    ins = g[g["in_scope"]]
    rows.append({
        "LLM trả lời": llm, "bộ câu hỏi": file, "n": len(g),
        "tìm được đoạn gốc": round(ins["retrieved_gold"].mean(), 3) if len(ins) else None,
        "đúng": round((ins["dung"] == "co").mean(), 3) if len(ins) else None,
        "đúng + một phần": round(ins["dung"].isin(["co", "mot_phan"]).mean(), 3) if len(ins) else None,
        "đúng khi tìm được đoạn gốc": round((ins[ins["retrieved_gold"]]["dung"] == "co").mean(), 3)
        if ins["retrieved_gold"].any() else None,
        "bám tài liệu": round(g["bam_tai_lieu"].mean(), 3),
        "có trích nguồn": round(g["cites"].mean(), 3),
        "từ chối sai (trong phạm vi)": round(ins["tu_choi"].mean(), 3) if len(ins) else None,
        "từ chối đúng (ngoài phạm vi)": round(g[~g["in_scope"]]["tu_choi"].mean(), 3)
        if (~g["in_scope"]).any() else None,
        "F1 theo từ": round(ins["f1"].mean(), 3) if len(ins) else None,
    })
summary = pd.DataFrame(rows)
lines = ["| " + " | ".join(summary.columns) + " |", "|" + "---|" * len(summary.columns)]
lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in summary.itertuples(index=False)]
(cfg["paths"]["results"] / "rag_answers_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
log.info("Tổng hợp:\n%s", summary.to_string(index=False))
