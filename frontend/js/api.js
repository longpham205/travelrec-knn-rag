// Mọi lời gọi tới backend nằm ở đây (xem docs/rules/coding-standards.md).
window.MienBackend = (() => {
  async function request(path, body) {
    const res = await fetch(path, body
      ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
      : undefined);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const d = data.detail;
      throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d) : res.statusText);
    }
    return data;
  }

  return {
    hotels: () => request("/api/hotels"),
    card: (id) => request(`/api/hotels/${encodeURIComponent(id)}/card`),
    recommend: (body) => request("/api/recommend", body),
    chat: (body) => request("/api/chat", body),
  };
})();
