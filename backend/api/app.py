"""Định nghĩa các endpoint. Nhận sẵn các thành phần đã dựng để test được với dữ liệu giả."""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


class RecommendRequest(BaseModel):
    liked: list[str] = Field(default_factory=list, description="hotel_id các khách sạn đã ở")
    city: str | None = None
    k: int = Field(10, ge=1, le=50)
    model: str = "UserKNN"


class AdviseRequest(BaseModel):
    question: str = Field(min_length=3)
    k: int = Field(5, ge=1, le=20)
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
            raise HTTPException(503, "Chưa có kho tài liệu hoặc GEMINI_API_KEY; xem README")
        result = advisor.answer(req.question, req.k)
        # Nối hai phần: câu hỏi nhắc thành phố nào thì gợi ý khách sạn ở đó
        result["hotels"] = (
            recommender.recommend(req.liked, result["city"], 5, "UserKNN") if result["city"] else []
        )
        return result

    if web_dir is not None:
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
