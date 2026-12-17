"""Điểm vào của server.

Chạy: uvicorn backend.api.main:app --reload   (hoặc bin/run.bat) rồi mở http://127.0.0.1:8000
"""

from backend.api.app import create_app
from backend.services.factory import build_all, build_hotel_info

recommender, advisor, cfg = build_all()
app = create_app(recommender, advisor, cfg["paths"]["frontend"],
                 city_aliases={city: info["aliases"] for city, info in cfg["cities"].items()},
                 hotel_info=build_hotel_info(cfg, recommender),
                 chat_log=cfg["paths"]["logs"] / "chat_history.jsonl")
