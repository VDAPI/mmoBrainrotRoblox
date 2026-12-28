<script lang="ts">
  // Item page, right column (S40): rarity and element switches, stats by upgrade level (+0..+9 radio buttons, table
  // with chance, failure result and attempt cost) and the bonus pool of the chosen rarity (ranges and chances from
  // the export) or the fixed bonuses. State shared with ItemTooltipLive (itemState, URL ?r=&up=&el=).
  // S68: the type's trait (line for the chosen rarity and upgrade, PvP and cap), the pool of the chosen class (x3 lines,
  // family / class markers with their variants) and the mythic pool.
  import ItemIcon from "../components/ItemIcon.svelte";
  import { formatChance, formatNumber } from "../lib/format";
  import { bonusText, statValue, type ItemDetail, type Lang, type StatRow } from "../lib/item-model";
  import { itemState, startItemState, type ItemState } from "../lib/itemState";

  type L = Record<
    | "rarity" | "element" | "stats" | "level" | "chance" | "onFail" | "cost" | "base" | "noRisk" | "dropTo" | "protected"
    | "scroll" | "calc" | "pool" | "poolText" | "poolLegendary" | "poolLegendaryText" | "bonus" | "fixed" | "levels"
    | "dmg" | "mdmg" | "caption" | "trait" | "poolMythic" | "poolMythicText" | "poolForClass"
    | "poolBoost" | "variantFamily" | "variantClass",
    string
  >;

  interface Props {
    detail: ItemDetail;
    lang: Lang;
    initial: ItemState;
    labels: L;
    calcHref: string | null;
    scrollHref: string | null;
  }

  let { detail, lang, initial, labels, calcHref, scrollHref }: Props = $props();
  let state = $state<ItemState>(initial);
  $effect(() => {
    startItemState(initial, { rarities: detail.rarities.map((r) => r.key), elements: (detail.elements ?? []).map((e) => e.id) });
    return itemState.subscribe((s) => (state = s));
  });

  const fill = (text: string, args: Record<string, string | number>) => text.replace(/\{(\w+)\}/g, (w, k: string) => (k in args ? String(args[k]) : w));
  const set = (patch: Partial<ItemState>) => itemState.update((s) => ({ ...s, ...patch }));

  // Up to two stat columns that change with the upgrade level (weapon damage; armor and health; ...).
  const columns = $derived(
    (detail.stats[state.rarity] ?? []).filter((r: StatRow) => r.key !== "speed" && r.values.length > 1 && r.values.some((v) => v > 0)).slice(0, 2),
  );
  const colLabel = (r: StatRow) => (r.key === "dmg" ? labels.dmg : r.key === "mdmg" ? labels.mdmg : (r.label?.[lang] ?? r.key));
  const costs = $derived(detail.upgrade?.costs[state.rarity] ?? []);
  const rarity = $derived(detail.rarities.find((r) => r.key === state.rarity));
  const range = (b: { range: Record<string, [number, number]> }) => b.range[state.rarity];
  // S68: pool of the chosen class (local state, not in the URL).
  let cls = $state<string>(detail.poolClasses[0]?.id ?? "");
  const pool = $derived(detail.pool?.[cls] ?? []);
  // S134g: the skill effects the class can roll (Legendary 1, Mythic 1 + 1) instead of the legendary / mythic lines
  const legendaryPool = $derived(detail.effectPool?.[cls]?.legendary ?? []);
  const mythicPool = $derived(detail.effectPool?.[cls]?.mythic ?? []);
  const classIndex = $derived(detail.poolClasses.findIndex((c) => c.id === cls));
  const traitLine = $derived(detail.trait?.line[state.rarity]?.[state.up]);

  // S134g: the skill effects a named item always has (with the class when it fits several)
  const effects = $derived(detail.fixedEffects ?? []);
  const manyClasses = $derived(new Set(effects.map((e) => e.className[lang])).size > 1);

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

<div class="view">
  {#if detail.rarities.length > 1}
    <div class="switch" role="radiogroup" aria-label={labels.rarity}>
      <span class="vw-label">{labels.rarity}</span>
      {#each detail.rarities as r (r.key)}
        <button
          type="button"
          role="radio"
          class="vw-chip rchip"
          style={`--rc: var(--vw-r-${r.key}); --rt: var(--vw-r-${r.key}-text)`}
          aria-checked={r.key === state.rarity}
          tabindex={r.key === state.rarity ? 0 : -1}
          onclick={() => set({ rarity: r.key })}
          onkeydown={(e) => keyNav(e, detail.rarities.length, rarityIndex, (n) => set({ rarity: detail.rarities[n].key }))}
        >{r.name[lang]}</button>
      {/each}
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

  {#if detail.upgrade && detail.equipment}
    <section>
      <h2 class="vw-section-title vw-h2">{labels.stats}</h2>
      <div class="ups" role="radiogroup" aria-label={labels.levels}>
        {#each Array.from({ length: 10 }, (_, i) => i) as up (up)}
          <button
            type="button"
            role="radio"
            class="up"
            aria-checked={up === state.up}
            tabindex={up === state.up ? 0 : -1}
            onclick={() => set({ up })}
            onkeydown={(e) => keyNav(e, 10, state.up, (n) => set({ up: n }))}
          >+{up}</button>
        {/each}
      </div>
      <table class="vw-table uptable" style={`--n: ${columns.length}`}>
        <caption class="vw-sr">{labels.caption}</caption>
        <thead>
          <tr>
            <th scope="col">{labels.level}</th>
            {#each columns as c (c.key)}<th scope="col">{colLabel(c)}</th>{/each}
            <th scope="col">{labels.chance}</th>
            <th scope="col" class="fail">{labels.onFail}</th>
            <th scope="col" class="cost">{labels.cost}</th>
          </tr>
        </thead>
        <tbody>
          {#each Array.from({ length: 10 }, (_, i) => i) as up (up)}
            {@const step = up > 0 ? detail.upgrade.steps[up - 1] : null}
            {@const cost = up > 0 ? costs[up - 1] : null}
            <tr aria-selected={up === state.up} onclick={() => set({ up })}>
              <td class="lv">+{up}</td>
              {#each columns as c (c.key)}<td class="num">{statValue(c, up, lang)}</td>{/each}
              <td class={step ? (step.chance >= 0.8 ? "good" : step.chance >= 0.5 ? "mid" : "bad") : "muted"}>{step ? formatChance(step.chance, lang) : "—"}</td>
              <td class={`fail ${step ? (step.failTo === undefined ? "good" : "mid") : "muted"}`}>
                {#if !step}{labels.base}{:else if step.failTo === undefined}{labels.noRisk}{:else}{fill(labels.dropTo, { n: step.failTo })}{/if}
              </td>
              <td class="cost">
                {#if cost}
                  <span class="gold">{formatNumber(cost.gold, lang)}</span>
                  {#each cost.materials as m (m.id)}
                    {@const ref = detail.materials[m.id]}
                    <span class="mat" title={ref?.name[lang]}><ItemIcon glyph={ref?.glyph ?? "◆"} color={ref?.color ?? "#999"} rarity={ref?.rarity} size={22} src={ref?.icon} alt={ref?.name[lang]} />×{m.n}</span>
                  {/each}
                {:else}—{/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
      <p class="note">
        {#if scrollHref}<a href={scrollHref}>{labels.scroll}</a>{:else}{labels.scroll}{/if} — {labels.protected}
      </p>
      {#if calcHref}<p><a class="calc" href={`${calcHref}?item=${detail.id}&r=${state.rarity}${state.element ? `&el=${state.element}` : ""}&from=0&to=${state.up || 9}`}>{labels.calc}</a></p>{/if}
    </section>
  {/if}

  {#if detail.trait && traitLine}
    <section class="trait">
      <h2 class="vw-section-title vw-h2">{labels.trait}: {detail.trait.name[lang]}</h2>
      <p class="lead">{detail.trait.info[state.rarity]?.[state.up]?.[lang]}</p>
      <div class="trait__meta">
        <p>{detail.trait.pvp[lang]}</p>
        {#if detail.trait.cap}<p>{detail.trait.cap[lang]}</p>{/if}
      </div>
    </section>
  {/if}

  {#if detail.fixed}
    <section>
      <h2 class="vw-section-title vw-h2">{labels.fixed}</h2>
      <ul class="fixed">
        {#each detail.fixed as b, i (i)}<li class:legendary={b.tier === "legendary"} class:mythic={b.tier === "mythic"}>{b.text[lang]}</li>{/each}
        {#each effects as e (e.id)}<li class:legendary={e.tier === "legendary"} class:mythic={e.tier === "mythic"}>{manyClasses ? `${e.className[lang]}: ` : ""}{e.name[lang]}: {e.line[lang]}</li>{/each}
      </ul>
    </section>
  {:else if detail.pool && rarity}
    <section>
      <h2 class="vw-section-title vw-h2">{labels.pool}</h2>
      {#if detail.poolClasses.length > 1}
        <div class="switch" role="radiogroup" aria-label={labels.poolForClass}>
          <span class="vw-label">{labels.poolForClass}</span>
          {#each detail.poolClasses as c (c.id)}
            <button
              type="button"
              role="radio"
              class="vw-chip cchip"
              aria-checked={c.id === cls}
              tabindex={c.id === cls ? 0 : -1}
              onclick={() => (cls = c.id)}
              onkeydown={(e) => keyNav(e, detail.poolClasses.length, Math.max(0, classIndex), (n) => (cls = detail.poolClasses[n].id))}
            >{c.name[lang]}</button>
          {/each}
        </div>
      {/if}
      {#if rarity.bonusMax > 0}
        <p class="lead">{fill(labels.poolText, { n: rarity.bonusMin === rarity.bonusMax ? rarity.bonusMin : `${rarity.bonusMin}–${rarity.bonusMax}` })}{rarity.legendaryEffects > 0 ? ` ${fill(labels.poolLegendaryText, { n: rarity.legendaryEffects })}` : ""}{rarity.mythicEffects > 0 ? ` ${fill(labels.poolMythicText, { n: rarity.mythicEffects })}` : ""}</p>
      {:else}
        <p class="lead muted">{fill(labels.poolText, { n: 0 })}</p>
      {/if}
      <table class="vw-table pool">
        <caption class="vw-sr">{labels.pool}</caption>
        <thead><tr><th scope="col">{labels.bonus}</th><th scope="col" class="r">{labels.chance}</th></tr></thead>
        <tbody>
          {#each pool.filter((b) => range(b) && (rarity.bonusMax === 0 || b.chance[state.rarity] > 0)) as b (b.id)}
            <tr>
              <td class="bonus">
                {bonusText(b.name[lang], range(b), lang, b.decimals)}
                {#if b.boost}<span class="boost">{labels.poolBoost}</span>{/if}
                {#if b.variants}
                  <details class="variants">
                    <summary>{b.over === "family" ? labels.variantFamily : labels.variantClass}</summary>
                    <ul>{#each b.variants as v, i (i)}<li>{v[lang]}</li>{/each}</ul>
                  </details>
                {/if}
              </td>
              <td class="r">{b.chance[state.rarity] ? formatChance(b.chance[state.rarity], lang) : "—"}</td>
            </tr>
          {/each}
        </tbody>
      </table>
      {#if legendaryPool.length > 0 && rarity.legendaryEffects > 0}
        <details class="legpool">
          <summary><span class="legname leg">{labels.poolLegendary}</span> <small>{legendaryPool.length}</small></summary>
          <table class="vw-table pool">
            <caption class="vw-sr">{labels.poolLegendary}</caption>
            <tbody>
              {#each legendaryPool as e (e.id)}
                <tr><td class="bonus leg"><b>{e.name[lang]}</b>: {e.line[lang]}</td></tr>
              {/each}
            </tbody>
          </table>
        </details>
      {/if}
      {#if mythicPool.length > 0 && rarity.mythicEffects > 0}
        <details class="legpool">
          <summary><span class="legname myth">{labels.poolMythic}</span> <small>{mythicPool.length}</small></summary>
          <table class="vw-table pool">
            <caption class="vw-sr">{labels.poolMythic}</caption>
            <tbody>
              {#each mythicPool as e (e.id)}
                <tr><td class="bonus myth"><b>{e.name[lang]}</b>: {e.line[lang]}</td></tr>
              {/each}
            </tbody>
          </table>
        </details>
      {/if}
    </section>
  {/if}
</div>

<style>
  .view { display: flex; flex-direction: column; gap: 28px; }
  section { display: flex; flex-direction: column; gap: 14px; }
  section h2 { margin: 0; }
  .switch { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .switch .vw-label { margin-right: 6px; }
  .rchip, .echip { min-height: 44px; color: var(--rt); border-color: color-mix(in srgb, var(--rc) 45%, var(--vw-border)); }
  .rchip[aria-checked="true"], .echip[aria-checked="true"] { background: color-mix(in srgb, var(--rc) 20%, var(--vw-panel)); border-color: var(--rc); color: var(--rt); font-weight: 800; }
  /* S44: the tinted chip of a light colour is too pale for coloured text: dark text in the light theme */
  :global([data-theme="light"]) .rchip[aria-checked="true"] { color: var(--vw-text); }
  .ups { display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); gap: 6px; }
  .up { height: 48px; background: var(--vw-panel); border: 1px solid var(--vw-border); color: var(--vw-text-soft); font: 800 16px/1 var(--vw-font-ui); cursor: pointer; }
  .up:hover { border-color: var(--vw-gold-dark); color: var(--vw-text); }
  .up[aria-checked="true"] { background: linear-gradient(180deg, var(--vw-gold-bright), var(--vw-gold)); border-color: var(--vw-gold-bright); color: var(--vw-text-on-gold); }
  .uptable td { height: 42px; }
  .lv { font-weight: 800; }
  .num { font-weight: 800; font-variant-numeric: tabular-nums; }
  .good { color: var(--vw-success); } .mid { color: var(--vw-warning); } .bad { color: var(--vw-danger-text); }
  .muted { color: var(--vw-text-muted); }
  .cost { white-space: nowrap; }
  .gold { color: var(--vw-gold-bright); font-weight: 800; margin-right: 8px; }
  .mat { display: inline-flex; align-items: center; gap: 3px; margin-right: 8px; font-size: 14px; font-weight: 700; }
  .note { margin: 0; font-size: 15px; color: var(--vw-text-muted); }
  .calc { font-weight: 800; }
  .lead { margin: 0; color: var(--vw-text-soft); }
  .bonus { color: var(--vw-info); font-weight: 700; }
  .bonus.leg { color: var(--vw-r-legendary-text); }
  .bonus.myth { color: var(--vw-r-mythic-text); }
  .boost { display: inline-block; white-space: nowrap; margin-left: 6px; padding: 0 6px; border: 1px solid var(--vw-gold-dark); color: var(--vw-gold-bright); font-size: 13px; font-weight: 800; }
  .variants { margin-top: 4px; font-weight: 500; color: var(--vw-text-soft); font-size: 14px; }
  .variants summary { cursor: pointer; }
  .variants ul { margin: 4px 0 0; padding-left: 18px; }
  .cchip { min-height: 44px; }
  .cchip[aria-checked="true"] { background: color-mix(in srgb, var(--vw-gold) 20%, var(--vw-panel)); border-color: var(--vw-gold); font-weight: 800; }
  .trait__meta { margin: 0; display: flex; flex-direction: column; gap: 4px; font-size: 15px; color: var(--vw-text-muted); }
  .trait__meta p { margin: 0; }
  .r { text-align: right; font-weight: 800; }
  .legpool { border: 1px solid var(--vw-border); background: var(--vw-panel); }
  .legpool summary { cursor: pointer; min-height: 48px; display: flex; align-items: center; gap: 10px; padding: 0 14px; font-weight: 800; }
  .legpool summary::before { content: "▸"; color: var(--vw-gold); }
  .legpool[open] summary::before { content: "▾"; }
  .legpool summary small { color: var(--vw-text-muted); font-weight: 500; }
  .legname.leg { color: var(--vw-r-legendary-text); }
  .legname.myth { color: var(--vw-r-mythic-text); }
  .fixed { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; color: var(--vw-info); font-weight: 700; font-size: 17px; }
  .fixed li::before { content: "◆ "; }
  .fixed li.legendary { color: var(--vw-r-legendary-text); }
  .fixed li.mythic { color: var(--vw-r-mythic-text); }
  .pool td { padding-top: 8px; padding-bottom: 8px; height: auto; }
  @media (max-width: 767px) {
    .pool td { padding: 0; }
    .pool tr { grid-template-columns: minmax(0, 1fr) auto; }
    .ups { grid-template-columns: repeat(5, minmax(0, 1fr)); }
    /* two lines per level: the numbers, then what a failure does and what an attempt costs */
    .uptable, .uptable thead, .uptable tbody { display: block; }
    .uptable tr { display: grid; grid-template-columns: 66px repeat(var(--n), minmax(0, 1fr)) 58px; gap: 4px 8px; align-items: center; min-height: 0; margin: 0; padding: 9px 12px; border-width: 0 0 1px; }
    .uptable tr > :first-child { grid-column: auto !important; }
    .uptable td, .uptable th { display: block; padding: 0; height: auto; border: 0; }
    .uptable th { white-space: normal; line-height: 1.2; letter-spacing: .06em; font-size: 12px; }
    .uptable th.cost, .uptable th.fail { display: none; }
    .uptable tr > td.fail { grid-column: 1 / span 2; font-size: 14px; }
    .uptable tr > td.cost { grid-column: 3 / -1; justify-self: end; font-size: 14px; }
    .uptable th:nth-last-child(3), .uptable td:nth-last-child(3) { text-align: right; }
    .uptable .mat { margin: 0 0 0 6px; }
    .uptable .gold { margin: 0; }
    .uptable tbody tr:first-child { grid-template-rows: auto; }
    .uptable tbody tr:first-child .cost { display: none; }
  }
</style>
