// Where the names of areas go on the interactive map (WorldMap): the nearest place that covers no other name and no
// sign, inside the map. Pure: boxes in screen pixels of the map drawn at its present scale.
export interface Box {
  l: number;
  r: number;
  t: number;
  b: number;
}

const STEPS_Y = [0, -1, 1, -2, 2, -3, 3];
const STEPS_X = [0, -24, 24, -48, 48];

function overlap(a: Box, b: Box): number {
  return Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
}

export function placeNames(names: Box[], signs: Box[], frame: Box, line = 14): { dx: number; dy: number }[] {
  const out = names.map(() => ({ dx: 0, dy: 0 }));
  const taken = [...signs];
  const order = names.map((_, i) => i).sort((a, b) => names[a].t - names[b].t);
  for (const i of order) {
    const n = names[i];
    const side = n.l < frame.l + 4 ? frame.l + 4 - n.l : n.r > frame.r - 4 ? frame.r - 4 - n.r : 0;
    let best = Infinity;
    let at = n;
    for (const sy of STEPS_Y) {
      for (const sx of STEPS_X) {
        const dx = side + sx;
        const dy = sy * line;
        const box = { l: n.l + dx, r: n.r + dx, t: n.t + dy, b: n.b + dy };
        const outside = box.l < frame.l || box.r > frame.r || box.t < frame.t || box.b > frame.b;
        const cost = taken.reduce((sum, b) => sum + overlap(box, b), 0) * 10 + Math.abs(dy) + Math.abs(sx) + (outside ? 1e4 : 0);
        if (cost < best) {
          best = cost;
          at = box;
          out[i] = { dx, dy };
        }
      }
    }
    taken.push(at);
  }
  return out;
}
