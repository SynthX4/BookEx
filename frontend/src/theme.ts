type ThemePreference = "system" | "light" | "dark";

const root = document.documentElement;
const picker = document.querySelector<HTMLElement>(".theme-picker");
const choices = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-theme]"));
const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
// Keep the key and initial resolution in sync with includes/theme_init.html.
let preference: ThemePreference = root.dataset.themePreference === "light" ||
  root.dataset.themePreference === "dark" ? root.dataset.themePreference : "system";

const applyTheme = () => {
  root.dataset.themePreference = preference;
  root.classList.toggle("pf-v6-theme-dark",
    preference === "dark" || (preference === "system" && systemTheme.matches));
  for (const choice of choices) {
    const selected = choice.dataset.theme === preference;
    choice.setAttribute("aria-pressed", String(selected));
    choice.classList.toggle("pf-m-selected", selected);
  }
};

applyTheme();
systemTheme.addEventListener("change", applyTheme);

if (picker) {
  for (const choice of choices) {
    choice.addEventListener("click", () => {
      const value = choice.dataset.theme;
      if (value !== "system" && value !== "light" && value !== "dark") return;
      preference = value;
      applyTheme();
      try {
        localStorage.setItem("bookex-theme", preference);
      } catch { /* The selected theme still works when persistence is unavailable. */ }
    });
  }
  picker.hidden = false;
}
