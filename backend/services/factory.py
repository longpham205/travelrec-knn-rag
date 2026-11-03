"""Dựng các chức năng từ dữ liệu thật theo config, dùng cho API (và notebook nếu cần)."""

from backend.core.config import load_config
from backend.core.io import read_jsonl
from backend.core.logging import get_logger
from backend.data import vihorec
from backend.rag.llm import build_llm
from backend.rag.retrievers import RetrieverContext, build_retriever
from backend.recsys.baselines import MostPop
from backend.recsys.knn import ItemKNN, UserKNN
from backend.services.hotel_info import HotelInfo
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
        {"UserKNN": UserKNN(k=50), "ItemKNN": ItemKNN(k=200, shrink=20), "MostPop": MostPop()},
    )


def build_advisor(cfg: dict) -> TravelAdvisor | None:
    """Trả về None (tắt phần tư vấn) nếu chưa có kho tài liệu, thiếu API key hoặc thiếu thư viện."""
    chunks_path = cfg["paths"]["processed"] / "chunks.jsonl"
    if not chunks_path.exists():
        log.warning("Tắt phần tư vấn: chưa có %s (chạy scripts 02, 03)", chunks_path)
        return None
    rag = cfg["rag"]
    chunks = read_jsonl(chunks_path)
    try:
        llm = build_llm(rag["llm"])
        ctx = RetrieverContext(embedding=rag["embedding"], llm=rag["llm"],
                               cache_dir=cfg["paths"]["processed"],
                               cities={c: i["aliases"] for c, i in cfg["cities"].items()})
        retriever = build_retriever(rag["retriever"], chunks, ctx)
    except (ImportError, RuntimeError) as e:
        log.warning("Tắt phần tư vấn: %s", e)
        return None
    log.info("Phần tư vấn: LLM %s/%s, retriever %s",
             rag["llm"]["provider"], rag["llm"]["model"], rag["retriever"])
    aliases = {city: info["aliases"] for city, info in cfg["cities"].items()}
    return TravelAdvisor(chunks, retriever, llm, aliases, top_k=rag["top_k"])


def build_hotel_info(cfg: dict, recommender: HotelRecommender) -> HotelInfo:
    path = cfg["paths"]["hotels"] / "hotel_profiles.jsonl"
    profiles = read_jsonl(path) if path.exists() else []
    log.info("Hồ sơ khách sạn: %d (%s)", len(profiles), path)
    return HotelInfo(recommender.hotels[["hotel_id", "name", "location"]].to_dict("records"), profiles)


def build_all(cfg: dict | None = None) -> tuple[HotelRecommender, TravelAdvisor | None, dict]:
    cfg = cfg or load_config()
    return build_recommender(cfg), build_advisor(cfg), cfg
