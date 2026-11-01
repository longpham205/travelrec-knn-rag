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

from backend.core.config import load_config
from backend.core.io import append_jsonl, read_jsonl
from backend.core.logging import get_logger
from backend.evaluation.rag_metrics import page_id
from backend.rag.llm import QuotaExhausted, RotatingLLM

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
# Hết quota (lỗi 429) thì chuyển sang model kế tiếp trong rotate_models (quota miễn phí tính riêng từng model)
llm = RotatingLLM({**rag["llm"], **qa_cfg.get("llm", {})}, qa_cfg.get("rotate_models", []),
                  delay=qa_cfg.get("delay", 0))
log.info("Model sinh câu hỏi (theo thứ tự xoay vòng): %s", llm.models)

for i, c in enumerate(sample, start=1):
    if c["id"] in done:
        continue
    try:
        qa = json.loads(llm.generate(PROMPT.format(**c), json_mode=True))
    except QuotaExhausted:
        log.warning("Mọi model đều hết quota; dừng ở đoạn %d/%d, chạy lại sau để làm tiếp", i, len(sample))
        break
    except Exception as e:  # lỗi mạng / quá tải / JSON hỏng: bỏ qua đoạn này, lần chạy sau làm lại
        log.warning("[%d/%d] lỗi %s: %s", i, len(sample), c["id"], str(e)[:200])
        continue
    if qa.get("skip") or not qa.get("question"):
        qa = {"question": None, "answer": None}
    append_jsonl(out, {"gold_chunk": c["id"], "gold_page": page_id(c), "gold_text": c["text"],
                       "city": c["city"], "source": "llm", "generator": llm.model, **qa})
    log.info("[%d/%d] (%s) %s", i, len(sample), llm.model, qa["question"])
