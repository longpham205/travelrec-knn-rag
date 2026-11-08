"""Cho một phiên Claude riêng chấm câu trả lời (giám khảo tham chiếu), cùng tiêu chí với 07_eval_answers.

    python tools/manual_judge.py export    → data/processed/judge_batch.jsonl (ẩn tên model, xáo trộn)
    python tools/manual_judge.py export --llm luna nano --questions 30
                                           chỉ xuất LLM có tên chứa luna/nano, cùng 30 câu chọn ngẫu nhiên
                                             data/processed/judge_key.jsonl   (khoá: id → LLM, file, câu hỏi)
    python tools/manual_judge.py import    ← data/processed/judge_claude.jsonl (phiên chấm ghi: id + 4 trường)
                                             → thêm vào docs/results/rag_answers.jsonl (giám khảo JUDGE_NAME)

Mỗi câu trả lời (LLM, bộ câu hỏi, câu hỏi) chỉ xuất một lần, kèm đúng các đoạn văn mà LLM đã nhận lúc trả lời.
"""

import argparse
import random

from backend.core.config import load_config
from backend.core.io import append_jsonl, read_jsonl, write_jsonl
from backend.core.logging import get_logger
from backend.evaluation.answer_judging import JUDGE_PROMPT, format_docs, write_summary
from backend.rag.retrievers import RetrieverContext, build_retriever

JUDGE_NAME = "claude/phien-doc-lap"
FIELDS = ("dung", "bam_tai_lieu", "tu_choi", "ly_do")

cfg = load_config()
rag = cfg["rag"]
log = get_logger("manual_judge", cfg["paths"]["logs"] / "manual_judge.log")
answers_path = cfg["paths"]["results"] / "rag_answers.jsonl"
batch_path = cfg["paths"]["processed"] / "judge_batch.jsonl"
key_path = cfg["paths"]["processed"] / "judge_key.jsonl"
result_path = cfg["paths"]["processed"] / "judge_claude.jsonl"


def unique_answers() -> dict[tuple, dict]:
    """Một dòng cho mỗi (LLM, file, câu hỏi); lấy dòng đầu tiên vì các giám khảo chấm cùng câu trả lời."""
    out = {}
    for r in read_jsonl(answers_path):
        out.setdefault((r["llm"], r["file"], r["question"]), r)
    return out


def export(llm_filter: list[str] | None = None, n_questions: int | None = None) -> None:
    """Chỉ xuất câu trả lời chưa có trong khoá (lần trước đã xuất); số thứ tự nối tiếp, khoá cũ giữ nguyên.

    llm_filter: chỉ lấy LLM có tên chứa một trong các chuỗi này. n_questions: chỉ lấy ngẫu nhiên chừng ấy câu
    hỏi, chung cho mọi LLM, để so các LLM trên cùng một tập câu.
    """
    old_keys = read_jsonl(key_path) if key_path.exists() else []
    exported = {(k["llm"], k["file"], k["question"]) for k in old_keys}
    items = [(a, r) for a, r in unique_answers().items()
             if a not in exported and (not llm_filter or any(f in a[0] for f in llm_filter))]
    if n_questions:
        questions = sorted({(a[1], a[2]) for a, _ in items})
        picked = set(random.Random(2026).sample(questions, min(n_questions, len(questions))))
        items = [(a, r) for a, r in items if (a[1], a[2]) in picked]
    if not items:
        log.info("Không có câu trả lời mới để xuất")
        return
    chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
    retriever = build_retriever(rag["retriever"], chunks, RetrieverContext(
        embedding=rag["embedding"], llm=rag["llm"], cache_dir=cfg["paths"]["processed"],
        cities={c: i["aliases"] for c, i in cfg["cities"].items()}))
    random.Random(2026 + len(old_keys)).shuffle(items)  # xáo trộn để không thấy câu trả lời theo từng model
    batch, keys = [], list(old_keys)
    for n, ((llm, file, question), r) in enumerate(items, start=len(old_keys) + 1):
        docs = [chunks[h.index] for h in retriever.search(question, rag["top_k"])]
        jid = f"J{n:03d}"
        batch.append({"id": jid, "prompt": JUDGE_PROMPT.format(
            question=question, gold=r.get("gold_answer") or "(không có)", docs=format_docs(docs),
            answer=r["answer"])})
        keys.append({"id": jid, "llm": llm, "file": file, "question": question})
    write_jsonl(batch_path, batch)
    write_jsonl(key_path, keys)
    log.info("Đã xuất %d bài chấm mới → %s (khoá: %s, tổng %d)", len(batch), batch_path, key_path, len(keys))


def import_() -> None:
    answers = unique_answers()
    keys = {k["id"]: k for k in read_jsonl(key_path)}
    already = {(r["llm"], r["file"], r["question"]) for r in read_jsonl(answers_path)
               if r["judge_cfg"] == JUDGE_NAME}
    added = skipped = 0
    for v in read_jsonl(result_path):
        k = keys[v["id"]]
        akey = (k["llm"], k["file"], k["question"])
        if akey in already:
            skipped += 1
            continue
        base = {f: x for f, x in answers[akey].items() if f not in FIELDS}
        append_jsonl(answers_path, {**base, "judge_cfg": JUDGE_NAME,
                                    "judge": "claude-opus-5-5 (phiên độc lập)",
                                    **{f: v.get(f) for f in FIELDS}})
        added += 1
    summary, agree = write_summary(answers_path, cfg["paths"]["results"] / "rag_answers_summary.md")
    log.info("Đã nhập %d bài chấm (%d đã có, bỏ qua)", added, skipped)
    log.info("Độ đồng ý giữa các giám khảo:\n%s", agree.to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["export", "import"])
    ap.add_argument("--llm", nargs="+", help="chỉ xuất LLM có tên chứa các chuỗi này")
    ap.add_argument("--questions", type=int, help="chỉ xuất chừng ấy câu hỏi (chung cho mọi LLM)")
    args = ap.parse_args()
    export(args.llm, args.questions) if args.action == "export" else import_()
