"""Lowers the grass, reeds and ferns that are part of a monster camp's own GLB, so that they hide no small monster (owner
2026-12-25; the generators' plants: Data/LowCover). Works on the file itself: names, materials, triangles, box and __ref
stay, only the plants' corners move, so the re-import needs no code and can come at any time.
   python3 niska_trawa.py [--list] [--out DIR] <placement id> ..        (reads ../do_importu/world_<id>_01.glb)
A plant part is a small loose body of a Grass mesh that starts on the ground (blade, stem, reed, frond); a head is a small
body on its tip (flower, cattail). Every height over the ground is multiplied by one number per kind of plant, so the
clumps keep their uneven outline: the tallest come to OPEN studs in the open (at the placement's scale) and to EDGE close
to a rock or trunk. In the camp's circles OPEN holds everywhere and bushes are pressed down too. Plants on rock tops (over HIGH) stay as they are."""
import json, math, os, re, struct, sys
import bpy  # noqa: brings mathutils
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from strony import Glb  # noqa: E402

OPEN, EDGE, HIGH = 1.2, 1.9, 14.0
IN, DATA = os.path.join(HERE, '..', 'do_importu'), os.path.join(HERE, '../../../../src/shared/Data/WorldModels/init.luau')
# meshes of the flowers and cattails (`HEAD`) and what is no undergrowth: the garden's leaves, water lilies, bedding (`KEEP`)
HEAD = re.compile(r'kwiat|platek|srodek|chaber|jaskier|dzwonek|palka|kropka|krolik_kon|jagoda')
KEEP = re.compile(r'krolik_nac|krolik_siano|legowisko_sloma|_wit|_liscie|jar_ul|mokradel_(platek|srodek)')
REED = re.compile(r'trzcin|palka')
# reeds in the water or round it, which only the camp's circles lower
BOG = {'toad_mire': re.compile(r'trzcin|palka')}


def placement(pid):
    t = open(DATA).read()
    t = t[t.index('id = "%s"' % pid):]
    t = t[:t.find('\n})')]
    n = r'(-?[\d.]+)'
    s = re.search(r'\n\tscale = ' + n, t)
    c = [tuple(map(float, m)) for m in re.findall(r'\{ %s, %s, %s \}' % (n, n, n), re.search(r'plaza = \{(.*?)\},?\n', t, re.S).group(1))]
    e = re.search(r'elite = \{ x = %s, y = %s, r = %s' % (n, n, n), t)
    s = float(s.group(1)) if s else 1.0
    return s, [tuple(v * s for v in q) for q in c + ([tuple(map(float, e.groups()))] if e else [])]     # (the data: the art's studs)


def bodies(P, F):
    _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    w = w.ravel()[F]
    par = list(range(w.max() + 1))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for a, b, c in w.tolist():
        par[find(a)] = find(b)
        par[find(b)] = find(c)
    out = {}
    for k, a in enumerate(w[:, 0].tolist()):
        out.setdefault(find(a), []).append(k)
    return [np.array(v) for v in out.values()]


def hangs(q, W, f, low, h, foot):
    """Moss over a ledge's edge: a closed body wide at the top, its tip down (a fern's open leaves widen upwards too)."""
    _, w = np.unique(np.round(W[f.ravel()], 4), axis=0, return_inverse=True)
    w = w.reshape(-1, 3)
    e = {}
    for a, b in np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]).tolist():
        e[min(a, b), max(a, b)] = e.get((min(a, b), max(a, b)), 0) + 1
    top = q[q[:, 1] > low + 0.75 * h]
    return min(e.values()) > 1 and np.ptp(top[:, [0, 2]], axis=0).max() > 1.3 * np.ptp(foot[:, [0, 2]], axis=0).max() + 0.1


def lower(pid, out, lst):
    path = os.path.join(IN, 'world_%s_01.glb' % pid)
    G = Glb(path)
    s, circles = placement(pid)
    parts, V, T = [], [], []
    ground = []
    whose = {}              # a triangle of the lawn between two others of another green is no blade: it shares its corners
    split = []
    for m, (name, W, F, _, _) in enumerate(G.prims):
        split.append(bodies(W, F.astype(int)))
        for i, f in enumerate(split[-1]):
            for q in {tuple(x) for x in np.round(W[np.unique(F[f])], 3).tolist()}:
                whose.setdefault(q, set()).add((m, i))
    for m, (name, W, F, _, _) in enumerate(G.prims):
        F = F.astype(int)
        grass, head = name.endswith('__Grass') and not KEEP.search(name), bool(HEAD.search(name) and not KEEP.search(name))
        for i, f in enumerate(split[m]):
            v = np.unique(F[f])
            q = W[v]
            lo, hi = q.min(0), q.max(0)
            h = hi[1] - lo[1]
            foot = q[q[:, 1] < lo[1] + 0.15 * h + 1e-6]
            small = len(f) <= 24 and max(hi - lo) < 3.2
            blade = grass and len(f) <= 12 and h > 0.3 and np.ptp(foot[:, [0, 2]], axis=0).max() < 0.8 and max(hi - lo) * s < 18
            if blade and len(f) >= 4 and hangs(q, W, F[f], lo[1], h, foot):
                blade = False
            if blade and sum(len(whose[x]) > 1 for x in {tuple(x) for x in np.round(q, 3).tolist()}) > 1:
                blade = False
                ground.append(name)
            if blade or (small and (head or (REED.search(name)))):
                r = foot.mean(0)
                parts.append(dict(m=m, name=name, v=v, blade=blade, root=np.array([r[0], lo[1], r[2]]), top=hi[1], h=h, q=q))
                continue
            T += (F[f] + len(V)).tolist()
        V += W.tolist()
    tree = BVHTree.FromPolygons([Vector(p) for p in V], T)
    blades, heads = [], []
    for p in parts:
        r = p['root']
        hit = tree.ray_cast(Vector((r[0], r[1] + min(1.2, 0.6 * p['h'] + 0.3), r[2])), Vector((0, -1, 0)), 3.0)
        p['ground'] = hit[0].y if hit[0] is not None else r[1] + 0.1
        p['up'] = (p['top'] - p['ground']) * s
        p['reed'] = bool(REED.search(p['name']))
        on = r[1] < p['ground'] + 0.5
        (blades if p['blade'] and on else heads).append(p)
    B = np.array([[*p['root'][[0, 2]], p['ground'], p['reed']] for p in blades])
    keep = []
    for p in heads:         # a head belongs to the plant beside it: the same ground
        c = p['q'].mean(0)
        d = np.hypot(B[:, 0] - c[0], B[:, 1] - c[2]) + 4 * (B[:, 3] != p['reed'])
        d = d + 9 * (np.array([b['top'] for b in blades]) < p['root'][1] - 1.0)
        k = int(d.argmin())
        if d[k] < 2.2 and c[1] > B[k, 2] - 0.1:
            p['ground'] = blades[k]['ground']
            p['up'] = (p['top'] - p['ground']) * s
            p['on'] = blades[k]
            keep.append(p)
    heads = keep

    def cap(p):
        x, y, z = p['root'][0], p['ground'], p['root'][2]
        inside = any(math.hypot(x * s - cx, -z * s - cy) < r + 3 for cx, cy, r in circles)
        bog = BOG.get(pid)
        if inside:
            return OPEN
        if y * s > HIGH or (bog and bog.search(p['name'])):
            return math.inf
        for k in range(12):
            a = k * math.tau / 12
            d = Vector((math.cos(a), 0, math.sin(a)))
            if all(tree.ray_cast(Vector((x, y + dy / s, z)), d, 2.6 / s)[0] is not None for dy in (1.4, 3.0)):
                return EDGE
        return OPEN
    for p in blades:
        p['cap'] = cap(p)
    for p in heads:
        p['cap'] = p['on']['cap']
    best = {}
    for reed in (False, True):
        up = [p['up'] for p in blades if p['reed'] == reed and p['cap'] < math.inf]
        best[reed] = max(OPEN, float(np.percentile(up, 96))) if up else OPEN
    moved, changed, before, after = 0, set(), [], []
    for p in blades + heads:
        f = min(1.0, p['cap'] / best[p['reed']])
        _, W, F, N, P = G.prims[p['m']]
        q, g = p['q'], p['ground']
        if p['blade'] and 'on' not in p:
            f = min(f, p['cap'] / p['up']) if p['up'] > 0 else f
            before.append(p['up'])
            after.append(p['up'] * f)
        if f > 0.999:
            continue
        new = q.copy()
        if 'on' in p:       # a head comes down with its tip, whole, and moves in with the lean of its stem
            r = p['on']['root']
            c = q.mean(0)
            small = max(f, 0.6) if p['reed'] else 1.0
            k = f ** 0.35
            new = c + (q - c) * small
            new[:, 1] += (g + (c[1] - g) * f) - c[1]
            new[:, 0] += (r[0] - c[0]) * (1 - k)
            new[:, 2] += (r[2] - c[2]) * (1 - k)
            f2 = small
            scale = np.array([f2, f2, f2])
        else:               # a plant part sinks towards the ground and draws in a little: its blades stay wide enough to see
            k = f ** 0.35
            up = q[:, 1] > g
            new[up, 1] = g + (q[up, 1] - g) * f
            new[:, 0] = p['root'][0] + (q[:, 0] - p['root'][0]) * k
            new[:, 2] = p['root'][2] + (q[:, 2] - p['root'][2]) * k
            scale = np.array([k, f, k])
        P[p['v']] += (new - q).astype('<f4')
        n = N[p['v']] / scale
        N[p['v']] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        changed.add(p['m'])
        moved += 1
    bushes = 0              # a bush in a camp's circle, taller than a small monster: pressed down to its knees
    done = {(p['m'], int(p['v'][0])) for p in parts}
    for m, (name, W, F, N, P) in enumerate(G.prims):
        if not re.search(r'_(lisc|trawa|igly)\w*__Grass', name) or KEEP.search(name):
            continue
        for f in bodies(W, F.astype(int)):
            v = np.unique(F[f].astype(int))
            q = W[v]
            c, lo, hi = q.mean(0) * s, q.min(0) * s, q.max(0) * s
            if (m, int(v[0])) in done or not 12 < len(f) <= 40 or max((hi - lo)[[0, 2]]) > 8 or not 1.4 < hi[1] - lo[1] < 5 or not -2 < lo[1] < 2 or \
                    not any(math.hypot(c[0] - x, -c[2] - y) < r + 1 for x, y, r in circles):
                continue
            k = 1.4 / (hi[1] - max(lo[1], 0))
            if k > 0.98:
                continue
            g = max(lo[1], 0) / s
            up = q[:, 1] > g
            P[v[up], 1] += ((q[up, 1] - g) * (k - 1)).astype('<f4')
            n = N[v] / np.array([1, k, 1])
            N[v] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            changed.add(m)
            bushes += 1
            if lst:
                print('    bush %-30s at %.0f, %.0f  height %.1f' % (name, c[0] / s, -c[2] / s, hi[1] - lo[1]))
    if lst:                 # a small body left in the air where a tip was
        tip = [(p['q'][p['q'][:, 1].argmax()], p['up'] * (1 - min(1.0, p['cap'] / best[p['reed']]))) for p in blades]
        for m, (name, W, F, _, _) in enumerate(G.prims):
            n = 0
            for f in bodies(W, F.astype(int)):
                v = np.unique(F[f].astype(int))
                if (m, int(v[0])) in done or len(f) > 30:
                    continue
                c = W[v].mean(0)
                n += any(d > 0.4 and abs(W[v] - t).sum(1).min() < 0.5 and W[v][:, 1].min() > t[1] - 1.0 and c[1] > t[1] - 0.6 for t, d in tip if abs(t[0] - c[0]) < 1.5 and abs(t[2] - c[2]) < 1.5)
            if n:
                print('    at an old tip: %-34s %d' % (name, n))
    b, a = np.array(before), np.array(after)
    print('%-20s scale %.2f  plant parts %d, heads %d, lowered %d, bushes %d; height studs: median %.2f -> %.2f, 95%% %.2f -> %.2f, over 1.3: %d -> %d' % (
        pid, s, len(blades), len(heads), moved, bushes, np.median(b), np.median(a), np.percentile(b, 95), np.percentile(a, 95), (b > 1.3).sum(), (a > 1.3).sum()))
    if lst and ground:
        print('    lawn triangles left alone: %d of %s' % (len(ground), sorted(set(ground))))
    if out:
        save(G, changed, os.path.join(out, os.path.basename(path)))


def save(G, changed, out):
    """Writes the moved corners in place and their lists' new bounds."""
    seen = {}
    for m, p in enumerate(G.at):
        seen.setdefault(p['attributes']['POSITION'], []).append(m)
    for m in changed:
        at, (_, _, _, N, P) = G.at[m]['attributes'], G.prims[m]
        assert len(seen[at['POSITION']]) == 1 and G.uses[at['NORMAL']] == 1, 'shared corners'
        G.view(at['POSITION'], 3)[:] = P
        G.view(at['NORMAL'], 3)[:] = N
        acc = G.g['accessors'][at['POSITION']]
        acc['min'], acc['max'] = [float(v) for v in P.min(0)], [float(v) for v in P.max(0)]
    body = bytes(G.b[20 + G.n:])
    head = json.dumps(G.g, separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(head) + len(body)) + struct.pack('<II', len(head), 0x4E4F534A) + head + body)


if __name__ == '__main__':
    A = sys.argv[1:]
    out = None
    if '--out' in A:
        i = A.index('--out')
        out = A[i + 1]
        os.makedirs(out, exist_ok=True)
        del A[i:i + 2]
    for pid in [a for a in A if a != '--list']:
        lower(pid, out, '--list' in A)
