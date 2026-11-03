// Mọi lời gọi tới backend nằm ở đây.

async function request(path, body) {
  const res = await fetch(path, body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : undefined);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

export const chat = (payload) => request("/api/chat", payload);
export const hotelCard = (id) => request(`/api/hotels/${encodeURIComponent(id)}/card`);

export const escapeHtml = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
