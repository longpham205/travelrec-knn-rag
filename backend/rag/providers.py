"""Thông tin kết nối của các nhà cung cấp dùng chung API kiểu OpenAI (cho cả LLM lẫn embedding).

Ollama, Groq, OpenRouter, DeepSeek… đều nhận cùng định dạng request với OpenAI, chỉ khác địa chỉ và key,
nên một adapter OpenAI phục vụ được tất cả.
"""

import os

# tên nhà cung cấp → (base_url mặc định, biến môi trường chứa key)
OPENAI_COMPATIBLE = {
    "openai": (None, "OPENAI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY"),
    "ollama": (None, None),  # base_url lấy từ OLLAMA_BASE_URL, không cần key
    "openai_compatible": (None, None),  # tự khai báo base_url và api_key_env trong config
}


def require_key(env_name: str | None) -> str:
    key = os.getenv(env_name, "") if env_name else ""
    if not key:
        raise RuntimeError(f"Thiếu {env_name} (điền vào file .env)")
    return key


def openai_client(provider: str, base_url: str | None = None, api_key_env: str | None = None,
                  timeout: float = 60):
    """Tạo client OpenAI trỏ tới đúng nhà cung cấp."""
    from openai import OpenAI  # import muộn: chỉ cần cài khi dùng

    default_url, default_env = OPENAI_COMPATIBLE[provider]
    if provider == "ollama":
        base = base_url or os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434"
        return OpenAI(base_url=base.rstrip("/") + "/v1", api_key="ollama", timeout=timeout)
    if provider == "openai_compatible" and not base_url:
        raise RuntimeError("provider openai_compatible cần khai báo base_url trong config")
    return OpenAI(base_url=base_url or default_url, api_key=require_key(api_key_env or default_env),
                  timeout=timeout)
