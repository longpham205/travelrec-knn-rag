"""Vẽ hai sơ đồ cho báo cáo: quy trình trả lời câu hỏi (RAG) và kiến trúc tổng thể.

python tools/draw_diagrams.py   → docs/results/figures/diagram_rag_flow.png, diagram_architecture.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from backend.core.logging import get_logger

OUT = Path(__file__).resolve().parents[1] / "docs" / "results" / "figures"
BLUE, GREEN, ORANGE, GRAY = "#2a7ad5", "#1aa877", "#ec6a37", "#8c8c8c"
INK = "#222222"


def box(ax, x, y, w, h, title, lines=(), color=BLUE, fill=0.10):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.12",
            fc=matplotlib.colors.to_rgba(color, fill),
            ec=color,
            lw=1.6,
        )
    )
    ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", fontsize=11, weight="bold", color=INK)
    for i, s in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.68 - i * 0.34, s, ha="center", va="top", fontsize=9, color=INK)


def arrow(ax, p, q, text="", color=INK, style="-|>", ls="-", text_offset=(0, 0.12)):
    ax.add_patch(
        FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=14, lw=1.4, color=color, linestyle=ls)
    )
    if text:
        ax.text(
            (p[0] + q[0]) / 2 + text_offset[0],
            (p[1] + q[1]) / 2 + text_offset[1],
            text,
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=color,
        )


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def rag_flow():
    fig, ax = canvas(13, 5.6)
    # hàng chính: câu hỏi → 4 bước → câu trả lời
    box(ax, 0.2, 2.7, 1.9, 1.75, "Câu hỏi", ['"Hội An có những', 'món ăn đặc sản nào?"'], GRAY)
    box(ax, 2.6, 2.7, 2.1, 1.75, "1. Nhận diện", ["thành phố", "(so khớp tên gọi)"])
    box(
        ax,
        5.2,
        2.7,
        2.5,
        1.75,
        "2. Tìm KNN",
        ["embedding e5-base, cosine", "lọc theo thành phố", "lấy 10 đoạn gần nhất"],
    )
    box(ax, 8.2, 2.7, 2.1, 1.75, "3. Ghép prompt", ["10 đoạn đánh số [n]", "+ lời dặn hệ thống"])
    box(ax, 10.8, 2.7, 2.0, 1.75, "4. LLM", ["qwen3.8-27b (Groq)", "chỉ dựa vào tài liệu"], ORANGE)
    for x0, x1 in [(2.1, 2.6), (4.7, 5.2), (7.7, 8.2), (10.3, 10.8)]:
        arrow(ax, (x0, 3.58), (x1, 3.58))
    # kho tài liệu cho bước 2
    box(
        ax,
        5.2,
        0.35,
        2.5,
        1.5,
        "Kho tài liệu",
        ["1.267 đoạn văn, 9 thành phố", "vector tính sẵn (cache)"],
        GREEN,
    )
    arrow(ax, (6.45, 1.85), (6.45, 2.7))
    # đầu ra
    box(
        ax,
        9.6,
        0.35,
        3.2,
        1.5,
        "Câu trả lời",
        ["có trích nguồn [1], [2]…", 'hoặc "không có thông tin"'],
        ORANGE,
        0.05,
    )
    arrow(ax, (11.8, 2.7), (11.8, 1.85))
    # nhánh gợi ý khách sạn
    box(ax, 2.6, 0.35, 2.1, 1.5, "UserKNN", ["gợi ý khách sạn", "ở thành phố đó"], GREEN)
    arrow(ax, (3.65, 2.7), (3.65, 1.85), "thành phố", text_offset=(0.5, -0.1))
    ax.text(6.5, 5.3, "Quy trình trả lời một câu hỏi", ha="center", fontsize=13, weight="bold", color=INK)
    fig.savefig(OUT / "diagram_rag_flow.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def architecture():
    fig, ax = canvas(12, 8.4)
    box(ax, 2.2, 7.0, 7.6, 0.95, "Giao diện chatbot  (HTML / CSS / JavaScript)", color=GRAY)
    box(
        ax,
        2.2,
        5.6,
        7.6,
        1.05,
        "API  (FastAPI)",
        ["/api/chat · /api/hotels/{id}/card · /api/recommend · /api/advise"],
        GRAY,
    )
    box(
        ax,
        2.2,
        3.95,
        7.6,
        1.4,
        "Dịch vụ  (services)",
        [
            "ChatAssistant: nhớ thành phố, chọn RAG / KNN / hồ sơ khách sạn",
            "HotelRecommender  ·  TravelAdvisor  ·  HotelInfo",
        ],
    )
    box(ax, 2.2, 2.25, 3.6, 1.5, "Gợi ý  (recsys)", ["Random, MostPop", "UserKNN, ItemKNN"], GREEN)
    box(ax, 6.2, 2.25, 3.6, 1.5, "RAG  (rag)", ["chia đoạn, embedding,", "retriever, reranker, LLM"], ORANGE)
    box(
        ax,
        2.2,
        0.85,
        7.6,
        1.05,
        "Dữ liệu  (data)",
        ["ViHoRec (798 × 535)  ·  Wikivoyage / Wikipedia  ·  hồ sơ 270 khách sạn"],
        GRAY,
    )
    box(
        ax,
        2.2,
        -0.45,
        7.6,
        0.95,
        "Lõi dùng chung  (core): cấu hình, log, xử lý văn bản, registry",
        color=GRAY,
        fill=0.04,
    )
    for y0, y1 in [(7.0, 6.65), (5.6, 5.35)]:
        arrow(ax, (6.0, y0), (6.0, y1), style="<|-|>")
    arrow(ax, (4.0, 3.95), (4.0, 3.75))
    arrow(ax, (8.0, 3.95), (8.0, 3.75))
    arrow(ax, (4.0, 2.25), (4.0, 1.9))
    arrow(ax, (8.0, 2.25), (8.0, 1.9))
    # bên phải: cấu hình và pipeline đánh giá
    box(
        ax,
        10.2,
        4.1,
        1.7,
        2.55,
        "Cấu hình",
        ["default.yaml", "+ .env", "(đổi LLM,", "retriever,", "chia đoạn)"],
        BLUE,
        0.05,
    )
    arrow(ax, (10.6, 4.1), (9.8, 3.75), ls="--", color=BLUE)
    box(ax, 10.2, 2.25, 1.7, 1.5, "LLM API", ["Groq, Gemini,", "OpenAI…"], ORANGE, 0.05)
    arrow(ax, (9.8, 3.0), (10.2, 3.0), color=ORANGE, style="<|-|>")
    box(
        ax,
        0.1,
        0.85,
        1.7,
        2.9,
        "Đánh giá",
        ["evaluation", "+ pipeline", "scripts/01–07", "→ docs/results"],
        BLUE,
        0.05,
    )
    arrow(ax, (1.8, 3.0), (2.2, 3.0), ls="--", color=BLUE)
    arrow(ax, (1.8, 1.4), (2.2, 1.4), ls="--", color=BLUE)
    ax.text(6.0, 8.25, "Kiến trúc tổng thể hệ thống", ha="center", fontsize=13, weight="bold", color=INK)
    ax.set_ylim(-0.6, 8.5)
    fig.savefig(OUT / "diagram_architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rag_flow()
    architecture()
    get_logger("draw_diagrams").info(
        "Đã vẽ: %s, %s", OUT / "diagram_rag_flow.png", OUT / "diagram_architecture.png"
    )
