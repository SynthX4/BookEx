type ThemePreference = "system" | "light" | "dark";

const root = document.documentElement;
const selector = document.querySelector<HTMLSelectElement>("#theme-preference");
const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
// Keep the key and initial resolution in sync with includes/theme_init.html.
let preference: ThemePreference = root.dataset.themePreference === "light" ||
  root.dataset.themePreference === "dark" ? root.dataset.themePreference : "system";

const applyTheme = () => {
  root.dataset.themePreference = preference;
  root.classList.toggle("pf-v6-theme-dark",
    preference === "dark" || (preference === "system" && systemTheme.matches));
  if (selector) selector.value = preference;
};

applyTheme();
systemTheme.addEventListener("change", applyTheme);

if (selector) {
  selector.addEventListener("change", () => {
    if (selector.value !== "system" && selector.value !== "light" && selector.value !== "dark") return;
    preference = selector.value;
    applyTheme();
    try {
      localStorage.setItem("bookex-theme", preference);
    } catch { /* The selected theme still works when persistence is unavailable. */ }
  });
  document.querySelector<HTMLElement>(".theme-picker")?.removeAttribute("hidden");
}
