<script lang="ts">
  // Search page (/pl/szukaj/?q=&t=): Pagefind loaded on demand from /pagefind/pagefind.js; tabs by the `type`
  // filter with counts, rows with the match highlighted, "best match" item tooltip (desktop), empty states.
  // Without an index (npm run dev) it says how to get one.
  import { onMount } from "svelte";
  import ItemIcon from "../components/ItemIcon.svelte";
  import ItemTooltip from "../components/ItemTooltip.svelte";
  import { highlight, titleMatches } from "../lib/search";
  import type { PaletteEntry } from "../lib/palette";
  import type { TooltipData } from "../lib/item-model";

  interface Labels {
    placeholder: string;
    button: string;
    all: string;
    byName: string; // pages with the words in their name
    mentions: string; // pages that only mention them (folded)
    results: string; // "{count} dla „{q}”"
    noneTitle: string;
    noneText: string;
    noneTry: string;
    emptyTitle: string;
    emptyText: string;
    pending: string;
    devOnly: string;
    loading: string;
    best: string;
    bind: string;
    tabs: Record<string, string>;
    badges: Record<string, string>;
    plural: { one: string; few: string; many: string };
    examples: string[];
    links: { label: string; href: string }[]; // where to go when nothing was found
  }

  interface Props {
    lang: "pl" | "en";
    labels: Labels;
  }

  let { lang, labels }: Props = $props();

  const TYPES = ["item", "monster", "region", "quest", "skill", "guide"];
  const COLORS: Record<string, string> = {
    item: "var(--vw-gold-bright)",
    monster: "var(--vw-zone-red-text)",
    region: "var(--vw-zone-green)",
    quest: "var(--vw-accent-text)",
    skill: "var(--vw-exp)",
    guide: "var(--vw-accent-text)",
  };

  interface Row {
    url: string;
    title: string;
    type: string;
    meta: string;
    excerpt: string;
    pending: boolean;
    glyph?: string;
    color?: string;
    rarity?: string;
    tooltip?: TooltipData;
    pic?: string;
  }

  // the search tab a palette entry belongs to
  const TAB: Record<string, string> = { item: "item", monster: "monster", boss: "monster", map: "region", area: "region", cave: "region", quest: "quest", skill: "skill", class: "skill", guide: "guide", mechanic: "guide" };
  const SYMBOL: Record<string, string> = { item: "◆", monster: "☠", region: "⌂", quest: "!", skill: "✦", guide: "§" };
  let names: PaletteEntry[] = [];

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  let pagefind: any = null;
  let query = $state("");
  let tab = $state<string | null>(null);
  let rows = $state<Row[]>([]);
  let mentions = $state<Row[]>([]);
  let mentionCount = $state(0);
  let named = $state(false); // some page has the words in its name: the counts are of names
  let counts = $state<Record<string, number>>({});
  let total = $state(0);
  let status = $state<"idle" | "loading" | "ready" | "missing">("idle");
  let timer: ReturnType<typeof setTimeout> | undefined;

  function plural(n: number): string {
    if (lang === "en") return n === 1 ? labels.plural.one : labels.plural.many;
    if (n === 1) return labels.plural.one;
    const last = n % 10;
    const lastTwo = n % 100;
    return last >= 2 && last <= 4 && !(lastTwo >= 12 && lastTwo <= 14) ? labels.plural.few : labels.plural.many;
  }

  function syncUrl() {
    const url = new URL(location.href);
    if (query) url.searchParams.set("q", query);
    else url.searchParams.delete("q");
    if (tab) url.searchParams.set("t", tab);
    else url.searchParams.delete("t");
    history.replaceState(null, "", url);
  }

  async function run() {
    syncUrl();
    if (!pagefind || query.trim() === "") {
      rows = [];
      mentions = [];
      counts = {};
      total = 0;
      return;
    }
    const path = (url: string) => new URL(url, location.origin).pathname + (url.includes("?") ? new URL(url, location.origin).search : "");
    const byHref = new Map(names.filter((e) => e.h).map((e) => [path(e.h!), e]));
    const all = await pagefind.search(query);
    // totalFilters: counts of every type for the phrase (filters is empty without an active filter).
    const byName = titleMatches(names.filter((e) => e.h), query);
    named = byName.length > 0;
    const typeCounts: Record<string, number> = all?.totalFilters?.type ?? all?.filters?.type ?? {};
    const nameCounts: Record<string, number> = {};
    for (const e of byName) nameCounts[TAB[e.t] ?? "guide"] = (nameCounts[TAB[e.t] ?? "guide"] ?? 0) + 1;
    counts = named ? nameCounts : typeCounts;
    total = named ? byName.length : (all?.unfilteredResultCount ?? all?.results?.length ?? 0);
    if (tab && !counts[tab]) tab = null;
    const search = tab ? await pagefind.search(query, { filters: { type: tab } }) : all;
    const data = await Promise.all((search?.results ?? []).slice(0, 30).map((r: { data: () => Promise<unknown> }) => r.data()));
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const found = data.map((d: any): Row => {
      const meta = d.meta ?? {};
      let tooltip: TooltipData | undefined;
      if (meta.tooltip) {
        try {
          tooltip = JSON.parse(meta.tooltip) as TooltipData;
        } catch {
          tooltip = undefined;
        }
      }
      return {
        url: d.url,
        title: meta.title ?? "",
        type: (d.filters?.type?.[0] as string) ?? meta.type ?? "guide",
        meta: meta.line ?? "",
        excerpt: d.excerpt ?? "",
        pending: meta.pending === "1",
        glyph: meta.glyph,
        color: meta.color,
        rarity: meta.rarity,
        tooltip,
        pic: byHref.get(path(d.url))?.i,
      };
    });
    // the names (a whole word before a part of one); the pages that only mention the words are folded under them
    const have = new Map(found.map((r) => [path(r.url), r]));
    const list = byName.filter((e) => !tab || TAB[e.t] === tab);
    const top = list.slice(0, 40).map((e): Row => have.get(path(e.h!)) ?? { url: e.h!, title: e.n, type: TAB[e.t] ?? "guide", meta: e.m, excerpt: "", pending: false, rarity: e.r, pic: e.i });
    const inName = new Set(list.map((e) => path(e.h!)));
    const rest = found.filter((r) => !inName.has(path(r.url)));
    rows = named ? top : rest;
    mentions = named ? rest : [];
    mentionCount = named ? Math.max(rest.length, (search?.results?.length ?? 0) - list.filter((e) => have.has(path(e.h!))).length) : 0;
  }

  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(run, 150);
  }

  function pick(next: string | null) {
    tab = next;
    run();
  }

  onMount(async () => {
    const params = new URLSearchParams(location.search);
    query = params.get("q") ?? "";
    tab = params.get("t");
    status = "loading";
    try {
      names = (await (await fetch(`/${lang}/palette.json`)).json()) as PaletteEntry[];
    } catch {
      names = [];
    }
    try {
      const path = "/pagefind/pagefind.js";
      pagefind = await import(/* @vite-ignore */ path);
      await pagefind.options?.({ excerptLength: 18 });
      // Loads the filter index: without it the searches return no type counts.
      await pagefind.filters?.();
      status = "ready";
    } catch {
      status = "missing";
    }
    run();
  });

  const best = $derived(rows[0]?.tooltip ? rows[0] : undefined);
  const visibleTabs = $derived(TYPES.filter((type) => (counts[type] ?? 0) > 0));
</script>

{#snippet result(row: Row, excerpt: boolean)}
  <li class="row">
    {#if row.glyph}
      <ItemIcon glyph={row.glyph} color={row.color ?? "#C9CED6"} rarity={row.rarity ?? null} size={64} src={row.tooltip?.icon ?? null} />
    {:else if row.pic}
      <img class="pic" class:thing={row.type === "item"} src={row.pic} alt="" width="64" height="64" loading="lazy" decoding="async" />
    {:else}
      <span class="mark" style={`--c: ${COLORS[row.type] ?? "var(--vw-border)"}`} aria-hidden="true">{SYMBOL[row.type] ?? "§"}</span>
    {/if}
    <div class="body">
      <div class="top">
        <span class="badge" style={`--c: ${COLORS[row.type] ?? "var(--vw-text-muted)"}`}>{labels.badges[row.type] ?? row.type}</span>
        <span class="meta">{row.meta}</span>
      </div>
      {#if row.pending}
        <span class="name" style={row.rarity ? `color: var(--vw-r-${row.rarity}-text)` : undefined}>
          {#each highlight(row.title, query) as part, p (p)}{#if part.match}<mark>{part.text}</mark>{:else}{part.text}{/if}{/each}
        </span>
        <span class="pending">{labels.pending}</span>
      {:else}
        <a class="name" href={row.url} style={row.rarity ? `color: var(--vw-r-${row.rarity}-text)` : undefined}>
          {#each highlight(row.title, query) as part, p (p)}{#if part.match}<mark>{part.text}</mark>{:else}{part.text}{/if}{/each}
        </a>
      {/if}
      <!-- Pagefind excerpts are escaped text with <mark> tags. -->
      <!-- eslint-disable-next-line svelte/no-at-html-tags -->
      {#if excerpt || row.type === "guide"}<p class="excerpt" class:why={excerpt}>{@html row.excerpt}</p>{/if}
    </div>
  </li>
{/snippet}

{#snippet tryThese()}
  <div class="examples">
    {#each labels.examples as example (example)}
      <button type="button" class="vw-chip" onclick={() => { query = example; run(); }}>{example}</button>
    {/each}
  </div>
{/snippet}

<form class="field" role="search" onsubmit={(e) => { e.preventDefault(); run(); }}>
  <input
    type="search"
    name="q"
    bind:value={query}
    oninput={schedule}
    placeholder={labels.placeholder}
    aria-label={labels.placeholder}
    autocomplete="off"
  />
  <button class="vw-btn vw-btn--primary go" type="submit">{labels.button}</button>
</form>

{#if status === "missing"}
  <p class="note">{labels.devOnly}</p>
{/if}

{#if query.trim() !== "" && status === "ready" && total > 0}
  <div class="tabs" role="tablist">
    <button role="tab" type="button" aria-selected={tab === null} onclick={() => pick(null)}>
      {labels.all} <span class="count">{total}</span>
    </button>
    {#each visibleTabs as type (type)}
      <button role="tab" type="button" aria-selected={tab === type} onclick={() => pick(type)}>
        {labels.tabs[type]} <span class="count">{counts[type]}</span>
      </button>
    {/each}
  </div>
{/if}

<div class="layout" class:wide={!best}>
  <div class="results">
    {#if query.trim() === ""}
      <div class="vw-empty">
        <span class="vw-empty__mark" aria-hidden="true"></span>
        <p class="title">{labels.emptyTitle}</p>
        <p>{labels.emptyText}</p>
        {@render tryThese()}
      </div>
    {:else if status === "ready" && rows.length === 0}
      <div class="vw-empty">
        <span class="vw-empty__mark" aria-hidden="true"></span>
        <p class="title">{labels.noneTitle.replace("{q}", query)}</p>
        <p>{labels.noneText}</p>
        <div class="examples">
          {#each labels.links as link (link.href)}<a class="vw-btn vw-btn--ghost" href={link.href}>{link.label}</a>{/each}
        </div>
        <p>{labels.noneTry}</p>
        {@render tryThese()}
      </div>
    {:else if status === "loading"}
      <p class="summary">{labels.loading}</p>
    {:else}
      <p class="summary" aria-live="polite">
        {(named ? labels.byName : labels.results).replace("{count}", `${tab ? (counts[tab] ?? 0) : total} ${plural(tab ? (counts[tab] ?? 0) : total)}`).replace("{q}", query)}
      </p>
      <ol class="list">
        {#each rows as row (row.url)}
          {@render result(row, !named)}
        {/each}
      </ol>
      {#if mentions.length > 0}
        <details class="mentions">
          <summary>{labels.mentions.replace("{q}", query).replace("{n}", String(mentionCount))}</summary>
          <ol class="list">
            {#each mentions as row (row.url)}
              {@render result(row, true)}
            {/each}
          </ol>
        </details>
      {/if}
    {/if}
  </div>
  {#if best?.tooltip}
    <aside class="best">
      <p class="vw-label">{labels.best}</p>
      <ItemTooltip data={best.tooltip} href={best.pending ? null : best.url} labels={{ bind: labels.bind }} />
    </aside>
  {/if}
</div>

<style>
  .field { display: flex; height: 66px; border: 1px solid var(--vw-gold-dark); background: var(--vw-bg); box-shadow: var(--vw-well); }
  .field input { flex: 1; min-width: 0; padding: 0 22px; background: none; border: 0; outline: none; color: var(--vw-text); font: 500 22px/1 var(--vw-font-ui); }
  .field:focus-within { box-shadow: var(--vw-well), var(--vw-focus); }
  .go { height: 100%; min-width: 120px; font-size: 16px; letter-spacing: .14em; }
  .note { color: var(--vw-text-muted); }
  .tabs { display: flex; gap: 8px; margin: 28px 0 0; border-bottom: 1px solid var(--vw-border); overflow-x: auto; }
  .tabs button { display: inline-flex; align-items: center; gap: 8px; min-height: var(--vw-touch); padding: 0 16px; background: none; border: 0; border-bottom: 2px solid transparent; color: var(--vw-text-muted); font: 700 17px/1 var(--vw-font-ui); cursor: pointer; white-space: nowrap; }
  .tabs button[aria-selected="true"] { color: var(--vw-text); font-weight: 800; border-bottom-color: var(--vw-gold-bright); }
  .count { padding: 2px 5px; font-size: 12px; background: var(--vw-panel-raised); color: var(--vw-text-muted); }
  .tabs button[aria-selected="true"] .count { background: var(--vw-gold-bright); color: var(--vw-text-on-gold); }
  /* S44: results load after the page; the reserved height keeps the footer from jumping (CLS) */
  .layout { display: grid; grid-template-columns: 1fr 380px; gap: 48px; margin-top: 24px; min-height: calc(100vh - 230px); }
  .layout.wide { grid-template-columns: minmax(0, 1fr); }
  .summary { margin: 0 0 8px; font-size: 15px; color: var(--vw-text-muted); }
  .list { list-style: none; margin: 0; padding: 0; }
  .row { display: flex; align-items: center; gap: 16px; padding: 14px 0; border-bottom: 1px solid var(--vw-border-subtle); }
  .mark { display: inline-flex; align-items: center; justify-content: center; width: 64px; height: 64px; flex-shrink: 0; border: 1px solid var(--c); color: var(--c); background: #14161B; font-size: 24px; }
  .pic { width: 64px; height: 64px; flex-shrink: 0; object-fit: cover; border: 1px solid var(--vw-border); background: #14161B; }
  .pic:not(.thing) { background: radial-gradient(circle at 50% 45%, #8a95a6 0, #4b5463 55%, #20242c 100%); }
  .pic.thing { object-fit: contain; }
  .body { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .top { display: flex; align-items: center; gap: 10px; }
  .badge { padding: 2px 6px; border: 1px solid var(--c); color: var(--c); font: 800 12px/1.2 var(--vw-font-ui); letter-spacing: .14em; text-transform: uppercase; }
  .meta { font-size: 15px; color: var(--vw-text-muted); }
  .name { display: inline-block; min-height: 24px; font: 800 22px/1.2 var(--vw-font-ui); color: var(--vw-text); }
  .pending { font-size: 13px; color: var(--vw-text-muted); }
  .excerpt { margin: 0; font-size: 16px; color: var(--vw-text-soft); }
  /* S44: highlighted text in the body colour (a rarity colour on the gold tint fell under AA) */
  mark, .excerpt :global(mark) { background: rgba(232, 194, 90, .22); color: var(--vw-text); box-shadow: inset 0 -2px 0 var(--vw-gold-bright); }
  .mentions { margin-top: 20px; }
  .mentions summary { cursor: pointer; min-height: 44px; display: flex; align-items: center; gap: 8px; list-style: none; font-weight: 800; color: var(--vw-gold); }
  .mentions summary::-webkit-details-marker { display: none; }
  .mentions summary::before { content: "▸"; }
  .mentions[open] summary::before { content: "▾"; }
  .vw-empty .title { margin: 0; font: 400 var(--vw-fs-h2)/var(--vw-lh-h2) var(--vw-font-display); color: var(--vw-gold-bright); }
  .vw-empty p { margin: 0; }
  .examples { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; }
  .best .vw-label { margin: 0 0 12px; }
  @media (max-width: 1023px) {
    .layout { grid-template-columns: 1fr; }
    .best { display: none; }
  }
  @media (max-width: 767px) {
    .field { height: 52px; }
    .field input { font-size: 18px; padding: 0 16px; }
    .go { display: none; }
    .tabs { border-bottom: 0; margin-top: 16px; }
    .tabs button { min-height: 40px; border: 1px solid var(--vw-border); background: var(--vw-panel); font-size: 15px; }
    .tabs button[aria-selected="true"] { background: var(--vw-gold-bright); color: var(--vw-text-on-gold); border-color: var(--vw-gold-bright); }
    .row { padding: 14px 0; gap: 12px; }
    .row :global(.vw-item-icon), .mark, .pic { width: 48px !important; height: 48px !important; }
    .top { flex-wrap: wrap; gap: 2px 8px; }
    .badge { border: 0; padding: 0; font-size: 11px; }
    .meta { font-size: 14px; }
    .name { font-size: 18px; }
    .excerpt:not(.why) { display: none; }
    .excerpt { font-size: 14px; }
  }
</style>
