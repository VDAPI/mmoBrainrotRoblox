// Long lists of a region on a phone: only the first `data-fold` entries until the button under them is pressed. A wider
// screen shows everything, and so does the page without JS. A place picked on the map opens the list it is in.
const phone = matchMedia("(max-width: 767px)");

for (const list of document.querySelectorAll<HTMLElement>("[data-fold]")) {
  const entries = [...(list.querySelector("tbody") ?? list).children] as HTMLElement[];
  const rest = entries.slice(Number(list.dataset.fold));
  if (rest.length < 2) continue; // a button in place of one entry saves nothing
  const button = document.createElement("button");
  button.type = "button";
  button.className = "vw-btn fold-more";
  button.textContent = list.dataset.label ?? "";
  // the rest of a long quest list is a <details> of its own: one button opens both
  const more = list.nextElementSibling instanceof HTMLDetailsElement ? list.nextElementSibling : null;
  list.after(button);
  let open = false;
  const show = () => {
    const folded = phone.matches && !open;
    for (const entry of rest) entry.hidden = folded;
    button.hidden = !folded;
    if (more) more.hidden = folded;
  };
  button.addEventListener("click", () => {
    open = true;
    if (more) more.open = true;
    show();
    (rest[0].querySelector<HTMLElement>("a") ?? rest[0]).focus();
  });
  new MutationObserver(() => {
    if (!open && rest.some((entry) => entry.classList.contains("is-sel"))) {
      open = true;
      show();
    }
  }).observe(list, { subtree: true, attributes: true, attributeFilter: ["class"] });
  phone.addEventListener("change", show);
  show();
}
