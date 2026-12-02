const accountDropdown = document.querySelector<HTMLDetailsElement>("#account-dropdown");
const accountToggle = document.querySelector<HTMLElement>("#account-toggle");

if (accountDropdown && accountToggle) {
  accountDropdown.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && accountDropdown.open) {
      event.preventDefault();
      accountToggle.focus();
      accountDropdown.open = false;
    }
  });

  document.addEventListener("click", (event) => {
    if (event.target instanceof Node && !accountDropdown.contains(event.target)) {
      accountDropdown.open = false;
    }
  });

  accountDropdown.addEventListener("focusout", (event) => {
    if (event.relatedTarget instanceof Node && !accountDropdown.contains(event.relatedTarget)) {
      accountDropdown.open = false;
    }
  });
}
