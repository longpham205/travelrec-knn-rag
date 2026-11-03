// Khung chat: gửi tin nhắn kèm ngữ cảnh (thành phố đang nói tới, khách sạn đã ở), hiện câu trả lời,
// nguồn và thẻ khách sạn. Bấm tên khách sạn để xem hồ sơ; bấm "Tôi đã ở đây" để KNN hiểu thêm sở thích.

import { chat, escapeHtml, hotelCard } from "./api.js";

const $ = (id) => document.getElementById(id);

const START = ["Đi Đà Lạt mùa nào đẹp?", "Hội An có món gì ngon?", "Gợi ý khách sạn ở Nha Trang",
  "Từ Đà Nẵng đi Hội An bằng cách nào?"];
const FOLLOW_UP = ["Còn ăn gì ngon?", "Có những điểm tham quan nào?", "Gợi ý khách sạn cho tôi"];

// Markdown tối thiểu mà LLM hay dùng: **đậm**, gạch đầu dòng (* hoặc -) và danh sách đánh số.
function renderAnswer(text) {
  const bold = (s) => s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  const out = [];
  let list = null;  // {tag, items} khi đang gom các dòng của một danh sách
  const flush = () => {
    if (list) out.push(`<${list.tag}>${list.items.map((i) => `<li>${i}</li>`).join("")}</${list.tag}>`);
    list = null;
  };
  for (const line of escapeHtml(text).split("\n")) {
    const m = line.match(/^\s*(?:([*-])|(\d+)[.)])\s+(.*)$/);
    if (m) {
      const tag = m[1] ? "ul" : "ol";
      if (!list || list.tag !== tag) { flush(); list = { tag, items: [] }; }
      list.items.push(bold(m[3]));
    } else {
      flush();
      if (line.trim()) out.push(`<p>${bold(line)}</p>`);
    }
  }
  flush();
  return out.join("");
}

function sourcesHtml(sources, label = `Nguồn (${sources.length} đoạn văn)`) {
  if (!sources.length) return "";
  const items = sources.map((s) =>
    `<li><a href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${escapeHtml(s.title)}</a>`
    + ` — ${escapeHtml(s.section || "Mở đầu")}</li>`).join("");
  return `<details class="sources"><summary>${escapeHtml(label)}</summary><ol>${items}</ol></details>`;
}

// Các trường có cấu trúc của hồ sơ khách sạn (địa chỉ, hạng sao…) và liên kết bản đồ
function profileFactsHtml(card) {
  const p = card.profile;
  const rows = [];
  if (p && p.found) {
    if (p.stars) rows.push(["Hạng sao", p.stars]);
    if (p.address) rows.push(["Địa chỉ", p.address]);
    if (p.suitable_for) rows.push(["Phù hợp", p.suitable_for]);
    if (p.highlights?.length) rows.push(["Nổi bật", p.highlights.join(" · ")]);
    if (p.notes) rows.push(["Lưu ý", p.notes]);
  }
  const facts = rows.map(([k, v]) => `<dt>${k}</dt><dd>${escapeHtml(v)}</dd>`).join("");
  const warn = p && p.found && p.confidence === "thấp"
    ? `<p class="muted">⚠ Thông tin hạn chế, có thể lẫn với khách sạn trùng tên.</p>` : "";
  return (facts ? `<dl class="facts">${facts}</dl>` : "") + warn
    + `<p><a href="${escapeHtml(card.maps_url)}" target="_blank" rel="noopener">📍 Xem trên Google Maps</a>`
    + (p?.accessed ? ` <span class="muted">· hồ sơ tra cứu ngày ${escapeHtml(p.accessed)}</span>` : "") + `</p>`;
}

function profileSources(card) {
  const p = card.profile;
  if (!p || !p.found) return [];
  return (p.sources || []).map((s) => ({ title: s.title, section: `hồ sơ ${p.name}`, url: s.url }));
}

function hotelsHtml(hotels, state) {
  if (!hotels.length) return "";
  const cards = hotels.map((h) => {
    const stayed = state.liked.has(h.hotel_id);
    return `<div class="hotel"><button type="button" class="hotel-name" data-card="${escapeHtml(h.hotel_id)}"`
      + ` title="Xem giới thiệu">${escapeHtml(h.name)}</button>`
      + `<span class="muted">${escapeHtml(h.location)} · ${h.n_reviews} lượt đánh giá</span>`
      + `<button type="button" class="stayed${stayed ? " on" : ""}" data-id="${escapeHtml(h.hotel_id)}"`
      + ` data-name="${escapeHtml(h.name)}">${stayed ? "✓ Đã ở" : "Tôi đã ở đây"}</button></div>`;
  }).join("");
  return `<div class="hotels">${cards}</div>`;
}

export function initChat(state) {
  const log = $("log");
  const input = $("message");

  const scroll = () => log.lastElementChild?.scrollIntoView({ behavior: "smooth", block: "start" });

  function add(role, html) {
    const div = document.createElement("div");
    div.className = `msg ${role}`;
    div.innerHTML = html;
    log.append(div);
    scroll();
    return div;
  }

  function renderContext() {
    $("ctx-city").innerHTML = state.city
      ? `<span class="chip">${escapeHtml(state.city)} <button type="button" id="clear-city" aria-label="Bỏ">×</button></span>`
      : "chưa chọn thành phố";
    $("ctx-liked").innerHTML = state.liked.size
      ? [...state.liked].map(([id, name]) =>
        `<span class="chip">${escapeHtml(name)} <button type="button" data-unlike="${escapeHtml(id)}" aria-label="Bỏ">×</button></span>`).join("")
      : "chưa có";
    $("ctx-city").classList.toggle("muted", !state.city);
    $("ctx-liked").classList.toggle("muted", !state.liked.size);
  }

  function suggest(list) {
    $("suggestions").innerHTML = list.map((s) => `<button type="button">${escapeHtml(s)}</button>`).join("");
  }

  // Tin nhắn giới thiệu một khách sạn: nội dung chính, thông tin hồ sơ, nguồn, khách sạn tương tự (ItemKNN)
  function hotelMessage(card, bodyHtml) {
    const similar = card.similar.length
      ? `<p class="muted">Khách sạn tương tự (người ở ${escapeHtml(card.name)} cũng hay chọn, theo ItemKNN):</p>`
        + hotelsHtml(card.similar, state) : "";
    return `<p><strong>${escapeHtml(card.name)}</strong> <span class="muted">· ${escapeHtml(card.city)}</span></p>`
      + bodyHtml + profileFactsHtml(card)
      + sourcesHtml(profileSources(card), `Nguồn của hồ sơ (${profileSources(card).length} trang)`) + similar;
  }

  const hotelSuggestions = (card) => card.profile?.found
    ? [`${card.name} có những tiện ích gì?`, `${card.name} phù hợp với ai?`, "Gợi ý khách sạn cho tôi"]
    : FOLLOW_UP;

  async function openHotel(id) {
    const wait = add("bot pending", "Đang mở hồ sơ khách sạn…");
    try {
      const card = await hotelCard(id);
      state.city = card.city;
      renderContext();
      wait.className = "msg bot";
      const p = card.profile;
      const body = p?.found ? renderAnswer(p.summary)
        : `<p>Mình chưa có thông tin giới thiệu đáng tin cậy về khách sạn này.</p>`;
      wait.innerHTML = hotelMessage(card, body);
      scroll();
      suggest(hotelSuggestions(card));
    } catch (err) {
      wait.className = "msg bot error";
      wait.textContent = "Lỗi: " + err.message;
    }
  }

  async function send(text) {
    text = text.trim();
    if (text.length < 2) return;
    add("user", escapeHtml(text));
    input.value = "";
    suggest([]);
    const wait = add("bot pending", "Đang tìm tài liệu và soạn câu trả lời…");
    try {
      const r = await chat({ message: text, city: state.city, liked: [...state.liked.keys()], model: $("model").value });
      state.city = r.city;
      renderContext();
      wait.className = "msg bot";
      if (r.intent === "hotel_info") {
        wait.innerHTML = hotelMessage(r.hotel, renderAnswer(r.answer));
        suggest(hotelSuggestions(r.hotel));
      } else {
        const title = r.hotels.length && r.intent === "travel"
          ? `<p class="muted">Khách sạn gợi ý ở ${escapeHtml(r.city)}:</p>` : "";
        wait.innerHTML = renderAnswer(r.answer) + sourcesHtml(r.sources) + title + hotelsHtml(r.hotels, state);
        suggest(r.city ? FOLLOW_UP : START);
      }
      scroll();
    } catch (err) {
      wait.className = "msg bot error";
      wait.textContent = "Lỗi: " + err.message;
      suggest(START);
    }
  }

  $("chat-form").addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input.value); }
  });
  $("suggestions").addEventListener("click", (e) => { if (e.target.tagName === "BUTTON") send(e.target.textContent); });

  log.addEventListener("click", (e) => {
    const name = e.target.closest("button.hotel-name");
    if (name) { openHotel(name.dataset.card); return; }
    const b = e.target.closest("button.stayed");
    if (!b) return;
    const on = !state.liked.has(b.dataset.id);
    if (on) state.liked.set(b.dataset.id, b.dataset.name); else state.liked.delete(b.dataset.id);
    // một khách sạn có thể xuất hiện ở nhiều tin nhắn: cập nhật mọi nút của nó
    log.querySelectorAll(`button.stayed[data-id="${CSS.escape(b.dataset.id)}"]`).forEach((x) => {
      x.classList.toggle("on", on);
      x.textContent = on ? "✓ Đã ở" : "Tôi đã ở đây";
    });
    renderContext();
  });

  document.querySelector(".context").addEventListener("click", (e) => {
    if (e.target.id === "clear-city") state.city = null;
    else if (e.target.dataset.unlike) state.liked.delete(e.target.dataset.unlike);
    else return;
    renderContext();
  });

  add("bot", "<p>Xin chào! Mình có thể trả lời câu hỏi về 9 thành phố du lịch (Đà Lạt, Nha Trang, Đà Nẵng, "
    + "Hội An, Huế, Vũng Tàu, Phan Thiết, Phú Quốc, Quy Nhơn) dựa trên Wikivoyage/Wikipedia, và gợi ý khách sạn "
    + "bằng KNN. Bấm \"Tôi đã ở đây\" trên các khách sạn bạn từng ở để gợi ý hợp với bạn hơn.</p>");
  suggest(START);
  renderContext();
}
