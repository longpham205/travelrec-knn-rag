import pytest

from backend.core.text import slugify
from backend.evaluation.rag_metrics import hit_at_k, reciprocal_rank, token_f1
from backend.rag.chunking import chunk_page, split_sections, window
from backend.rag.generator import build_prompt
from backend.rag.retrievers import BM25Retriever, Hit, HybridRetriever, detect_city, tokenize

PAGE = {
    "site": "wikivoyage", "lang": "vi", "title": "Đà Lạt", "url": "u", "revid": 1, "city": "Đà Lạt",
    "text": "Mở đầu về Đà Lạt.\n\n== Ăn ==\nBánh căn và lẩu gà lá é.\n\n=== Bình dân ===\nChợ đêm.\n\n"
            "== Tham khảo ==\nNguồn abc.",
}


def test_slugify_keeps_d():
    assert slugify("Đà Lạt") == "da_lat"
    assert slugify("Đảo Cát Bà") == "dao_cat_ba"


def test_split_sections_builds_path():
    names = [n for n, _ in split_sections(PAGE["text"])]
    assert names == ["", "Ăn", "Ăn > Bình dân", "Tham khảo"]


def test_window_overlap():
    parts = window(list(range(10)), size=4, overlap=1)
    assert parts[0] == [0, 1, 2, 3] and parts[1][0] == 3 and parts[-1][-1] == 9


def test_chunk_page_skips_sections_and_short():
    chunks = chunk_page(PAGE, size=250, overlap=50, min_words=1, skip_sections=["Tham khảo"])
    assert [c["section"] for c in chunks] == ["", "Ăn", "Ăn > Bình dân"]
    assert len({c["id"] for c in chunks}) == len(chunks)
    assert chunk_page(PAGE, 250, 50, min_words=100, skip_sections=[]) == []


def test_tokenize_adds_bigrams():
    assert tokenize("Bãi Biển đẹp") == ["bãi", "biển", "đẹp", "bãi_biển", "biển_đẹp"]


def test_bm25_finds_relevant_chunk():
    chunks = [
        {"title": "Đà Lạt", "section": "Ăn", "text": "bánh căn lẩu gà lá é rất ngon"},
        {"title": "Nha Trang", "section": "Biển", "text": "bãi biển dài cát trắng lặn ngắm san hô"},
        {"title": "Huế", "section": "Xem", "text": "đại nội lăng tẩm các vua triều Nguyễn"},
    ]
    assert BM25Retriever(chunks).search("lặn biển san hô", 1)[0].index == 1


def test_hybrid_rrf_prefers_agreement():
    class Fixed:
        def __init__(self, order):
            self.order = order

        def search(self, q, k):
            return [Hit(i, 1.0) for i in self.order[:k]]

    hits = HybridRetriever([Fixed([0, 1, 2]), Fixed([1, 0, 2])], rrf_k=60).search("q", 3)
    assert {hits[0].index, hits[1].index} == {0, 1} and hits[2].index == 2


def test_detect_city_prefers_longest_alias():
    aliases = {"Huế": ["huế", "hue"], "Đà Nẵng": ["đà nẵng", "da nang"]}
    assert detect_city("Ăn gì ở Đà Nẵng?", aliases) == "Đà Nẵng"
    assert detect_city("Đi Hà Nội", aliases) is None


def test_rag_metrics():
    assert hit_at_k(["a", "b"], "b", 1) == 0 and hit_at_k(["a", "b"], "b", 2) == 1
    assert reciprocal_rank(["a", "b"], "b") == 0.5 and reciprocal_rank(["a"], "z") == 0
    # precision 5/5, recall 5/6
    assert token_f1("tháng 12 đến tháng 3", "Từ tháng 12 đến tháng 3") == pytest.approx(10 / 11)


def test_build_prompt_numbers_sources():
    docs = [{"title": "A", "section": "Ăn", "text": "x"}, {"title": "B", "section": "", "text": "y"}]
    p = build_prompt("Ăn gì?", docs)
    assert "[1] A — Ăn" in p and "[2] B" in p and p.endswith("CÂU HỎI: Ăn gì?")
