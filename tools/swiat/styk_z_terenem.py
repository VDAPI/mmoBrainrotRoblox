"""How the placed world models meet the game's terrain (2026-12-24), for every map at once:

    mkdir -p /tmp/t; for m in meadows duskwood ashen frostpeak coast; do lune run tools/world_audit.luau $m terrain=/tmp/t; done
    python3 tools/swiat/styk_z_terenem.py /tmp/t [placement ids...] [lista] [json=<file>] [przed=<file>]

(numpy, scipy; the GLBs of art/zespol/swiat.) One line a place, in world studs:
  rowno     square studs of an upward face of the model within 0.05 of the terrain, nothing on it: it flickers,
  pod       flat floor of the model (level faces, 0.05 .. 1.5 under the terrain, nothing of the model over it): the
            player sees grass or sand where the art has paving,
  dubel     square studs where two parts of the model itself, of two colours, lie level with each other: only a change of
            the model helps (the height printed: over the base),
  warga     studs of a ground sheet's open edge 0.25 .. 4 over the ground beside it, terrain or model: a dark lip,
  wisi      how many things (parts joined by touch) stand on nothing: over 0.3 to the terrain and to the model under
            them; not what is meant to hang in the air (smoke, fog, birds, eggs' light) nor over 12 up.
`lista` prints the clusters: mesh, size, height over the terrain (minus: under), the place in the art's own studs.
`json=` writes the numbers, `przed=` prints them beside those of an earlier file."""
import glob
import json
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.ndimage import label, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from world_audit_mesh import ART, load  # noqa: E402

# the first models, whose GLBs are not in do_importu, and what the game drops of them (tools/kit/world_models.py)
EARLY = {'world_windmill_01': 'wiatrak/v01', 'world_heart_tree_01': 'serce-puszczy/v03',
         'world_gorge_tower_01': 'wieza-wawozu/v02', 'world_burnt_ford_01': 'spalony-brod/v01',
         'world_ash_guardians_01': 'posagi-schodow/v01'}
DROPPED = ('schody_brama', 'Straz', 'straz_')
AIRY = ('dym', 'mgla', 'mgie', 'para_', 'iskr', 'piana', 'nietoperz', 'kruk', 'ptak', 'pyl', 'cien', 'blask', 'ogien', 'plomien',
        'swiatlo', 'woda', 'fala', 'duch', 'kwiat', 'jagod')
CELL = 0.5
LEVEL = 0.985  # the upward part of a level face's normal
TOUCH = 0.4
KINDS = ('rowno', 'pod', 'dubel', 'warga', 'wisi')
SHEET = 40  # square studs of a piece of ground


def path_of(model):
    p = os.path.join(ART, 'do_importu', model + '.glb')
    if model in EARLY:
        p = os.path.join(ART, EARLY[model] + '.glb')
    if not os.path.exists(p):
        p = (glob.glob(os.path.join(ART, '*', 'import', model + '.glb')) or [p])[0]
    return p


class Place:
    def __init__(self, d, meshes):
        self.d, self.s = d, d['scale']
        self.h = np.array(d['rows'], float)  # [y][x], a stud apart
        a = np.radians(-d['yaw'])
        ox, oy, oz = d['origin']
        self.meshes = []
        for name, v, tris in meshes:
            if '__ref' in name or not name.startswith(d['piece']) or (d['model'] in EARLY and name.startswith(DROPPED)):
                continue
            v = v * self.s
            x, y = v[:, 0] - ox, v[:, 1] - oy
            v = np.stack([x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), v[:, 2] - oz], 1)
            _, first, inv = np.unique(np.round(v, 3), axis=0, return_index=True, return_inverse=True)
            tris = inv.reshape(-1)[tris]  # welded: the colours' seams are no edges
            tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 0] != tris[:, 2])]
            if len(tris):
                self.meshes.append((name, v[first], tris))

    def ground(self, x, y):
        """the terrain's height at the model's points (nan past the dump)"""
        return map_coordinates(self.h, [np.asarray(y) - self.d['y'], np.asarray(x) - self.d['x']], order=1,
                               mode='constant', cval=np.nan)

    def columns(self):
        """every upward face over the CELL grid: the arrays cell, height, level (bool), mesh"""
        cells, zs, flat, of = [], [], [], []
        ny, nx = (np.array(self.h.shape) - 1) * int(1 / CELL)
        self.shape = (ny, nx)
        for m, (_, v, tris) in enumerate(self.meshes):
            p, q, r = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
            n = np.cross(q - p, r - p)
            size = np.linalg.norm(n, axis=1)
            up = np.where(size > 1e-9, n[:, 2] / np.maximum(size, 1e-9), 0)
            for i in np.nonzero(up > 0.3)[0]:
                a, b, c, nz = p[i], q[i], r[i], n[i, 2]
                lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
                x0, x1 = max(0, int(np.ceil((lo[0] - self.d['x']) / CELL - 0.5))), min(nx - 1, int(np.floor((hi[0] - self.d['x']) / CELL - 0.5)))
                y0, y1 = max(0, int(np.ceil((lo[1] - self.d['y']) / CELL - 0.5))), min(ny - 1, int(np.floor((hi[1] - self.d['y']) / CELL - 0.5)))
                if x1 < x0 or y1 < y0:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                x, y = self.d['x'] + (gx + 0.5) * CELL, self.d['y'] + (gy + 0.5) * CELL
                u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / nz
                w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / nz
                ok = (u >= 0) & (w >= 0) & (u + w <= 1)
                if ok.any():
                    cells.append((gy * nx + gx)[ok])
                    zs.append((a[2] + u * (b[2] - a[2]) + w * (c[2] - a[2]))[ok])
                    flat.append(np.full(ok.sum(), up[i] > LEVEL))
                    of.append(np.full(ok.sum(), m))
        return [np.concatenate(k) for k in (cells, zs, flat, of)]


def surface(p):
    """the coplanar and the buried cells: {kind: [(cells mask, mesh index grid, height over the terrain)]}"""
    cell, z, flat, of = p.columns()
    ny, nx = p.shape
    gy, gx = np.divmod(np.arange(ny * nx), nx)
    order = np.lexsort((z, cell))
    a, b = order[:-1], order[1:]  # neighbours in a column: the lower and the upper
    seen = np.append((cell[order][2:] != cell[order][1:-1]) | (z[order][2:] - z[order][1:-1] > 4), True)
    twin = (cell[a] == cell[b]) & (z[b] - z[a] < 0.02) & flat[b] & (of[a] != of[b]) & seen
    twins = np.full(ny * nx, -1), np.zeros(ny * nx)
    twins[0][cell[b][twin]], twins[1][cell[b][twin]] = of[b][twin], z[b][twin]
    g = p.ground(p.d['x'] + (gx + 0.5) * CELL, p.d['y'] + (gy + 0.5) * CELL)
    over = z - g[cell]
    near = (over < 6) & (over > -6)
    cell, over, flat, of = cell[near], over[near], flat[near], of[near]
    order = np.lexsort((over, cell))
    cell, over, flat, of = cell[order], over[order], flat[order], of[order]
    p.sorted = cell, over + g[cell]
    top = np.append(cell[1:] != cell[:-1], True)  # the highest face under 6
    out = {}
    for kind, pick in (('rowno', top & (np.abs(over) <= 0.05)), ('pod', top & flat & (over < -0.05) & (over > -1.5))):
        mesh, height = np.full(ny * nx, -1), np.zeros(ny * nx)
        mesh[cell[pick]], height[cell[pick]] = of[pick], over[pick]
        out[kind] = (mesh.reshape(ny, nx), height.reshape(ny, nx))
    out['dubel'] = tuple(g.reshape(ny, nx) for g in twins)
    return out


def samples(v, tris, step):
    """points over the triangles, at most `step` apart"""
    p, q, r = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
    out, of = [p, q, r, (p + q + r) / 3], [np.arange(len(tris))] * 4
    side = np.maximum(np.maximum(np.linalg.norm(q - p, axis=1), np.linalg.norm(r - p, axis=1)), np.linalg.norm(r - q, axis=1))
    k = np.clip(np.ceil(side / step), 1, 60).astype(int)
    for n in np.unique(k[k > 1]):
        i = np.nonzero(k == n)[0]
        a, b = np.meshgrid(np.arange(n + 1) / n, np.arange(n + 1) / n)
        ok = a + b <= 1 + 1e-9
        a, b = a[ok], b[ok]
        pts = p[i, None] + (q - p)[i, None] * a[None, :, None] + (r - p)[i, None] * b[None, :, None]
        out.append(pts.reshape(-1, 3))
        of.append(np.repeat(i, len(a)))
    return np.concatenate(out), np.concatenate(of)


def hanging(p):
    """the things standing on nothing: [(mesh, gap, middle, size)]"""
    pts, comp, names, total = [], [], [], 0
    for name, v, tris in p.meshes:
        n = len(v)
        e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]]])
        _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
        s, of = samples(v, tris, TOUCH * 1.4)
        used, c = np.unique(lab[tris[of, 0]], return_inverse=True)
        pts.append(s)
        comp.append(c + total)
        names += [name] * len(used)
        total += len(used)
    pts, comp = np.concatenate(pts), np.concatenate(comp)
    _, keep = np.unique(np.concatenate([np.round(pts / 0.2).astype(int), comp[:, None]], 1), axis=0, return_index=True)
    pts, comp = pts[keep], comp[keep]
    tree = cKDTree(pts)
    pairs = tree.query_pairs(TOUCH, output_type='ndarray')
    a, b = comp[pairs[:, 0]], comp[pairs[:, 1]]
    ok = a != b
    _, group = connected_components(coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), (total, total)), directed=False)
    g = p.ground(pts[:, 0], pts[:, 1])
    gap = np.where(np.isnan(g), -1, pts[:, 2] - g)
    at = group[comp]
    out = []
    low = np.full(group.max() + 1, np.inf)
    np.minimum.at(low, at, gap)
    for k in np.nonzero((low > 0.3) & (low < 12))[0]:
        mine = pts[at == k]
        name = names[np.nonzero(group == k)[0][0]]
        if any(w in name.lower() for w in AIRY):
            continue
        lo, hi = mine.min(0), mine.max(0)
        # over another part of the model close under it: a cup on a shelf, no player sees that
        foot = mine[mine[:, 2] < lo[2] + 0.4]
        under = pts[(at != k) & (pts[:, 0] > lo[0] - .5) & (pts[:, 0] < hi[0] + .5) & (pts[:, 1] > lo[1] - .5) &
                    (pts[:, 1] < hi[1] + .5) & (pts[:, 2] > lo[2] - 1.2) & (pts[:, 2] < lo[2] + 0.4)]
        if len(under) and cKDTree(under).query(foot)[0].min() < 0.8:
            continue
        out.append((name, float(low[k]), (lo + hi) / 2, hi - lo))
    return out


def lips(p):
    """a sheet's open edges in the air: [(mesh, studs, height, middle)]"""
    out = []
    cell, height = p.sorted
    ny, nx = p.shape
    for name, v, tris in p.meshes:
        if any(w in name.lower() for w in AIRY):
            continue
        n = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
        up = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9)
        link = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]]])
        _, lab = connected_components(coo_matrix((np.ones(len(link)), (link[:, 0], link[:, 1])), (len(v), len(v))),
                                      directed=False)
        lab = lab[tris[:, 0]]
        plan = np.bincount(lab, np.maximum(n[:, 2], 0) / 2)[lab]  # the sheet's area from above: no blades, no leaves
        e = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1)
        of = np.tile(np.arange(len(tris)), 3)
        uniq, first, count = np.unique(e, axis=0, return_index=True, return_counts=True)
        pick = (count == 1) & (up[of[first]] > 0.6) & (plan[of[first]] > SHEET)
        a, b = v[uniq[pick, 0]], v[uniq[pick, 1]]
        inside = v[tris[of[first[pick]]]].mean(1)
        size = np.linalg.norm(b - a, axis=1)
        parts = np.maximum(np.ceil(size), 1).astype(int)
        i = np.repeat(np.arange(len(a)), parts)
        t = (np.arange(len(i)) - np.repeat(np.cumsum(parts) - parts, parts) + 0.5) / parts[i]
        q = a[i] + (b - a)[i] * t[:, None]
        side = np.stack([-(b - a)[:, 1], (b - a)[:, 0]], 1)
        side = side / np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        side = np.where(((q - inside[i])[:, :2] * side[i]).sum(1)[:, None] > 0, side[i], -side[i])
        x, y = (q[:, :2] + side * 0.6).T  # half a stud past the edge
        ground = p.ground(x, y)
        gx, gy = ((x - p.d['x']) / CELL).astype(int), ((y - p.d['y']) / CELL).astype(int)
        ok = ~np.isnan(ground) & (gx >= 0) & (gx < nx) & (gy >= 0) & (gy < ny) & (q[:, 2] - ground > 0.25)
        for k in np.nonzero(ok)[0]:
            lo, hi = np.searchsorted(cell, [gy[k] * nx + gx[k], gy[k] * nx + gx[k] + 1])
            faces = height[lo:hi]
            if (faces > q[k, 2] - 0.05).any():
                continue  # it runs on under something
            gap = q[k, 2] - max([ground[k], *faces])
            if 0.25 < gap < 4:
                out.append((name, size[i[k]] / parts[i[k]], gap, q[k]))
    return out


def clusters(mask, mesh, height, p):
    lab, n = label(mask, np.ones((3, 3)))
    for k in range(1, n + 1):
        y, x = np.nonzero(lab == k)
        if len(x) * CELL ** 2 < 6:
            continue
        names = np.bincount(mesh[y, x])
        cx, cy = (p.d['x'] + (x + 0.5) * CELL) / p.s, (p.d['y'] + (y + 0.5) * CELL) / p.s
        yield len(x) * CELL ** 2, p.meshes[names.argmax()][0], height[y, x].mean(), cx, cy


def main():
    folder, ids, words = sys.argv[1], [], {}
    for a in sys.argv[2:]:
        if '=' in a or a == 'lista':
            words[a.split('=')[0]] = a.split('=')[-1]
        else:
            ids.append(a)
    before = json.load(open(words['przed'])) if 'przed' in words else {}
    cache, result = {}, {}
    print('%-28s' % '', ' '.join('%14s' % k for k in KINDS))
    for path in sorted(glob.glob(os.path.join(folder, '*.json'))):
        pid = os.path.basename(path)[:-5]
        if ids and not any(i == pid for i in ids):
            continue
        d = json.load(open(path))
        glb = path_of(d['model'])
        if not os.path.exists(glb):
            print('%-28s no GLB (built from parts)' % pid)
            continue
        if glb not in cache:
            cache = {glb: load(glb)}
        p = Place(d, cache[glb])
        found = surface(p)
        area = {k: float((m >= 0).sum() * CELL ** 2) for k, (m, _) in found.items()}
        hang, lip = hanging(p), lips(p)
        row = {**area, 'warga': sum(e[1] for e in lip), 'wisi': len(hang)}
        result[pid] = row
        old = before.get(pid) or {}
        print('%-28s' % pid, ' '.join('%14s' % (('%.0f -> ' % old[k] if k in old else '') + '%.0f' % row[k])
                                      for k in KINDS), flush=True)
        if 'lista' in words:
            for kind, (mesh, height) in found.items():
                for size, name, h, x, y in sorted(clusters(mesh >= 0, mesh, height, p), reverse=True, key=lambda c: c[0])[:12]:
                    print('    %-6s %6.0f sq %+.2f  %-34s x %.0f..%.0f y %.0f..%.0f' % (
                        kind, size, h, name, x.min(), x.max(), y.min(), y.max()))
            by = defaultdict(list)
            for name, size, gap, mid in lip:
                by[name, round(mid[0] / 16), round(mid[1] / 16)].append((size, gap, *(mid / p.s)))
            for (name, _, _), e in sorted(by.items(), key=lambda c: -sum(q[0] for q in c[1]))[:10]:
                e = np.array(e)
                print('    warga  %6.0f st %+.2f  %-34s about (%.0f, %.0f, %.1f)' % (
                    e[:, 0].sum(), e[:, 1].mean(), name, e[:, 2].mean(), e[:, 3].mean(), e[:, 4].mean()))
            for name, gap, mid, size in sorted(hang, key=lambda c: -np.prod(c[3] + 0.1))[:14]:
                print('    wisi   %+.2f  %-34s (%.1f, %.1f, %.1f)  %.1f x %.1f x %.1f' % (gap, name, *(mid / p.s), *size))
    if 'json' in words:
        json.dump(result, open(words['json'], 'w'), indent=0)


if __name__ == '__main__':
    main()
