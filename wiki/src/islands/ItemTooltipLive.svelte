<script lang="ts">
  // Item page, left column (S40): the beam of light in the rarity colour with the model of the
  // weapon as it looks in the hand (common, or mythic with its ornament; other items: the 128 px icon), the item tooltip for
  // the chosen rarity / upgrade / element and the technical frame. State shared with ItemUpgradeView (itemState).
  import ItemIcon from "../components/ItemIcon.svelte";
  import ItemTooltip from "../components/ItemTooltip.svelte";
  import { formatNumber } from "../lib/format";
  import { buildTooltip, type ItemDetail, type Lang, type TooltipLabels } from "../lib/item-model";
  import { itemState, startItemState, type ItemState } from "../lib/itemState";

  interface Props {
    detail: ItemDetail;
    lang: Lang;
    initial: ItemState;
    tooltip: TooltipLabels;
    labels: Record<"bind" | "id" | "binding" | "bindYes" | "bindNo" | "bonuses" | "effects" | "bonusesFixed" | "random" | "value" | "shop" | "ilvl" | "noSell" | "modelCommon" | "modelMythic", string>;
    pics: { common: string; mythic: string | null } | null;
    shopPrice: number | null;
  }

  let { detail, lang, initial, tooltip, labels, shopPrice, pics }: Props = $props();

  let state = $state<ItemState>(initial);
  $effect(() => {
    startItemState(initial, { rarities: detail.rarities.map((r) => r.key), elements: (detail.elements ?? []).map((e) => e.id) });
    return itemState.subscribe((s) => {
      state = s;
      document.querySelector<HTMLElement>("[data-item-page]")?.style.setProperty("--c", `var(--vw-r-${s.rarity})`);
      document.querySelector<HTMLElement>("[data-item-page]")?.style.setProperty("--ct", `var(--vw-r-${s.rarity}-text)`);
      // the static parts of the page that depend on the rarity: its badge, recipe and dismantling
      for (const e of document.querySelectorAll<HTMLElement>("[data-item-page] [data-for-rarity]")) e.hidden = e.dataset.forRarity !== s.rarity;
    });
  });

  const data = $derived(buildTooltip(detail, { rarity: state.rarity, upgrade: state.up, lang, element: state.element ?? undefined }, tooltip));
  const rarity = $derived(detail.rarities.find((r) => r.key === data.rarity));
  // the fixed skill effects of one class (an item for several classes gives each its own)
  const fixedEffects = $derived.by(() => {
    const perClass: Record<string, number> = {};
    for (const e of detail.fixedEffects ?? []) perClass[e.className.en] = (perClass[e.className.en] ?? 0) + 1;
    return Math.max(0, ...Object.values(perClass));
  });
  const bonusCount = $derived(
    detail.fixed
      ? `${detail.fixed.length} ${labels.bonusesFixed}${fixedEffects > 0 ? `, ${labels.effects.replace("{n}", String(fixedEffects))}` : ""}`
      : rarity && detail.equipment
        ? `${rarity.bonusMin === rarity.bonusMax ? rarity.bonusMin : `${rarity.bonusMin}–${rarity.bonusMax}`}${rarity.legendaryEffects + rarity.mythicEffects ? ` + ${rarity.legendaryEffects + rarity.mythicEffects}` : ""} ${labels.random}`
        : null,
  );
  const mythicPic = $derived(data.rarity === "mythic" && pics?.mythic ? pics.mythic : null);
  const value = $derived(detail.value[data.rarity]?.[data.up]);
</script>

<div class="live" style={`--c: var(--vw-r-${data.rarity}); --g: var(--vw-glow-${data.rarity});`}>
  {#if pics}
    <figure class="model">
      <img src={mythicPic ?? pics.common} alt={data.name} width="400" height="400" decoding="async" />
      <figcaption>{mythicPic ? labels.modelMythic : labels.modelCommon}</figcaption>
    </figure>
  {:else}
  <div class="stage" aria-hidden="true">
    <div class="pic"><ItemIcon glyph={data.glyph} color={data.color} rarity={data.rarity} size={208} src={data.icon} hd={data.iconHd} /></div>
  </div>
  {/if}
  <ItemTooltip {data} labels={{ bind: labels.bind }} />
  <dl class="tech">
    <div class="idrow"><dt>{labels.id}</dt><dd class="mono">{detail.id}</dd></div>
    <div><dt>{labels.binding}</dt><dd>{detail.bind ? labels.bindYes : labels.bindNo}</dd></div>
    {#if bonusCount}<div><dt>{labels.bonuses}</dt><dd>{bonusCount}</dd></div>{/if}
    {#if value !== undefined && !detail.noSell}<div><dt>{labels.value}</dt><dd>{formatNumber(value, lang)}</dd></div>{/if}
    {#if detail.noSell}<div><dt>{labels.value}</dt><dd>{labels.noSell}</dd></div>{/if}
    {#if shopPrice !== null}<div><dt>{labels.shop}</dt><dd>{formatNumber(shopPrice, lang)}</dd></div>{/if}
    {#if detail.equipment && detail.tier !== undefined}<div><dt>{labels.ilvl}</dt><dd>{detail.tier}</dd></div>{/if}
  </dl>
</div>

<style>
  .live { display: flex; flex-direction: column; gap: 18px; width: 100%; }
  .stage, .model { background: radial-gradient(ellipse 62% 55% at 50% 52%, color-mix(in srgb, var(--c) 34%, #14161b), #14161b 75%); border: 1px solid color-mix(in srgb, var(--c) 55%, var(--vw-border)); }
  .stage { display: flex; align-items: center; justify-content: center; height: 264px; }
  .pic { box-shadow: 0 0 34px color-mix(in srgb, var(--c) 45%, transparent); }
  .model { margin: 0; }
  .model img { display: block; width: 100%; height: auto; aspect-ratio: 1; padding: 14px; box-sizing: border-box; object-fit: contain; }
  .model figcaption { padding: 8px 12px; text-align: center; font: 700 14px/1.4 var(--vw-font-ui); color: #f3efe4; background: #0d0f13; }
  .live :global(.vw-tooltip) { max-width: none; }
  .tech { margin: 0; background: var(--vw-panel); border: 1px solid var(--vw-border); }
  .tech > div { display: flex; justify-content: space-between; gap: 16px; padding: 10px 16px; border-bottom: 1px solid var(--vw-border-subtle); font-size: 15px; }
  .tech > div:last-child { border-bottom: 0; }
  .tech dt { color: var(--vw-text-muted); }
  .tech dd { margin: 0; font-weight: 800; text-align: right; }
  .mono { font-family: var(--vw-font-mono); font-weight: 500 !important; }
  .small { font-size: 13px; }
  @media (max-width: 767px) { .stage { height: 236px; } .model img { max-height: 300px; } .tech .idrow { display: none; } }
</style>
