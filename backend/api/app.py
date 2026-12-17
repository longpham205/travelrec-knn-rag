"""Định nghĩa các endpoint. Nhận sẵn các thành phần đã dựng để test được với dữ liệu giả."""

import time
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.core.io import append_jsonl
from backend.core.logging import get_logger
from backend.services.chat_assistant import ChatAssistant

log = get_logger(__name__)


class RecommendRequest(BaseModel):
    liked: list[str] = Field(default_factory=list, description="hotel_id các khách sạn đã ở")
    city: str | None = None
    k: int = Field(10, ge=1, le=50)
    model: str = "UserKNN"


class AdviseRequest(BaseModel):
    question: str = Field(min_length=3)
    k: int | None = Field(None, ge=1, le=20, description="số đoạn văn; bỏ trống thì dùng rag.top_k")
    liked: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    message: str = Field(min_length=2)
    city: str | None = Field(None, description="thành phố của các lượt trước (ngữ cảnh hội thoại)")
    liked: list[str] = Field(default_factory=list)
    model: str = "UserKNN"
    hotel: str | None = Field(None, description="khách sạn đang nói tới ở lượt trước")
    thread: str | None = Field(None, max_length=64, description="mã cuộc trò chuyện, chỉ để gom lịch sử")


def create_app(recommender, advisor=None, web_dir=None, city_aliases=None, hotel_info=None,
               chat_log: Path | None = None) -> FastAPI:
    """chat_log: file JSONL ghi lại mỗi lượt hỏi đáp (không ghi IP); None thì không ghi."""
    app = FastAPI(title="Tư vấn du lịch Việt Nam (KNN + RAG)")
    aliases = city_aliases or {c: [c] for c in recommender.cities()}
    chat = ChatAssistant(recommender, advisor, aliases, hotel_info)

    @app.get("/api/cities")
    def cities():
        return recommender.cities()

    @app.get("/api/hotels")
    def hotels(city: str | None = None):
        return recommender.list_hotels(city)

    @app.post("/api/recommend")
    def recommend(req: RecommendRequest):
        if req.model not in recommender.models:
            raise HTTPException(422, f"Mô hình hợp lệ: {list(recommender.models)}")
        try:
            return recommender.recommend(req.liked, req.city, req.k, req.model)
        except KeyError as e:
            raise HTTPException(404, str(e.args[0])) from e

    @app.post("/api/advise")
    def advise(req: AdviseRequest):
        if advisor is None:
            raise HTTPException(503, "Phần tư vấn đang tắt (thiếu tài liệu, API key hoặc thư viện), xem log")
        try:
            result = advisor.answer(req.question, req.k)
        except Exception as e:  # lỗi từ nhà cung cấp LLM (sai model, hết quota, mất mạng…): báo rõ, không 500
            log.exception("Lỗi khi gọi LLM")
            raise HTTPException(502, f"LLM lỗi: {type(e).__name__}: {str(e)[:300]}") from e
        # Nối hai phần: câu hỏi nhắc thành phố nào thì gợi ý khách sạn ở đó
        result["hotels"] = (
            recommender.recommend(req.liked, result["city"], 5, "UserKNN") if result["city"] else []
        )
        return result

    @app.get("/api/hotels/{hotel_id}/card")
    def hotel_card(hotel_id: str):
        if hotel_info is None or hotel_id not in hotel_info.hotels:
            raise HTTPException(404, f"Không có khách sạn: {hotel_id}")
        return chat.hotel_card(hotel_id)

    @app.post("/api/chat")
    def chat_reply(req: ChatRequest):
        if req.model not in recommender.models:
            raise HTTPException(422, f"Mô hình hợp lệ: {list(recommender.models)}")
        city = req.city if req.city in recommender.cities() else None
        try:
            start = time.perf_counter()
            result = chat.reply(req.message, city, req.liked, req.model, req.hotel)
        except KeyError as e:
            raise HTTPException(404, str(e.args[0])) from e
        except RuntimeError as e:  # phần tư vấn đang tắt
            raise HTTPException(503, str(e)) from e
        except Exception as e:  # lỗi từ nhà cung cấp LLM
            log.exception("Lỗi khi gọi LLM")
            raise HTTPException(502, f"LLM lỗi: {type(e).__name__}: {str(e)[:300]}") from e
        if chat_log is not None:
            append_jsonl(chat_log, {
                "time": datetime.now().isoformat(timespec="seconds"), "thread": req.thread,
                "question": req.message, "intent": result["intent"], "city": result.get("city"),
                "hotel": (result.get("hotel") or {}).get("hotel_id"), "answer": result["answer"],
                "sources": [s["title"] for s in result.get("sources", [])],
                "hotels": [h["name"] for h in result.get("hotels", [])],
                "latency_s": round(time.perf_counter() - start, 2)})
        return result

    if web_dir is not None:
        @app.middleware("http")
        async def revalidate_static(request, call_next):
            # Trình duyệt hỏi lại server mỗi lần (file không đổi thì nhận 304), tránh chạy JS cũ sau khi sửa
            response = await call_next(request)
            if not request.url.path.startswith("/api/"):
                response.headers["Cache-Control"] = "no-cache"
            return response

        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
