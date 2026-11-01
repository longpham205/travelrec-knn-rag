"""Định nghĩa các endpoint. Nhận sẵn các thành phần đã dựng để test được với dữ liệu giả."""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.core.logging import get_logger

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


def create_app(recommender, advisor=None, web_dir=None) -> FastAPI:
    app = FastAPI(title="Tư vấn du lịch Việt Nam (KNN + RAG)")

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

    if web_dir is not None:
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
