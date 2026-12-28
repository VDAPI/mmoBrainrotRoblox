// Where the names go on the maps (the static ones of MapFrame and the interactive WorldMap): the nearest place that
// covers no other name and no sign, inside the map and at the name's own area. Boxes are in screen pixels of the whole
// map drawn at its present scale.
export interface Box {
  l: number;
  r: number;
  t: number;
  b: number;
}

const STEP = 6; // px between the places tried
const REACH = 96; // px a name may step away
const COVER = 10; // cost of a covered square pixel, against 1 for a pixel of way
const AWAY = 4; // cost of a pixel between the middle of a name and its own area

function overlap(a: Box, b: Box): number {
  return Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
}

const moved = (n: Box, dx: number, dy: number): Box => ({ l: n.l + dx, r: n.r + dx, t: n.t + dy, b: n.b + dy });
/** The step that brings [from, to] into [min, max] with a gap of 2 px. */
const inside = (from: number, to: number, min: number, max: number) => (from < min + 2 ? min + 2 - from : to > max - 2 ? max - 2 - to : 0);
/** How far a point lies outside a box. */
const away = (x: number, y: number, h: Box) => Math.hypot(Math.max(h.l - x, 0, x - h.r), Math.max(h.t - y, 0, y - h.b));

/** `homes[i]`: the area name i belongs to, null for the name of a sign (it stays as near to the sign as it can). */
export function placeNames(names: Box[], signs: Box[], frame: Box, homes: (Box | null)[] = []): { dx: number; dy: number }[] {
  // every place inside the map a name can take, the best first
  const tries = names.map((n, i) => {
    const home = homes[i];
    const sx = inside(n.l, n.r, frame.l, frame.r);
    const sy = inside(n.t, n.b, frame.t, frame.b);
    const list: { dx: number; dy: number; at: Box; cost: number }[] = [];
    for (let y = -REACH; y <= REACH; y += STEP) {
      for (let x = -REACH; x <= REACH; x += STEP) {
        const at = moved(n, sx + x, sy + y);
        if (at.l < frame.l || at.r > frame.r || at.t < frame.t || at.b > frame.b) continue;
        const far = home ? away((at.l + at.r) / 2, (at.t + at.b) / 2, home) * AWAY : 0;
        const cost = Math.hypot(x, y) * (home ? 1 : 2) + far;
        list.push({ dx: sx + x, dy: sy + y, at, cost: cost + signs.reduce((sum, b) => sum + overlap(at, b), 0) * COVER });
      }
    }
    return list.sort((p, q) => p.cost - q.cost);
  });
  const solve = (order: number[]) => {
    const at: (Box | null)[] = names.map(() => null);
    const out = names.map(() => ({ dx: 0, dy: 0 }));
    const costs = names.map(() => 0);
    for (let pass = 0; pass < 3; pass++) {
      for (const i of order) {
        const others = at.filter((b, j): b is Box => b !== null && j !== i);
        let best = Infinity;
        for (const p of tries[i]) {
          if (p.cost >= best) break;
          const cost = p.cost + others.reduce((sum, b) => sum + overlap(p.at, b), 0) * COVER;
          if (cost >= best) continue;
          best = cost;
          at[i] = p.at;
          out[i] = { dx: p.dx, dy: p.dy };
        }
        costs[i] = best;
      }
    }
    return { out, cost: costs.reduce((sum, c) => sum + c, 0) };
  };
  // who comes first decides who gives way, so a few orders are tried: the names with the least room, the names of
  // the areas, from the top, from the bottom
  const room = (i: number) => (homes[i] ? (homes[i]!.r - homes[i]!.l) * (homes[i]!.b - homes[i]!.t) : 0);
  const all = names.map((_, i) => i);
  const orders = [
    [...all].sort((a, b) => room(a) - room(b)),
    [...all].sort((a, b) => (room(a) || 1e12) - (room(b) || 1e12)),
    [...all].sort((a, b) => names[a].t - names[b].t),
    [...all].sort((a, b) => names[b].t - names[a].t),
  ];
  return orders.map(solve).reduce((a, b) => (b.cost < a.cost ? b : a)).out;
}

/** Places every shown name of an inlined map SVG. `k`: map units per screen pixel (the scale of the `.k` groups);
    `covers`: what lies over the map (its legend), in pixels from the map's corner. */
export function arrangeNames(root: Element, k: number, vb: { x: number; y: number; w: number; h: number }, covers: Box[] = []): void {
  const boxOf = (e: SVGGraphicsElement, pad = 0): Box | null => {
    const m = /translate\((-?[\d.]+)[ ,]+(-?[\d.]+)/.exec(e.closest("[transform]")?.getAttribute("transform") ?? "");
    const b = e.getBBox();
    if (!m || b.width === 0) return null; // hidden at this level of detail
    const [x, y] = [Number(m[1]) / k + b.x, Number(m[2]) / k + b.y];
    return { l: x - pad, r: x + b.width + pad, t: y, b: y + b.height };
  };
  const homeOf = (e: Element): Box | null => {
    const area = root.querySelector<SVGGraphicsElement>(`[id="${e.closest("[data-for]")?.getAttribute("data-for") ?? ""}"]`);
    if (!area) return null;
    const b = area.getBBox();
    return { l: b.x / k, r: (b.x + b.width) / k, t: b.y / k, b: (b.y + b.height) / k };
  };
  // the names of areas and of the world's regions are a group of lines (`.k`), the others one line under a sign
  const groups = [...root.querySelectorAll<SVGGraphicsElement>(".m-al .k, .m-regionnode .k, .m-citynode .k")];
  const lines = [...root.querySelectorAll<SVGGraphicsElement>(".mk .m-label")];
  const all = [...groups, ...lines].map((e) => ({ e, box: boxOf(e, 3), group: groups.includes(e) }));
  const shown = all.filter((n): n is { e: SVGGraphicsElement; box: Box; group: boolean } => n.box !== null);
  // a cave without its name shown keeps the names of areas at a distance: they would read as the cave's
  const CLEAR = 16;
  const roomy = (e: SVGGraphicsElement): Box | null => {
    const b = boxOf(e);
    const cave = e.closest(".m-cave");
    if (!b || !cave || [...cave.querySelectorAll<SVGGraphicsElement>(".m-label")].some((x) => x.getBBox().width > 0)) return b;
    return { l: b.l - CLEAR, r: b.r + CLEAR, t: b.t - CLEAR, b: b.b + CLEAR };
  };
  const signs = [...root.querySelectorAll<SVGGraphicsElement>(".mk:not(.m-group) .m-shape, .m-cave .m-arrow")].map(roomy).filter((b): b is Box => b !== null);
  const frame = { l: vb.x / k, r: (vb.x + vb.w) / k, t: vb.y / k, b: (vb.y + vb.h) / k };
  signs.push(...covers.map((c) => moved(c, frame.l, frame.t)));
  const moves = placeNames(shown.map((n) => n.box), signs, frame, shown.map((n) => homeOf(n.e)));
  for (const n of all) if (!n.box) n.e.style.removeProperty("transform");
  shown.forEach(({ e, group }, i) => {
    const { dx, dy } = moves[i];
    if (dx || dy) e.style.transform = `${group ? "scale(var(--k)) " : ""}translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
    else e.style.removeProperty("transform");
  });
}
