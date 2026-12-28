<script lang="ts">
  // Sign of a skill pool or of a direction's branch (lib/signs.ts). Decorative: its name always stands next to it.
  // `d` comes with the data, so the whole set stays out of the page's scripts.
  let { d, size = 20 }: { d: string | undefined; size?: number } = $props();
</script>

{#if d}<svg class="sign" viewBox="0 0 24 24" width={size} height={size} aria-hidden="true"><path {d} /></svg>{/if}

<style>
  .sign { flex-shrink: 0; vertical-align: -0.22em; fill: none; stroke: var(--vw-gold); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
</style>
