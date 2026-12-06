const themePreference = window.matchMedia("(prefers-color-scheme: dark)");
const themeKey = "quarto-color-scheme";
function updateTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const button = document.getElementById("theme");
  if (button) button.textContent = theme === "dark" ? "Modo claro" : "Modo escuro";
}
function savedTheme() {
  try { return localStorage.getItem(themeKey); } catch { return null; }
}
function preferredTheme() {
  return savedTheme() === "alternate" ? "dark"
    : savedTheme() === "default" ? "light" : themePreference.matches ? "dark" : "light";
}
updateTheme(preferredTheme());
themePreference.addEventListener("change", () => updateTheme(preferredTheme()));
window.addEventListener("storage", event => {
  if (event.key === themeKey) updateTheme(preferredTheme());
});
document.addEventListener("DOMContentLoaded", () => {
  updateTheme(preferredTheme());
  document.getElementById("theme").addEventListener("click", () => {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem(themeKey, theme === "dark" ? "alternate" : "default"); } catch {}
    updateTheme(theme);
  });
});
