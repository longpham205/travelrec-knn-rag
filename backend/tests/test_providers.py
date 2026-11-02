"""Adapter LLM và embedding, kiểm tra bằng client giả: đúng tham số gửi đi, đúng cách đọc kết quả.
Không gọi mạng thật, nên không cần API key."""

from types import SimpleNamespace as NS

import numpy as np
import pytest

from backend.rag.embeddings import GeminiEmbedder, OpenAIEmbedder, build_embedder
from backend.rag.llm import AnthropicLLM, GeminiLLM, OpenAILLM, build_llm, strip_json_fence
from backend.rag.providers import openai_client
from backend.rag.rerankers import LLMReranker


class Recorder:
    """Ghi lại kwargs của lần gọi cuối và trả về giá trị cho sẵn."""

    def __init__(self, result):
        self.result, self.kwargs = result, None

    def __call__(self, **kwargs):
        self.kwargs = kwargs
        return self.result


def fake_openai(text="xin chào"):
    create = Recorder(NS(choices=[NS(message=NS(content=text))]))
    emb = Recorder(NS(data=[NS(embedding=[3.0, 4.0]), NS(embedding=[1.0, 0.0])]))
    return NS(chat=NS(completions=NS(create=create)), embeddings=NS(create=emb)), create, emb


def test_openai_llm_sends_optional_params_only_when_set():
    client, create, _ = fake_openai()
    assert OpenAILLM("gpt-x", client=client).generate("hỏi") == "xin chào"
    assert create.kwargs == {"model": "gpt-x", "messages": [{"role": "user", "content": "hỏi"}]}

    llm = OpenAILLM("gpt-x", temperature=0.2, max_tokens=50, client=client)
    llm.generate("hỏi", system="sys", json_mode=True)
    assert create.kwargs["messages"][0] == {"role": "system", "content": "sys"}
    assert create.kwargs["temperature"] == 0.2 and create.kwargs["max_completion_tokens"] == 50
    assert create.kwargs["response_format"] == {"type": "json_object"}


def test_anthropic_llm_no_temperature_and_fallbacks():
    blocks = [NS(type="thinking"), NS(type="text", text='```json\n{"a": 1}\n```')]
    create = Recorder(NS(stop_reason="end_turn", content=blocks))
    client = NS(beta=NS(messages=NS(create=create)))
    llm = AnthropicLLM(client=client, effort="low", temperature=0.5)
    assert llm.generate("hỏi", system="sys", json_mode=True) == '{"a": 1}'
    kw = create.kwargs
    assert "temperature" not in kw and kw["model"] == "claude-opus-5-5"
    assert kw["output_config"] == {"effort": "low"} and kw["fallbacks"] == "default"
    assert kw["betas"] == [AnthropicLLM.FALLBACK_BETA] and "JSON" in kw["system"]

    AnthropicLLM(client=client, fallbacks=None).generate("hỏi")
    assert "fallbacks" not in create.kwargs and "betas" not in create.kwargs and "system" not in create.kwargs


def test_anthropic_refusal_raises():
    create = Recorder(NS(stop_reason="refusal", stop_details="cyber", content=[]))
    with pytest.raises(RuntimeError, match="từ chối"):
        AnthropicLLM(client=NS(beta=NS(messages=NS(create=create)))).generate("hỏi")


def test_gemini_llm_passes_config():
    create = Recorder(NS(text="ok"))
    llm = GeminiLLM("gemini-x", temperature=0.1, client=NS(models=NS(generate_content=create)))
    assert llm.generate("hỏi", system="sys", json_mode=True) == "ok"
    cfg = create.kwargs["config"]
    assert cfg.system_instruction == "sys" and cfg.temperature == 0.1
    assert cfg.response_mime_type == "application/json"


def test_build_llm_dispatches_and_reports_missing_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        build_llm({"provider": "groq", "model": "llama"})
    with pytest.raises(ValueError, match="anthropic"):
        build_llm({"provider": "khong-co", "model": "x"})
    with pytest.raises(TypeError):  # gõ sai tên tham số trong config thì báo lỗi, không lặng lẽ bỏ qua
        build_llm({"provider": "gemini", "model": "x", "temprature": 0.1, "api_key_env": "X"})


def test_openai_client_presets(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://may-chu:11434/")
    assert str(openai_client("ollama").base_url).startswith("http://may-chu:11434/v1")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    assert "groq.com" in str(openai_client("groq").base_url)
    with pytest.raises(RuntimeError, match="base_url"):
        openai_client("openai_compatible")


def test_strip_json_fence():
    assert strip_json_fence('```json\n{"x": 1}\n```') == '{"x": 1}'
    assert strip_json_fence(' {"x": 1} ') == '{"x": 1}'


def test_openai_embedder_batches_and_normalizes():
    client, _, emb = fake_openai()
    out = OpenAIEmbedder("emb", client=client, batch_size=2).encode(["a", "b"])
    assert emb.kwargs == {"model": "emb", "input": ["a", "b"]}
    assert np.allclose(out, [[0.6, 0.8], [1.0, 0.0]])


def test_gemini_embedder_task_type():
    embed = Recorder(NS(embeddings=[NS(values=[0.0, 2.0])]))
    out = GeminiEmbedder(client=NS(models=NS(embed_content=embed))).encode(["q"], kind="query")
    assert embed.kwargs["config"].task_type == "RETRIEVAL_QUERY" and np.allclose(out, [[0, 1]])


def test_build_embedder_unknown():
    with pytest.raises(ValueError, match="sentence_transformers"):
        build_embedder({"provider": "khong-co", "model": "x"})


def test_llm_reranker_parses_scores():
    class FakeLLM:
        def generate(self, prompt, system="", json_mode=False):
            assert json_mode and "[ĐOẠN 2]" in prompt
            return '{"scores": [2, 9]}'

    assert LLMReranker(FakeLLM()).score("q", ["a", "b"]) == [2.0, 9.0]


def test_rotating_llm_switches_on_quota_only():
    from backend.rag.llm import QuotaExhausted, RotatingLLM

    calls = []

    class Fake:
        def __init__(self, model):
            self.model = model

        def generate(self, prompt, system="", json_mode=False):
            calls.append(self.model)
            if self.model == "a":
                raise RuntimeError("429 RESOURCE_EXHAUSTED")
            if prompt == "lỗi khác":
                raise RuntimeError("503 UNAVAILABLE")
            return f"{self.model}:{prompt}"

    llm = RotatingLLM({"model": "a"}, ["b", "a"], factory=lambda cfg, model: Fake(model))
    assert llm.models == ["a", "b"]
    assert llm.generate("x") == "b:x" and llm.model == "b" and calls == ["a", "b"]
    with pytest.raises(RuntimeError, match="503"):  # lỗi không phải quota thì ném ra, không chuyển model
        llm.generate("lỗi khác")
    assert llm.model == "b"
    with pytest.raises(QuotaExhausted):
        RotatingLLM({"model": "a"}, factory=lambda cfg, model: Fake(model)).generate("x")


def test_rotating_llm_retries_rate_limit_before_switching():
    from backend.rag.llm import RotatingLLM

    attempts = {"a": 0}

    class Flaky:
        def __init__(self, model):
            self.model = model

        def generate(self, prompt, system="", json_mode=False):
            attempts[self.model] = attempts.get(self.model, 0) + 1
            if self.model == "a" and attempts["a"] < 3:  # 2 lần 429 theo phút, lần 3 thành công
                raise RuntimeError("Error code: 429 rate_limit_exceeded")
            return self.model

    waits = []
    llm = RotatingLLM({"model": "a"}, ["b"], retries=3, wait=7, factory=lambda cfg, model: Flaky(model),
                      sleep=waits.append)
    assert llm.generate("x") == "a" and attempts["a"] == 3 and waits == [0, 7, 7]
