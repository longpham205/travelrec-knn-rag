// Khởi động trang: trạng thái hội thoại dùng chung cho mọi tin nhắn.

import { initChat } from "./chat.js";
import { initTheme } from "./theme.js";

// city: thành phố đang nói tới (nhớ giữa các lượt); liked: khách sạn đã ở (hotel_id → tên), dùng cho KNN
const state = { city: null, liked: new Map() };

initTheme();
initChat(state);
