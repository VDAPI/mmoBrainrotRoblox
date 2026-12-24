"""How much room the placed world models have for a fight (2026-12-23), from the walk audit's dump:

    lune run tools/world_audit.luau <map> only=<placement id> dump=<folder that exists>
    python3 tools/world_room.py <folder> [placement id part]

(numpy, scipy.) Every length is in world studs, every point in the model's own frame; in brackets the same in the art's
studs, as Data/WorldModels writes it. Per model, on the floor joined to the camp's plaza by steps of at most 1.6 (a
fighting floor, no ledges):
  circle   the largest free circles, each clear of the ones before it (the target of a monster camp: >= 24, then >= 18),
  plaza, elite   what Data/WorldModels says and the radius that is really free round that middle,
  way      the narrowest place on the widest way from outside to the plaza, and from the plaza to the elite (>= 10)."""
import glob
import heapq
import json
import os
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt as edt

STEP = 1.6


def floor(d, at):
    walked = d['walked']
    ny, nx = len(walked), len(walked[0])

    def joined(start):
        stack, out = [start], {start}
        while stack:
            y, x, k = stack.pop()
            h = walked[y][x][k]
            for v, u in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
                if 0 <= v < ny and 0 <= u < nx:
                    for q, g in enumerate(walked[v][u]):
                        if abs(g - h) <= STEP and (v, u, q) not in out:
                            out.add((v, u, q))
                            stack.append((v, u, q))
        return out

    if at:
        x, y = int(at[0] - d['x']), int(at[1] - d['y'])
        near = [(v, u, 0) for v in range(max(0, y - 3), min(ny, y + 4)) for u in range(max(0, x - 3), min(nx, x + 4))
                if walked[v][u]]
        best = max((joined(c) for c in near[:1] + near[-1:]), key=len, default=set())
    else:
        best, seen = set(), set()
        for y in range(ny):
            for x in range(nx):
                for k in range(len(walked[y][x])):
                    if (y, x, k) not in seen:
                        group = joined((y, x, k))
                        seen |= group
                        best = max(best, group, key=len)
    m = np.zeros((ny, nx), bool)
    for y, x, _ in best:
        m[y, x] = True
    return m


def widest(room, start, goal):
    """The narrowest free radius on the best way from start to a cell `goal` accepts."""
    heap, done = [(-room[start], start)], set()
    while heap:
        w, (y, x) = heapq.heappop(heap)
        if (y, x) in done:
            continue
        done.add((y, x))
        if goal(y, x):
            return -w
        for v, u in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
            if 0 <= v < room.shape[0] and 0 <= u < room.shape[1] and room[v, u] > 0 and (v, u) not in done:
                heapq.heappush(heap, (max(w, -room[v, u]), (v, u)))
    return 0


def main():
    for path in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
        name = os.path.basename(path)[:-5]
        if len(sys.argv) > 2 and sys.argv[2] not in name:
            continue
        d = json.load(open(path))
        s = d.get('scale', 1)
        camp = d.get('camp') or {}
        plaza = (camp.get('plaza') or [None])[0]
        m = floor(d, plaza)
        room = edt(np.pad(m, 1))[1:-1, 1:-1]  # to the dump's edge too
        ny, nx = m.shape
        print(f'== {name}  scale {s:g}  {nx - 4} x {ny - 4}')

        def cell(x, y):
            return min(max(int(y - d['y']), 0), ny - 1), min(max(int(x - d['x']), 0), nx - 1)

        def line(label, x, y, r, more=''):
            print(f'   {label:9} r {r:4.1f} at ({x:.0f}, {y:.0f})  [{x / s:.1f}, {y / s:.1f}, {r / s:.1f}]{more}')

        left, first = m.copy(), None
        for i in range(4):
            e = edt(np.pad(left, 1))[1:-1, 1:-1]
            y, x = np.unravel_index(e.argmax(), e.shape)
            r = e[y, x]
            if r < 5:
                break
            first = first or (y, x)
            line(f'circle {i + 1}', x + d['x'], y + d['y'], r)
            yy, xx = np.ogrid[:ny, :nx]
            left &= (yy - y) ** 2 + (xx - x) ** 2 > r * r
        if first is None:
            continue
        for label, q in [(f'plaza {i + 1}', q) for i, q in enumerate(camp.get('plaza') or [])] + (
                [('elite', [camp['elite'][k] for k in 'xyr'])] if camp.get('elite') else []):
            y, x = cell(q[0], q[1])  # the middle lies between cells: the best of the nine
            free = room[max(0, y - 1):y + 2, max(0, x - 1):x + 2].max()
            line(label, q[0], q[1], q[2], f'  measured {free:.1f}')
        at = cell(plaza[0], plaza[1]) if plaza else first
        # outside: the dump's edge does not narrow the way
        ahead = np.pad(m, 14, mode='edge')
        out = edt(ahead)[14:-14, 14:-14]
        way = widest(out, at, lambda y, x: y < 3 or x < 3 or y > ny - 4 or x > nx - 4)
        print(f'   way in {2 * way:.0f} wide', end='')
        if camp.get('elite'):
            goal = cell(camp['elite']['x'], camp['elite']['y'])
            print(f', plaza to elite {2 * widest(out, at, lambda y, x: (y, x) == goal):.0f} wide', end='')
        print()


if __name__ == '__main__':
    main()
