// Nút đổi giao diện sáng/tối. Lựa chọn lưu trong localStorage; chưa chọn thì theo hệ điều hành.

const root = document.documentElement;
const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

const current = () => root.dataset.theme || (systemDark.matches ? "dark" : "light");

export function initTheme() {
  const button = document.getElementById("theme-toggle");
  const render = () => {
    button.textContent = current() === "dark" ? "☀️ Giao diện sáng" : "🌙 Giao diện tối";
  };
  button.addEventListener("click", () => {
    root.dataset.theme = current() === "dark" ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch { /* trình duyệt chặn lưu: vẫn đổi được */ }
    render();
  });
  systemDark.addEventListener("change", render);
  render();
}
