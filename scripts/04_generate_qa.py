"""Sinh bộ câu hỏi đánh giá RAG → data/eval/qa_generated.jsonl.

LLM lấy theo rag.llm, ghi đè bởi rag.qa_generation.llm (có thể dùng nhà cung cấp/model khác).

Mỗi câu hỏi lưu kèm trang và nội dung đoạn văn sinh ra nó (gold_page, gold_text), nên đo được phần tìm kiếm
bằng Hit@K / MRR với bất kỳ cách chia đoạn nào.
Chạy lại được: các đoạn đã xử lý sẽ bỏ qua. Sau khi chạy, nhóm duyệt một mẫu và lưu câu đạt vào
qa_verified.jsonl (thêm trường "verified_by").
"""

import itertools
import json
import random
import time

from backend.core.config import load_config
from backend.core.io import append_jsonl, read_jsonl
from backend.core.logging import get_logger
from backend.evaluation.rag_metrics import page_id
from backend.rag.llm import build_llm

PROMPT = """Dưới đây là một đoạn văn về du lịch {city}.
Hãy viết 1 câu hỏi mà một khách du lịch Việt Nam có thể hỏi, và đoạn văn trả lời được.
Yêu cầu:
- Câu hỏi bằng tiếng Việt tự nhiên, diễn đạt lại bằng lời của khách, KHÔNG chép nguyên cụm từ trong đoạn.
- Câu hỏi phải nêu tên thành phố hoặc địa danh để hiểu được khi đứng riêng.
- Đáp án ngắn (dưới 30 từ), lấy từ đoạn văn, bằng tiếng Việt.
- Nếu đoạn văn không có thông tin hữu ích cho khách du lịch, trả về {{"skip": true}}.
Trả về JSON: {{"question": "...", "answer": "..."}}

ĐOẠN VĂN ({title} — {section}):
{text}"""

cfg = load_config()
log = get_logger("04_generate_qa", cfg["paths"]["logs"] / "04_generate_qa.log")
rag = cfg["rag"]
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
out = cfg["paths"]["eval"] / "qa_generated.jsonl"
done = {r["gold_chunk"] for r in read_jsonl(out)} if out.exists() else set()

# Lấy mẫu phân tầng theo thành phố để thành phố có nhiều tài liệu không lấn át
rng = random.Random(rag["qa_generation"]["seed"])
per_city = [
    rng.sample(pool, min(rag["qa_generation"]["per_city"], len(pool)))
    for pool in ([c for c in chunks if c["city"] == city] for city in cfg["cities"])
]
# Xen kẽ các thành phố (Đà Lạt, Nha Trang, …, rồi vòng lại), để nếu bị dừng giữa chừng vì hết quota
# thì các câu đã sinh vẫn chia đều cho mọi thành phố
sample = [c for group in itertools.zip_longest(*per_city) for c in group if c is not None]

qa_cfg = rag["qa_generation"]
log.info("Sinh câu hỏi cho %d đoạn (%d đoạn đã làm ở lần chạy trước sẽ bỏ qua)",
         len(sample), sum(c["id"] in done for c in sample))
base_cfg = {**rag["llm"], **qa_cfg.get("llm", {})}
# Hết quota (lỗi 429) thì chuyển sang model kế tiếp trong rotate_models (quota miễn phí tính riêng từng model)
models = [base_cfg["model"]] + [m for m in qa_cfg.get("rotate_models", []) if m != base_cfg["model"]]
current, llm = 0, None


def is_quota_error(e: Exception) -> bool:
    return "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)


for i, c in enumerate(sample, start=1):
    if c["id"] in done:
        continue
    while current < len(models):
        if llm is None:
            llm = build_llm(base_cfg, model=models[current])
            log.info("Dùng model %s", models[current])
        time.sleep(qa_cfg.get("delay", 0))  # tránh vượt giới hạn số lần gọi mỗi phút
        try:
            qa = json.loads(llm.generate(PROMPT.format(**c), json_mode=True))
        except Exception as e:
            if is_quota_error(e):
                log.warning("Model %s hết quota, chuyển model kế tiếp", models[current])
                current, llm = current + 1, None
                continue
            # lỗi mạng / quá tải / JSON hỏng: bỏ qua đoạn này, lần chạy sau làm lại
            log.warning("[%d/%d] lỗi %s: %s", i, len(sample), c["id"], str(e)[:200])
            break
        if qa.get("skip") or not qa.get("question"):
            qa = {"question": None, "answer": None}
        append_jsonl(out, {"gold_chunk": c["id"], "gold_page": page_id(c), "gold_text": c["text"],
                           "city": c["city"], "source": "llm", "generator": models[current], **qa})
        log.info("[%d/%d] %s", i, len(sample), qa["question"])
        break
    if current >= len(models):
        log.warning("Mọi model đều hết quota; dừng ở đoạn %d/%d, chạy lại sau để làm tiếp", i, len(sample))
        break
