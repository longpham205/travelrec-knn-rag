// Mọi lời gọi tới backend nằm ở đây.

async function request(path, body) {
  const res = await fetch(path, body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : undefined);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

export const getCities = () => request("/api/cities");
export const getHotels = () => request("/api/hotels");
export const recommend = (payload) => request("/api/recommend", payload);
export const advise = (payload) => request("/api/advise", payload);

export const escapeHtml = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function hotelListHtml(items) {
  return items.map((h) =>
    `<li><strong>${escapeHtml(h.name)}</strong> <span class="muted">· ${escapeHtml(h.location)} · ${h.n_reviews} lượt</span></li>`
  ).join("");
}
