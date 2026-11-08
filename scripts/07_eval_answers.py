"""Chấm câu trả lời của phần tư vấn: hệ thống trả lời bằng rag.llm, một LLM khác làm giám khảo.

Với mỗi câu hỏi (lấy mẫu từ data/eval/qa_*.jsonl, kèm mọi câu ngoài phạm vi):
1. Tìm đoạn văn bằng rag.retriever, trả lời bằng rag.llm (giống hệt web demo).
2. Chấm tự động: đoạn gốc có trong các đoạn đưa cho LLM không, câu trả lời có trích nguồn [n] không,
   F1 theo từ so với đáp án.
3. Giám khảo (rag.answer_eval.judge, nên khác hãng với rag.llm) chấm: đúng / một phần / sai so với đáp án,
   có bám tài liệu (không bịa) không, có từ chối không.

Kết quả từng câu: docs/results/rag_answers.jsonl. Chạy lại thì bỏ qua câu đã chấm với cùng cặp (LLM trả lời,
giám khảo); đổi giám khảo thì dùng lại câu trả lời đã có của LLM đó (không sinh lại), để so các giám khảo
công bằng.
Bảng tổng hợp và độ đồng ý giữa các giám khảo: docs/results/rag_answers_summary.md.
"""

import json
import random
import re
import sys

from backend.core.config import load_config
from backend.core.io import append_jsonl, read_jsonl
from backend.core.logging import get_logger
from backend.evaluation.answer_judging import JUDGE_PROMPT, format_docs, write_summary
from backend.evaluation.rag_metrics import is_relevant, token_f1
from backend.rag.llm import QuotaExhausted, RotatingLLM
from backend.rag.prompts import SYSTEM_PROMPT, build_prompt
from backend.rag.retrievers import RetrieverContext, build_retriever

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

judge = RotatingLLM(ev["judge"], ev.get("judge_rotate_models", []), delay=ev.get("delay", 0),
                         retries=ev.get("rate_limit_retries", 0), wait=ev.get("rate_limit_wait", 0))
# Tên theo cấu hình (model đầu danh sách), không theo model thực tế sau khi xoay vòng
judge_name = f"{ev['judge']['provider']}/{ev['judge']['model']}"
# --answers-only: chỉ sinh và lưu câu trả lời (judge_cfg = "none"), chấm sau bằng giám khảo khác
# hoặc phiên Claude
# (tools/manual_judge.py). Dùng khi giám khảo đã hết quota trong ngày.
ANSWERS_ONLY = "--answers-only" in sys.argv
if ANSWERS_ONLY:
    judge_name = "none"
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
retriever = build_retriever(rag["retriever"], chunks, RetrieverContext(
    embedding=rag["embedding"], llm=rag["llm"], cache_dir=cfg["paths"]["processed"],
    cities={c: i["aliases"] for c, i in cfg["cities"].items()}))
# Các LLM trả lời cần so sánh (mặc định: rag.llm của web). Mỗi mục là một cấu hình LLM, có thể kèm
# rotate_models.
answer_cfgs = ev.get("answer_llms") or [rag["llm"]]

for llm_cfg in answer_cfgs:
    llm_cfg = dict(llm_cfg)
    answer_llm = RotatingLLM(llm_cfg, llm_cfg.pop("rotate_models", []), delay=ev.get("delay", 0),
                         retries=ev.get("rate_limit_retries", 0), wait=ev.get("rate_limit_wait", 0))
    llm_name = f"{llm_cfg['provider']}/{llm_cfg['model']}"
    # Đổi cấu hình tìm kiếm thì đặt `variant` để không dùng lại câu trả lời của cấu hình cũ
    if ev.get("variant"):
        llm_name += f" @{ev['variant']}"
    if llm_cfg["provider"] == ev["judge"]["provider"] and llm_cfg["model"] == ev["judge"]["model"]:
        raise SystemExit(f"Giám khảo trùng LLM trả lời ({llm_name}); hãy chọn giám khảo khác hãng")
    previous = read_jsonl(out) if out.exists() else []
    done = {(r["file"], r["question"]) for r in previous
            if r["llm"] == llm_name and (ANSWERS_ONLY or r["judge_cfg"] == judge_name)}
    old = {(r["file"], r["question"]): r for r in previous if r["llm"] == llm_name}
    log.info("Trả lời: %s; giám khảo: %s; %d câu (%d đã chấm sẽ bỏ qua, %d có sẵn câu trả lời)",
             answer_llm.models, judge.models, len(questions),
             sum((q["file"], q["question"]) in done for q in questions),
             sum((q["file"], q["question"]) in old for q in questions))

    for i, q in enumerate(questions, start=1):
        qkey = (q["file"], q["question"])
        if qkey in done:
            continue
        docs = [chunks[h.index] for h in retriever.search(q["question"], rag["top_k"])]
        if qkey in old:  # dùng lại câu trả lời đã có, để các giám khảo chấm cùng một câu trả lời
            answer, answer_model = old[qkey]["answer"], old[qkey].get("answer_model", llm_cfg["model"])
            cost = {k: old[qkey].get(k) for k in ("latency_s", "tokens_in", "tokens_out", "tokens_reasoning")}
        else:
            try:
                answer = answer_llm.generate(build_prompt(q["question"], docs), system=SYSTEM_PROMPT)
                answer_model = answer_llm.model
                usage = answer_llm.usage or {}
                cost = {"latency_s": round(answer_llm.latency, 2), "tokens_in": usage.get("in"),
                        "tokens_out": usage.get("out"), "tokens_reasoning": usage.get("reasoning")}
            except QuotaExhausted:
                log.warning("LLM trả lời hết quota mọi model; dừng ở câu %d/%d", i, len(questions))
                break
            except Exception as e:  # lỗi mạng / quá tải: bỏ qua câu này, lần chạy sau làm lại
                log.warning("[%d] lỗi khi trả lời: %s", i, str(e)[:200])
                continue
        in_scope = bool(q.get("gold_text"))
        gold = q.get("answer") or "(không có)"
        verdict = {}
        if not ANSWERS_ONLY:
            prompt = JUDGE_PROMPT.format(question=q["question"], gold=gold, docs=format_docs(docs),
                                         answer=answer)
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
            "gold_answer": q.get("answer"), "in_scope": in_scope,
            "llm": llm_name, "answer_model": answer_model, "judge_cfg": judge_name,
            "retriever": rag["retriever"], "top_k": rag["top_k"],
            "judge": None if ANSWERS_ONLY else judge.model,
            "answer": answer, **cost,
            "retrieved_gold": in_scope and any(is_relevant(d, q["gold_page"], q["gold_text"]) for d in docs),
            "cites": bool(re.search(r"\[\d+\]", answer)),
            "f1": round(token_f1(answer, q["answer"]), 4) if in_scope else None,
            **{k: verdict.get(k) for k in ("dung", "bam_tai_lieu", "tu_choi", "ly_do")},
        })
        log.info("[%d/%d] %s → %s", i, len(questions), q["question"][:60], verdict.get("dung"))

summary, agree = write_summary(out, cfg["paths"]["results"] / "rag_answers_summary.md")
log.info("Tổng hợp:\n%s", summary.to_string(index=False))
if not agree.empty:
    log.info("Độ đồng ý giữa các giám khảo:\n%s", agree.to_string(index=False))
