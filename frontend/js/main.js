// Khởi động trang: trạng thái dùng chung + nạp danh sách thành phố, khách sạn.

import { initAdvisor } from "./advisor.js";
import { escapeHtml, getCities, getHotels } from "./api.js";
import { initHotels } from "./hotels.js";

// liked: khách sạn người dùng đã ở (hotel_id → tên), dùng cho cả gợi ý lẫn hỏi đáp
const state = { liked: new Map(), hotels: [] };

initAdvisor(state);
initHotels(state);

const cities = await getCities();
document.getElementById("city").innerHTML +=
  cities.map((c) => `<option>${escapeHtml(c)}</option>`).join("");
state.hotels = await getHotels();
