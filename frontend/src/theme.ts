type ThemePreference = "system" | "light" | "dark";

const root = document.documentElement;
const picker = document.querySelector<HTMLElement>(".theme-picker");
const toggle = document.querySelector<HTMLButtonElement>("#theme-toggle");
const panel = document.querySelector<HTMLElement>("#theme-panel");
const choices = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-theme]"));
const icons = Array.from(document.querySelectorAll<HTMLElement>("[data-theme-icon]"));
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
  for (const icon of icons) icon.hidden = icon.dataset.themeIcon !== preference;
  const label = `Theme settings: ${preference}`;
  toggle?.setAttribute("aria-label", label);
  toggle?.setAttribute("title", label);
};

applyTheme();
systemTheme.addEventListener("change", applyTheme);

if (picker && toggle && panel) {
  const setExpanded = (expanded: boolean) => {
    toggle.setAttribute("aria-expanded", String(expanded));
    toggle.classList.toggle("pf-m-expanded", expanded);
    panel.hidden = !expanded;
  };
  toggle.addEventListener("click", () => {
    setExpanded(panel.hidden !== false);
  });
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
  picker.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) {
      event.preventDefault();
      toggle.focus();
      setExpanded(false);
    }
  });
  document.addEventListener("click", (event) => {
    if (event.target instanceof Node && !picker.contains(event.target)) setExpanded(false);
  });
  picker.addEventListener("focusout", (event) => {
    if (!(event.relatedTarget instanceof Node) || !picker.contains(event.relatedTarget)) setExpanded(false);
  });
  picker.hidden = false;
}
