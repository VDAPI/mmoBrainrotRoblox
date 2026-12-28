// A link to a folded place (#chapter-3, #side-meadows, an older update) opens the folds around it.
export function revealTarget(): void {
  const reveal = () => {
    const target = location.hash.length > 1 ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null;
    if (!target) return;
    let fold: HTMLDetailsElement | null = target.closest("details") ?? target.querySelector<HTMLDetailsElement>(":scope > details");
    let opened = false;
    while (fold) {
      opened ||= !fold.open;
      fold.open = true;
      fold = fold.parentElement?.closest("details") ?? null;
    }
    if (opened) target.scrollIntoView();
  };
  addEventListener("hashchange", reveal);
  reveal();
}
