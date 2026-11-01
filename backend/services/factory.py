"""Dựng các chức năng từ dữ liệu thật theo config, dùng cho API (và notebook nếu cần)."""

from backend.core.config import load_config
from backend.core.io import read_jsonl
from backend.core.logging import get_logger
from backend.data import vihorec
from backend.rag.generator import GeminiGenerator
from backend.rag.retrievers import build_retriever
from backend.recsys.baselines import MostPop
from backend.recsys.knn import ItemKNN, UserKNN
from backend.services.hotel_recommender import HotelRecommender
from backend.services.travel_advisor import TravelAdvisor

log = get_logger(__name__)


def build_recommender(cfg: dict) -> HotelRecommender:
    data = vihorec.load(cfg["paths"]["vihorec"])
    # Demo dùng toàn bộ tương tác của benchmark; tham số theo kết quả chọn trên val
    # (docs/results/recsys_tuning.csv)
    return HotelRecommender(
        data.hotels,
        data.matrix("train", "val", "test"),
        {"UserKNN": UserKNN(k=50), "ItemKNN": ItemKNN(k=50), "MostPop": MostPop()},
    )


def build_advisor(cfg: dict) -> TravelAdvisor | None:
    """Trả về None (tắt phần tư vấn) nếu chưa có kho tài liệu hoặc Gemini key."""
    chunks_path = cfg["paths"]["processed"] / "chunks.jsonl"
    if not chunks_path.exists():
        log.warning("Tắt phần tư vấn: chưa có %s (chạy scripts 02, 03)", chunks_path)
        return None
    rag = cfg["rag"]
    chunks = read_jsonl(chunks_path)
    try:
        generator = GeminiGenerator(rag["gemini"]["model"], rag["gemini"]["temperature"])
    except RuntimeError as e:
        log.warning("Tắt phần tư vấn: %s", e)
        return None
    retriever = build_retriever(rag["retriever"], chunks, rag, cfg["paths"]["processed"])
    aliases = {city: info["aliases"] for city, info in cfg["cities"].items()}
    return TravelAdvisor(chunks, retriever, generator, aliases)


def build_all(cfg: dict | None = None) -> tuple[HotelRecommender, TravelAdvisor | None, dict]:
    cfg = cfg or load_config()
    return build_recommender(cfg), build_advisor(cfg), cfg
