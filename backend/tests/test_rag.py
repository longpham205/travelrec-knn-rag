import numpy as np
import pytest

from backend.core.registry import Registry
from backend.core.text import slugify
from backend.evaluation.rag_metrics import hit_at_k, is_relevant, overlap, reciprocal_rank, token_f1
from backend.rag.chunking import (
    FixedChunker,
    SectionChunker,
    SemanticChunker,
    SentenceChunker,
    build_chunker,
    resolve_chunking,
    split_sections,
    split_sentences,
    window,
)
from backend.rag.prompts import build_prompt
from backend.rag.retrievers import (
    DenseRetriever,
    Hit,
    HybridRetriever,
    RerankRetriever,
    build_retriever,
    detect_city,
    tokenize,
)

PAGE = {
    "site": "wikivoyage", "lang": "vi", "title": "Đà Lạt", "url": "u", "revid": 1, "city": "Đà Lạt",
    "text": "Mở đầu về Đà Lạt.\n\n== Ăn ==\nBánh căn và lẩu gà lá é. Cà phê view đồi.\n\n=== Bình dân ===\n"
            "Chợ đêm.\n\n== Tham khảo ==\nNguồn abc.",
}
CHUNKS = [
    {"title": "Đà Lạt", "section": "Ăn", "text": "bánh căn lẩu gà lá é rất ngon"},
    {"title": "Nha Trang", "section": "Biển", "text": "bãi biển dài cát trắng lặn ngắm san hô"},
    {"title": "Huế", "section": "Xem", "text": "đại nội lăng tẩm các vua triều Nguyễn"},
]


class Fixed:
    """Retriever giả trả về thứ tự cho sẵn."""

    def __init__(self, order, scores=None):
        self.order, self.scores = order, scores or [1.0] * len(order)

    def search(self, q, k):
        return [Hit(i, s) for i, s in zip(self.order[:k], self.scores, strict=False)]


class KeywordEmbedder:
    """Embedder giả: mỗi chiều là một từ khoá, đủ để kiểm tra logic tìm kiếm mà không cần model."""

    VOCAB = ["ăn", "biển", "vua", "lẩu", "san"]

    def encode(self, texts, kind="passage"):
        v = np.array([[t.lower().count(w) for w in self.VOCAB] for t in texts], dtype=float) + 1e-3
        return v / np.linalg.norm(v, axis=1, keepdims=True)


# ---- core ----------------------------------------------------------------------------------------

def test_slugify_keeps_d():
    assert slugify("Đà Lạt") == "da_lat"
    assert slugify("Đảo Cát Bà") == "dao_cat_ba"


def test_registry_reports_choices():
    reg = Registry("Thứ")
    reg.register("a", "b")(dict)
    assert reg.build("b", x=1) == {"x": 1}
    with pytest.raises(ValueError, match="Có: a, b"):
        reg.get("c")


# ---- chunking ------------------------------------------------------------------------------------

def test_split_sections_builds_path():
    assert [n for n, _ in split_sections(PAGE["text"])] == ["", "Ăn", "Ăn > Bình dân", "Tham khảo"]


def test_window_overlap():
    parts = window(list(range(10)), size=4, overlap=1)
    assert parts[0] == [0, 1, 2, 3] and parts[1][0] == 3 and parts[-1][-1] == 9


def test_section_chunker_skips_and_filters():
    chunks = SectionChunker(min_words=1, skip_sections=["Tham khảo"]).split(PAGE)
    assert [c["section"] for c in chunks] == ["", "Ăn", "Ăn > Bình dân"]
    assert len({c["id"] for c in chunks}) == len(chunks)
    assert SectionChunker(min_words=100).split(PAGE) == []


def test_fixed_chunker_crosses_sections():
    chunks = FixedChunker(size=8, overlap=0, min_words=1, skip_sections=["Tham khảo"]).split(PAGE)
    assert chunks[0]["section"] == "" and "Bánh" in chunks[0]["text"]  # đoạn đầu vượt qua ranh giới mục


def test_sentence_chunker_packs_sentences():
    assert split_sentences("Một hai. Ba bốn! Năm") == ["Một hai.", "Ba bốn!", "Năm"]
    chunker = SentenceChunker(size=6, overlap_sentences=0, min_words=1, skip_sections=["Tham khảo"])
    chunks = chunker.split(PAGE)
    ans = [c["text"] for c in chunks if c["section"] == "Ăn"]
    assert ans == ["Bánh căn và lẩu gà lá é.", "Cà phê view đồi."]


def test_semantic_chunker_cuts_on_topic_change():
    page = {**PAGE, "text": "Lẩu ăn ngon. Ăn lẩu gà. Biển san hô đẹp. Lặn biển ngắm san hô."}
    chunks = SemanticChunker(KeywordEmbedder(), breakpoint_percentile=60, min_words=1).split(page)
    expected = ["Lẩu ăn ngon. Ăn lẩu gà.", "Biển san hô đẹp. Lặn biển ngắm san hô."]
    assert [c["text"] for c in chunks] == expected


def test_resolve_chunking_keeps_only_shared_keys():
    default = {"strategy": "section", "size": 250, "overlap": 50, "min_words": 30, "skip_sections": ["X"]}
    assert resolve_chunking(default, None) is default
    assert resolve_chunking(default, {"strategy": "sentence"}) == {
        "strategy": "sentence", "min_words": 30, "skip_sections": ["X"]}
    assert isinstance(build_chunker(resolve_chunking(default, {"strategy": "sentence"})), SentenceChunker)


# ---- retrievers ----------------------------------------------------------------------------------

def test_tokenize_adds_bigrams():
    assert tokenize("Bãi Biển đẹp") == ["bãi", "biển", "đẹp", "bãi_biển", "biển_đẹp"]


@pytest.mark.parametrize("kind", ["bm25", "tfidf"])
def test_lexical_retrievers_find_relevant_chunk(kind):
    assert build_retriever(kind, CHUNKS).search("lặn biển san hô", 1)[0].index == 1


def test_dense_retriever_and_cache(tmp_path):
    r = DenseRetriever(CHUNKS, KeywordEmbedder(), cache_dir=tmp_path, cache_key="kw")
    assert r.search("lăng vua", 1)[0].index == 2
    assert len(list(tmp_path.glob("emb_*.npy"))) == 1
    DenseRetriever(CHUNKS[:2], KeywordEmbedder(), cache_dir=tmp_path, cache_key="kw")
    assert len(list(tmp_path.glob("emb_*.npy"))) == 2  # đổi danh sách đoạn → cache mới, không dùng nhầm


def test_hybrid_rrf_prefers_agreement():
    hits = HybridRetriever([Fixed([0, 1, 2]), Fixed([1, 0, 2])], fusion="rrf").search("q", 3)
    assert {hits[0].index, hits[1].index} == {0, 1} and hits[2].index == 2


def test_hybrid_weighted_uses_weights():
    a, b = Fixed([0, 1], [10.0, 0.0]), Fixed([1, 0], [5.0, 0.0])
    assert HybridRetriever([a, b], fusion="weighted", weights=[1, 3]).search("q", 1)[0].index == 1
    with pytest.raises(ValueError):
        HybridRetriever([a, b], fusion="max")


def test_build_hybrid_from_spec():
    spec = {"type": "hybrid", "fusion": "weighted", "components": [{"type": "bm25"}, {"type": "tfidf"}]}
    assert build_retriever(spec, CHUNKS).search("đại nội vua", 1)[0].index == 2


def test_rerank_reorders():
    class LongestFirst:
        def score(self, q, passages):
            return [len(p) for p in passages]

    hits = RerankRetriever(Fixed([2, 0, 1]), LongestFirst(), CHUNKS, depth=3).search("q", 1)
    assert hits[0].index == 1  # đoạn Nha Trang dài nhất


def test_unknown_retriever_lists_choices():
    with pytest.raises(ValueError, match="bm25"):
        build_retriever({"type": "faiss"}, CHUNKS)


def test_detect_city_prefers_longest_alias():
    aliases = {"Huế": ["huế", "hue"], "Đà Nẵng": ["đà nẵng", "da nang"]}
    assert detect_city("Ăn gì ở Đà Nẵng?", aliases) == "Đà Nẵng"
    assert detect_city("Đi Hà Nội", aliases) is None


# ---- đánh giá ------------------------------------------------------------------------------------

def test_relevance_is_chunking_independent():
    gold = "Bánh căn và lẩu gà lá é rất ngon ở Đà Lạt"
    chunk = {"site": "wikivoyage", "lang": "vi", "title": "Đà Lạt", "text": "lẩu gà lá é rất ngon"}
    assert overlap(chunk["text"], gold) == 1.0
    assert is_relevant(chunk, "wikivoyage:vi:Đà Lạt", gold)
    assert not is_relevant(chunk, "wikipedia:vi:Đà Lạt", gold)  # khác trang
    assert not is_relevant({**chunk, "text": "chợ đêm bán áo len"}, "wikivoyage:vi:Đà Lạt", gold)


def test_rag_metrics():
    assert hit_at_k([False, True], 1) == 0 and hit_at_k([False, True], 2) == 1
    assert reciprocal_rank([False, True]) == 0.5 and reciprocal_rank([False]) == 0
    # precision 5/5, recall 5/6
    assert token_f1("tháng 12 đến tháng 3", "Từ tháng 12 đến tháng 3") == pytest.approx(10 / 11)


def test_build_prompt_numbers_sources():
    docs = [{"title": "A", "section": "Ăn", "text": "x"}, {"title": "B", "section": "", "text": "y"}]
    p = build_prompt("Ăn gì?", docs)
    assert "[1] A — Ăn" in p and "[2] B" in p and p.endswith("CÂU HỎI: Ăn gì?")


def test_city_filter_keeps_only_detected_city():
    from backend.rag.retrievers import CityFilterRetriever

    chunks = [{"city": "Huế"}, {"city": "Đà Lạt"}, {"city": "Huế"}, {"city": "Đà Lạt"}]
    base = Fixed([1, 0, 3, 2])
    r = CityFilterRetriever(base, chunks, {"Huế": ["huế"], "Đà Lạt": ["đà lạt"]})
    assert [h.index for h in r.search("Ăn gì ở Huế?", 2)] == [0, 2]
    assert [h.index for h in r.search("Ăn gì ngon?", 2)] == [1, 0]  # không nhắc thành phố: giữ nguyên
