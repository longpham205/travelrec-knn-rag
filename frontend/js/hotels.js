// Gợi ý khách sạn (KNN): chọn khách sạn đã ở, chọn thành phố và mô hình, hiện danh sách gợi ý.

import { escapeHtml, hotelListHtml, recommend } from "./api.js";

const $ = (id) => document.getElementById(id);

function renderLiked(state) {
  $("liked").innerHTML = [...state.liked].map(([id, name]) =>
    `<span class="chip">${escapeHtml(name)} <button data-id="${id}" aria-label="Bỏ">×</button></span>`
  ).join("");
}

export function initHotels(state) {
  $("liked").addEventListener("click", (e) => {
    if (e.target.dataset.id) {
      state.liked.delete(e.target.dataset.id);
      renderLiked(state);
    }
  });

  $("hotel-search").addEventListener("input", (e) => {
    const q = e.target.value.trim().toLowerCase();
    const city = $("city").value;
    const matches = q.length < 2 ? [] : state.hotels
      .filter((h) => (!city || h.location === city) && h.name.toLowerCase().includes(q) && !state.liked.has(h.hotel_id))
      .slice(0, 8);
    $("hotel-options").innerHTML = matches.map((h) =>
      `<li data-id="${h.hotel_id}" data-name="${escapeHtml(h.name)}">${escapeHtml(h.name)}`
      + ` <span class="muted">· ${escapeHtml(h.location)}</span></li>`
    ).join("");
  });

  $("hotel-options").addEventListener("click", (e) => {
    const li = e.target.closest("li");
    if (!li) return;
    state.liked.set(li.dataset.id, li.dataset.name);
    renderLiked(state);
    $("hotel-options").innerHTML = "";
    $("hotel-search").value = "";
  });

  $("recommend-btn").addEventListener("click", async () => {
    try {
      const recs = await recommend({
        liked: [...state.liked.keys()], city: $("city").value || null, model: $("model").value, k: 10,
      });
      const note = state.liked.size ? "" : `<p class="muted">Chưa chọn khách sạn nào nên xếp theo độ phổ biến.</p>`;
      $("recs").innerHTML = note + hotelListHtml(recs);
    } catch (err) {
      $("recs").innerHTML = `<li>Lỗi: ${escapeHtml(err.message)}</li>`;
    }
  });
}
