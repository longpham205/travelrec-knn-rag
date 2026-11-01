"""Adapter cho các mô hình ngôn ngữ. Mọi adapter có cùng hàm generate(prompt, system, json_mode) -> str.

Chọn nhà cung cấp trong config (rag.llm.provider). Thư viện của nhà cung cấp chỉ được import khi dùng tới,
nên không cần cài hết. Thêm nhà cung cấp mới: viết class có hàm generate rồi đăng ký bằng @LLMS.register.
"""

import re

from backend.core.registry import Registry
from backend.rag.providers import OPENAI_COMPATIBLE, openai_client, require_key

LLMS = Registry("LLM")

JSON_INSTRUCTION = "Chỉ trả về một đối tượng JSON hợp lệ, không thêm chữ nào khác."


def strip_json_fence(text: str) -> str:
    """Bỏ khung ```json ... ``` mà một số model hay bọc quanh JSON."""
    m = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    return m.group(1) if m else text.strip()


@LLMS.register("gemini")
class GeminiLLM:
    def __init__(self, model: str, temperature: float | None = None, max_tokens: int | None = None,
                 api_key_env: str = "GEMINI_API_KEY", timeout: float = 60, client=None):
        if client is None:
            from google import genai
            from google.genai import types

            # Giới hạn thời gian chờ (giây), không tự thử lại: máy chủ quá tải thì báo lỗi, không treo web
            options = types.HttpOptions(timeout=int(timeout * 1000),
                                        retry_options=types.HttpRetryOptions(attempts=1))
            client = genai.Client(api_key=require_key(api_key_env), http_options=options)
        self.client, self.model = client, model
        self.temperature, self.max_tokens = temperature, max_tokens

    def generate(self, prompt: str, system: str = "", json_mode: bool = False) -> str:
        from google.genai import types

        resp = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system or None,
                temperature=self.temperature,
                max_output_tokens=self.max_tokens,
                response_mime_type="application/json" if json_mode else None,
            ),
        )
        return resp.text


@LLMS.register(*OPENAI_COMPATIBLE)
class OpenAILLM:
    """OpenAI và mọi dịch vụ cùng định dạng API: Groq, OpenRouter, DeepSeek, Ollama, LM Studio, vLLM…"""

    def __init__(self, model: str, provider: str = "openai", temperature: float | None = None,
                 max_tokens: int | None = None, base_url: str | None = None, api_key_env: str | None = None,
                 timeout: float = 60, client=None):
        self.client = client or openai_client(provider, base_url, api_key_env, timeout)
        self.model, self.temperature, self.max_tokens = model, temperature, max_tokens

    def generate(self, prompt: str, system: str = "", json_mode: bool = False) -> str:
        messages = ([{"role": "system", "content": system}] if system else []) + [
            {"role": "user", "content": prompt}
        ]
        kwargs = {"model": self.model, "messages": messages}
        # Model suy luận (o-series, gpt-5…) không nhận temperature: để null trong config là không gửi
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        if self.max_tokens is not None:
            kwargs["max_completion_tokens"] = self.max_tokens
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        resp = self.client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""


@LLMS.register("anthropic")
class AnthropicLLM:
    """Claude qua SDK chính thức `anthropic`.

    - Không gửi temperature: từ 21/10/2026 API Claude trả lỗi 400 nếu có tham số này.
    - Độ sâu suy luận chỉnh bằng `effort` (low/medium/high/xhigh/max); để trống thì theo mặc định của model.
    - `fallbacks: default` bật cơ chế tự chuyển sang model khác khi bị bộ lọc an toàn từ chối (hỗ trợ trên
      claude-opus-5-5, claude-sonnet-5-5…). Model không hỗ trợ (ví dụ Haiku) thì đặt fallbacks: null.
    """

    FALLBACK_BETA = "server-side-fallback-2026-07-01"

    def __init__(self, model: str = "claude-opus-5-5", max_tokens: int = 16000, effort: str | None = None,
                 fallbacks: str | None = "default", api_key_env: str = "ANTHROPIC_API_KEY",
                 timeout: float = 120, client=None, temperature: float | None = None):
        # temperature được nhận để đổi provider không phải sửa config, nhưng không gửi đi (xem docstring)
        if client is None:
            import anthropic

            client = anthropic.Anthropic(api_key=require_key(api_key_env), timeout=timeout)
        self.client, self.model, self.max_tokens = client, model, max_tokens
        self.effort, self.fallbacks = effort, fallbacks

    def generate(self, prompt: str, system: str = "", json_mode: bool = False) -> str:
        if json_mode:
            system = f"{system}\n\n{JSON_INSTRUCTION}".strip()
        kwargs = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system
        if self.effort:
            kwargs["output_config"] = {"effort": self.effort}
        if self.fallbacks:
            kwargs.update(betas=[self.FALLBACK_BETA], fallbacks=self.fallbacks)
        resp = self.client.beta.messages.create(**kwargs)
        if resp.stop_reason == "refusal":
            raise RuntimeError(f"Claude từ chối trả lời: {getattr(resp, 'stop_details', None)}")
        text = "".join(b.text for b in resp.content if b.type == "text")
        return strip_json_fence(text) if json_mode else text


def build_llm(cfg: dict, **overrides):
    """cfg là mục rag.llm trong config. overrides dùng để đổi tạm một tham số (ví dụ temperature)."""
    params = {**cfg, **overrides}  # giữ cả giá trị null: ví dụ fallbacks: null nghĩa là tắt
    provider = params.pop("provider")
    if LLMS.get(provider) is OpenAILLM:
        params["provider"] = provider
    return LLMS.build(provider, **params)
