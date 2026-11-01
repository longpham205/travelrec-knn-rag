"""Registry: ánh xạ tên trong config → class, để thêm lựa chọn mới chỉ cần viết class và đăng ký tên.

    LLMS = Registry("LLM")

    @LLMS.register("gemini")
    class GeminiLLM: ...

    llm = LLMS.build("gemini", model="...")
"""


class Registry:
    def __init__(self, kind: str):
        self.kind = kind
        self._items: dict[str, type] = {}

    def register(self, *names: str):
        def decorator(cls):
            for name in names:
                self._items[name] = cls
            return cls
        return decorator

    def get(self, name: str) -> type:
        if name not in self._items:
            raise ValueError(f"{self.kind} không hỗ trợ: {name!r}. Có: {', '.join(sorted(self._items))}")
        return self._items[name]

    def build(self, name: str, **kwargs):
        return self.get(name)(**kwargs)

    def names(self) -> list[str]:
        return sorted(self._items)
