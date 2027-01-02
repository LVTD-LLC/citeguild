export function initSiteColumns() {
  const menu = document.querySelector("[data-site-columns]");
  if (!menu) return;

  menu.hidden = false;
  for (const input of menu.querySelectorAll("input")) {
    const key = "citeguild.sites." + input.value;
    const cells = document.querySelectorAll(
      `[data-sites] [data-column="${input.value}"]`,
    );
    const update = () => {
      for (const cell of cells) cell.hidden = !input.checked;
    };

    try {
      input.checked = localStorage.getItem(key) !== "hidden";
    } catch {
      // Storage is optional in private browsing.
    }
    update();
    input.addEventListener("change", () => {
      update();
      try {
        localStorage.setItem(key, input.checked ? "visible" : "hidden");
      } catch {
        // Keep the current view usable even if writes are blocked.
      }
    });
  }
}
