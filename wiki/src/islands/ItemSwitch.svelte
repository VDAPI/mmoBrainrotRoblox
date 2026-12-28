<script lang="ts">
  // Item page: the rarity and element switches. State shared with ItemTooltipLive and ItemUpgradeView (itemState); an
  // island of its own, so that the phone layout can put it above the item card it changes.
  import type { ItemDetail, Lang } from "../lib/item-model";
  import { itemState, startItemState, type ItemState } from "../lib/itemState";

  interface Props {
    detail: ItemDetail;
    lang: Lang;
    initial: ItemState;
    /** rarities nobody can get at this level */
    missing: string[];
    labels: Record<"rarity" | "element" | "missing", string>;
  }

  let { detail, lang, initial, missing, labels }: Props = $props();
  let state = $state<ItemState>(initial);
  $effect(() => {
    startItemState(initial, { rarities: detail.rarities.map((r) => r.key), elements: (detail.elements ?? []).map((e) => e.id) });
    return itemState.subscribe((s) => (state = s));
  });
  const set = (patch: Partial<ItemState>) => itemState.update((s) => ({ ...s, ...patch }));

  function keyNav(event: KeyboardEvent, count: number, current: number, pick: (i: number) => void) {
    const delta = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (delta === undefined) return;
    event.preventDefault();
    const next = (current + delta + count) % count;
    pick(next);
    const group = (event.currentTarget as HTMLElement).closest("[role=radiogroup]");
    group?.querySelectorAll<HTMLElement>("[role=radio]")[next]?.focus();
  }
  const rarityIndex = $derived(detail.rarities.findIndex((r) => r.key === state.rarity));
  const elementIndex = $derived((detail.elements ?? []).findIndex((e) => e.id === state.element));
</script>

<div class="switches">
  {#if detail.rarities.length > 1}
    <div class="switch" role="radiogroup" aria-label={labels.rarity}>
      <span class="vw-label">{labels.rarity}</span>
      {#each detail.rarities as r (r.key)}
        <button
          type="button"
          role="radio"
          class="vw-chip rchip"
          class:is-missing={missing.includes(r.key)}
          title={missing.includes(r.key) ? labels.missing : undefined}
          style={`--rc: var(--vw-r-${r.key}); --rt: var(--vw-r-${r.key}-text)`}
          aria-checked={r.key === state.rarity}
          tabindex={r.key === state.rarity ? 0 : -1}
          onclick={() => set({ rarity: r.key })}
          onkeydown={(e) => keyNav(e, detail.rarities.length, rarityIndex, (n) => set({ rarity: detail.rarities[n].key }))}
        >{r.name[lang]}</button>
      {/each}
      {#if missing.includes(state.rarity)}<span class="missing">{labels.missing}</span>{/if}
    </div>
  {/if}
  {#if detail.elements}
    <div class="switch" role="radiogroup" aria-label={labels.element}>
      <span class="vw-label">{labels.element}</span>
      {#each detail.elements as el, i (el.id)}
        <button
          type="button"
          role="radio"
          class="vw-chip echip"
          style={`--rc: var(--vw-el-${el.id}); --rt: var(--vw-el-${el.id})`}
          aria-checked={el.id === state.element}
          tabindex={el.id === state.element || (state.element === null && i === 0) ? 0 : -1}
          onclick={() => set({ element: el.id })}
          onkeydown={(e) => keyNav(e, detail.elements!.length, Math.max(0, elementIndex), (n) => set({ element: detail.elements![n].id }))}
        >{el.name[lang]}</button>
      {/each}
    </div>
  {/if}
</div>

<style>
  .switches { display: flex; flex-direction: column; gap: 14px; }
  .switch { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .switch .vw-label { margin-right: 6px; }
  .rchip, .echip { min-height: 44px; color: var(--rt); border-color: color-mix(in srgb, var(--rc) 45%, var(--vw-border)); }
  .rchip[aria-checked="true"], .echip[aria-checked="true"] { background: color-mix(in srgb, var(--rc) 20%, var(--vw-panel)); border-color: var(--rc); color: var(--rt); font-weight: 800; }
  .rchip.is-missing { border-style: dashed; color: var(--vw-text-muted); }
  .missing { font-size: 14px; font-weight: 700; color: var(--vw-warning); }
  /* S44: the tinted chip of a light colour is too pale for coloured text: dark text in the light theme */
  :global([data-theme="light"]) .rchip[aria-checked="true"] { color: var(--vw-text); }
  @media (max-width: 767px) { .switch { gap: 6px; } .switch .vw-label { flex-basis: 100%; } .switch .vw-chip { padding-left: 10px; padding-right: 10px; } }
</style>
