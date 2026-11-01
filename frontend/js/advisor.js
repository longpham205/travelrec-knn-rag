// Khung hỏi đáp (RAG): gửi câu hỏi, hiện câu trả lời, nguồn và khách sạn gợi ý ở thành phố được nhắc.

import { advise, escapeHtml, hotelListHtml } from "./api.js";

const $ = (id) => document.getElementById(id);

function renderAnswer(text) {
  return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\n/g, "<br>");
}

export function initAdvisor(state) {
  $("ask-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = $("question").value.trim();
    if (!question) return;
    const box = $("answer");
    box.hidden = false;
    box.textContent = "Đang tìm tài liệu và soạn câu trả lời…";
    $("sources").innerHTML = "";
    $("ask-hotels").innerHTML = "";
    try {
      const r = await advise({ question, liked: [...state.liked.keys()] });
      box.innerHTML = renderAnswer(r.answer);
      $("sources").innerHTML = r.sources.map((s) =>
        `<li><a href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${escapeHtml(s.title)}</a>`
        + ` — ${escapeHtml(s.section || "Mở đầu")}</li>`
      ).join("");
      if (r.hotels.length) {
        $("ask-hotels").innerHTML =
          `<h3>Khách sạn gợi ý ở ${escapeHtml(r.city)}</h3><ol class="recs">${hotelListHtml(r.hotels)}</ol>`;
      }
    } catch (err) {
      box.textContent = "Lỗi: " + err.message;
    }
  });
}
