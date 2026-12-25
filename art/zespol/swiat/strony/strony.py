"""Which way do the surfaces of a world GLB look, seen by a player (Roblox draws no back faces)? Finds and turns what is
inside out: closed solids with a negative volume, and open shells of which only the back can be seen from outside (or from
within 9 studs, for rooms). A surface seen from both sides (a sheet of cloth, a leaf, a blade) stays, only listed.
   python3 strony.py [--list] [--shells] [--out DIR] [--json DIR] [--keep mesh,..] [--take why:mesh,.. | --only why:mesh,..] a.glb ..
Verdicts: closed (negative volume) and open (only the back is seen) are turned by default. low (back seen only from the side
or below), lined (a right surface close behind), under, double, look, both? and hidden? are only listed: look at them first
(porown.py), then name them with --take (the default ones and these) or --only (nothing but these). A roof's underside
just below its tiles is right as it is. --shells joins bodies cut by material and turns them whole.
--out writes the repaired copies there (only the changed files). Triangle count, names, materials, boxes and __ref stay.
ocenione.txt holds the options used for each model on 2026-12-25."""
import json, math, os, struct, sys
import bpy  # noqa: brings mathutils
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

NEAR = 9.0


class Glb:
    def __init__(self, path):
        self.b = bytearray(open(path, 'rb').read())
        self.n = struct.unpack('<I', self.b[12:16])[0]
        self.g = json.loads(self.b[20:20 + self.n])
        self.prims, self.at = [], []
        g = self.g
        par = {c: i for i, x in enumerate(g['nodes']) for c in x.get('children', [])}

        def local(x):
            if 'matrix' in x:
                return Matrix(np.array(x['matrix']).reshape(4, 4).T.tolist())
            q = x.get('rotation', [0, 0, 0, 1])
            return Matrix.LocRotScale(Vector(x.get('translation', [0, 0, 0])), Quaternion((q[3], *q[:3])),
                                      Vector(x.get('scale', [1, 1, 1])))
        self.uses = {}
        for x in g['nodes']:
            for p in g['meshes'][x['mesh']]['primitives'] if 'mesh' in x else ():
                for i in (p['indices'], p['attributes']['NORMAL']):
                    self.uses[i] = self.uses.get(i, 0) + 1
        for i, x in enumerate(g['nodes']):
            if 'mesh' not in x or '__ref' in x['name']:
                continue
            M, k = local(x), par.get(i)
            while k is not None:
                M, k = local(g['nodes'][k]) @ M, par.get(k)
            assert M.determinant() > 0, x['name'] + ': mirrored node'
            for p in g['meshes'][x['mesh']]['primitives']:
                P = self.view(p['attributes']['POSITION'], 3)
                W = P.astype(float) @ np.array(M.to_3x3()).T + np.array(M.translation)
                self.prims.append((x['name'], W, self.view(p['indices'], 3).copy(),
                                   self.view(p['attributes']['NORMAL'], 3).copy(), P.copy()))
                self.at.append(p)

    def view(self, i, k):
        a = self.g['accessors'][i]
        v = self.g['bufferViews'][a['bufferView']]
        assert 'sparse' not in a and 'byteStride' not in v
        t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]
        at = 28 + self.n + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(self.b, t, a['count'] * {'SCALAR': 1, 'VEC3': 3}[a['type']], at).reshape(-1, k)

    def save(self, changed, out):
        """Writes the turned faces back: in place, or as new data at the end where two meshes share one list."""
        g, new = self.g, bytearray()
        size = g['buffers'][0]['byteLength']
        start = 28 + self.n
        for m in sorted(changed):
            p, (_, _, F, N, _) = self.at[m], self.prims[m]
            for holder, key, A in ((p, 'indices', F), (p['attributes'], 'NORMAL', N)):
                i = holder[key]
                if self.uses[i] == 1:
                    self.view(i, 3)[:] = A
                    continue
                self.uses[i] -= 1
                raw = A.tobytes()
                new += bytes(-(size + len(new)) % 4)
                v = {k: q for k, q in g['bufferViews'][g['accessors'][i]['bufferView']].items() if k in ('buffer', 'target')}
                g['bufferViews'].append(dict(v, byteOffset=size + len(new), byteLength=len(raw)))
                a = {k: q for k, q in g['accessors'][i].items() if k != 'byteOffset'}
                g['accessors'].append(dict(a, bufferView=len(g['bufferViews']) - 1))
                holder[key] = len(g['accessors']) - 1
                self.uses[len(g['accessors']) - 1] = 1
                new += raw
        if not new:
            open(out, 'wb').write(self.b)
            return
        body = self.b[start:start + size] + new
        g['buffers'][0]['byteLength'] = len(body)
        body += bytes(-len(body) % 4)
        head = json.dumps(g, separators=(',', ':')).encode()
        head += b' ' * (-len(head) % 4)
        open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(body)) + struct.pack('<II', len(head), 0x4E4F534A)
                              + head + struct.pack('<II', len(body), 0x004E4942) + body)


def patches(P, F):
    """Faces joined over shared edges (corners welded by place) they run along in opposite ways, so every patch is wound one
    way throughout. Returns (face numbers, closed?) per patch."""
    _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    w = w.ravel()[F]
    par = list(range(len(F)))
    free = [0] * len(F)

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    edges = {}
    for f, (a, b, c) in enumerate(w.tolist()):
        if a == b or b == c or c == a:
            continue
        for u, v in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(u, v), max(u, v)), ([], []))[u > v].append(f)
    for up, down in edges.values():
        up, down = list(up), list(down)
        while up and down:      # two solids touching along an edge: each face to its nearest in the file
            i, j = min(((i, j) for i in up for j in down), key=lambda q: abs(q[0] - q[1]))
            up.remove(i)
            down.remove(j)
            par[find(i)] = find(j)
        for i in up + down:
            free[i] += 1
    out = {}
    for f in range(len(F)):
        out.setdefault(find(f), []).append(f)
    return [(np.array(v), not any(free[i] for i in v)) for v in out.values()]


def dirs(rng, n):
    """Ways to the eye: from deep below (only for what hangs high enough) to straight above, most of them low."""
    k = np.arange(n)
    el = np.radians(np.array([-12, 4, 12, 22, 35, 50, 68, -30, 14, -55])[k % 10])
    az = k * 2.399963 + rng.uniform(0, 6.28)
    return np.stack([np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)], 1)


def look(tree, q, d, res=None, side=1):
    """The first face on the way that the game draws for an eye out there: (its number, the way to it), (None, inf) if
    nothing. The backs on the way are not drawn, they go to `res`."""
    way, w = 0.0, Vector(d)
    while True:
        hit, n, i, dist = tree.ray_cast(q, w)
        if hit is None:
            return None, math.inf
        way += dist
        if n.dot(w) * side > 0:
            return i, way
        if res is not None:
            res.append((i, way))
        q = hit + w * 0.002
        way += 0.002


def open_air(tree, q, d):
    """An eye looking up along the ray, 3 over the ground (at most 60 away): does it stand under the sky or see the horizon?"""
    e = q + Vector(d) * min(60.0, max(1.0, (q.y - 3) / -d[1]))
    k = Vector((d[0], 0.05, d[2]))
    return any(look(tree, e, w)[0] is None for w in (Vector((0, 1, 0)), k, Vector((-k.z, 0.05, k.x)), Vector((k.z, 0.05, -k.x))))


def study(path, rays=300):
    G = Glb(path)
    V, T, offs = [], [], []
    for _, W, F, _, _ in G.prims:
        offs.append(len(T))
        T += (F.astype(int) + len(V)).tolist()
        V += W.tolist()
    tree = BVHTree.FromPolygons([Vector(p) for p in V], T, epsilon=0.0)
    Vn, Tn = np.array(V), np.array(T)
    tree_n = np.cross(Vn[Tn[:, 1]] - Vn[Tn[:, 0]], Vn[Tn[:, 2]] - Vn[Tn[:, 0]])
    tree_n /= np.maximum(np.linalg.norm(tree_n, axis=1), 1e-12)[:, None]
    rng = np.random.default_rng(5)
    res = []
    for m, (name, W, F, N, _) in enumerate(G.prims):
        F = F.astype(int)
        for faces, closed in patches(W, F):
            a, b, c = (W[F[faces, k]] for k in range(3))
            nn = np.cross(b - a, c - a)
            ar = np.linalg.norm(nn, axis=1)
            if ar.sum() < 1e-6:
                continue
            o = a.mean(0)
            vol = (np.cross(a - o, b - o) * (c - o)).sum() / 6
            size = np.ptp(np.concatenate([a, b, c]), axis=0)
            D = dirs(rng, rays)
            pick = rng.choice(len(faces), rays, p=ar / ar.sum())
            r = rng.uniform(0, 1, (rays, 2))
            r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
            pt = a[pick] + (b - a)[pick] * r[:, :1] + (c - a)[pick] * r[:, 1:]
            nu = nn[pick] / np.maximum(ar[pick], 1e-12)[:, None]
            s = (D * nu).sum(1)
            ff = [0, 0]
            nr = [0, 0]
            high, over, gaps = 0, {}, []
            for p, n, d, x in zip(pt, nu, D, s):
                if abs(x) < 0.12 or (d[1] < 0 and p[1] < -6 * d[1]):     # the eye would be in the ground
                    continue
                k = 0 if x > 0 else 1
                q = Vector(p + n * (0.012 if x > 0 else -0.012))
                through = []
                if k:       # seen past the backs the game leaves out
                    hit, dist = look(tree, q, d, through)
                else:       # the model as it was meant, every surface whole
                    _, _, hit, dist = tree.ray_cast(q, Vector(d))
                if hit is None and d[1] < 0 and not open_air(tree, q, d):
                    continue        # it got out through the open bottom of a hollow hill
                if hit is None:
                    ff[k] += 1
                    high += k and d[1] > 0.35
                    if k:       # what the game draws there now: a surface of the same slope close behind?
                        i, way = look(tree, Vector(p - d * 0.002), -d, None, -1)
                        g = way * abs(x)
                        gaps.append(g if i is not None and g < 1.5 and abs(tree_n[i] @ n) > 0.85 else 99)
                        for i in {i for i, way in through if way < 4}:
                            over[i] = over.get(i, 0) + 1
                    nr[k] += 1
                elif dist > NEAR:
                    nr[k] += 1
            res.append(dict(m=m, name=name, faces=faces, closed=closed, vol=vol, size=size, area=ar.sum() / 2,
                            far=[v / rays for v in ff], near=[v / rays for v in nr], at=pt.mean(0), high=high / rays, over=over,
                            gap=float(np.median(gaps)) if gaps else 99.0))
    whose = {}
    for i, r in enumerate(res):
        r['i'], r['why'] = i, verdict(r)
        for f in r['faces'].tolist():
            whose[offs[r['m']] + f] = i
    for i, r in enumerate(res):
        cover = {}      # the other back, close before this one, that would hide it once turned
        for f, n in r['over'].items():
            j = whose.get(f, i)
            if j != i and res[j]['why'] in ('open', 'look', 'closed'):
                cover[j] = cover.get(j, 0) + n / rays
        r['cover'] = [j for j, v in cover.items() if v > 0.3 * r['far'][1]]
        if r['why'] == 'open' and r['gap'] < 2:
            r['why'] = 'lined'       # a roof's underside (leave) or a mark lying on the ground (turn): look
        if r['why'] == 'open' and r['cover']:
            r['why'] = 'under'
    for i, r in enumerate(res):
        r['near_same'] = 0.0
        if r['why'] in ('open', 'low', 'look', 'lined'):          # another surface lies within 0.02 of it: turned it would flicker with that one
            _, W, F, _, _ = G.prims[r['m']]
            a, b, c = (W[F[r['faces'], k].astype(int)] for k in range(3))
            nn = np.cross(b - a, c - a)
            ar = np.linalg.norm(nn, axis=1)
            pick = rng.choice(len(a), 60, p=ar / ar.sum())
            w = rng.dirichlet((1, 1, 1), 60)
            pt = a[pick] * w[:, :1] + b[pick] * w[:, 1:2] + c[pick] * w[:, 2:]
            out = -nn[pick] / np.maximum(ar[pick], 1e-12)[:, None]
            own = set((offs[r['m']] + r['faces']).tolist())
            for p, d in zip(pt, out):
                for _, n, i, _ in tree.find_nearest_range(Vector(p), 0.02):
                    if i not in own and abs(n.dot(Vector(d))) > 0.98:
                        r['near_same'] += 1 / 60
                        break
            if r['near_same'] > 0.4:
                r['why'] = 'double'
    return G, res


def verdict(r):
    (ff, bf), (fn, bn) = r['far'], r['near']
    if r['closed'] and abs(r['vol']) > 1e-6:
        if r['vol'] > 0:
            return ''
        return 'room?' if fn > 0.1 and fn > 2 * bn else 'closed'
    if r['size'].max() < 1e-3:
        return ''
    if bf > 0.03 and ff < 0.15 * bf:
        if r['high'] < 0.01:
            return 'low'        # only from the side: an underside, or a hidden rock seen through the open rim of a relief
        return 'open' if fn < 0.6 * bn else 'look'
    if bn > 0.08 and fn < 0.1 * bn and ff <= bf:
        return 'hidden?'        # a room, or only the hollow inside of a hill
    if bf > 0.05 and ff < 0.6 * bf:
        return 'both?'
    return ''


def turn(G, r):
    name, W, F, N, P = G.prims[r['m']]
    F[r['faces']] = F[r['faces']][:, [0, 2, 1]]


def against(G, prims):
    """Faces whose corner normals point to their back (they would be shaded black)."""
    n = 0
    for m in prims:
        _, _, F, N, P = G.prims[m]
        Q = P[F.astype(int)].astype(float)
        k = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
        n += int(((k[:, None] * N[F.astype(int)]).sum(2) < -1e-6).any(1).sum())
    return n


def fix_normals(G, prims):
    for m in sorted(prims):
        _, _, F, N, P = G.prims[m]
        Q = P[F.astype(int)].astype(float)
        k = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
        tot = np.zeros((len(P), 3))
        for c in range(3):
            np.add.at(tot, F[:, c].astype(int), k)
        N[(tot * N).sum(1) < 0] *= -1
    return against(G, prims)


def shells(G, res):
    """Bodies made of several materials (a cliff of rock and turf): joined over the meshes, turned whole when a quarter of
    their surface is judged inside out and their volume is negative."""
    P, F, own, n = [], [], [], 0
    for m, (_, W, f, _, _) in enumerate(G.prims):
        P.append(W)
        F.append(f.astype(int) + n)
        own += [(m, i) for i in range(len(f))]
        n += len(W)
    P, F = np.concatenate(P), np.concatenate(F)
    k = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    a = np.linalg.norm(k, axis=1) / 2
    bad = {(r['m'], f) for r in res if r['why'] in ('open', 'look', 'under', 'lined', 'low', 'closed') for f in r['faces'].tolist()}
    out = []
    for fs, _ in patches(P, F):
        if sum(a[f] for f in fs if own[f] in bad) < 0.25 * a[fs].sum() or a[fs].sum() < 20:
            continue
        o = P[F[fs]].reshape(-1, 3).mean(0)
        if (k[fs] * (P[F[fs, 0]] - o)).sum() < 0:
            by = {}
            for f in fs:
                by.setdefault(own[f][0], []).append(own[f][1])
            out += [dict(m=m, name=G.prims[m][0], faces=np.array(v), why='shell', far=(0, 1), i=-1) for m, v in by.items()]
    return out


if __name__ == '__main__':
    A = sys.argv[1:]

    def opt(n, d=None):
        if n in A:
            i = A.index(n)
            v = A[i + 1]
            del A[i:i + 2]
            return v
        return d
    js = opt('--json')
    out, keep, only = opt('--out'), (opt('--keep') or '-').split(','), opt('--only')
    whole = '--shells' in A
    A = [a for a in A if a != '--shells']
    take = ((opt('--take') or '-') + ',' + (only or '-')).split(',')        # judged after a look at the pictures
    lst = '--list' in A
    A = [a for a in A if a != '--list']
    for path in A:
        G, res = study(path)
        per, bad = {}, []
        for r in res:
            if r['why']:
                per.setdefault(r['why'], {}).setdefault(r['name'], []).append(r)
            if ((only is None and r['why'] in ('closed', 'open')) or r['why'] + ':' + r['name'].split('__')[0] in take) and r['name'] not in keep:
                bad.append(r)
        if whole:
            bad = [r for r in bad if r['why'] != 'open' or r['why'] + ':' + r['name'].split('__')[0] in take]
            more = shells(G, res)
            hit = {(r['m'], f) for r in more for f in r['faces'].tolist()}
            for r in bad:
                r['faces'] = np.array([f for f in r['faces'].tolist() if (r['m'], f) not in hit], int)
            bad = [r for r in bad if len(r['faces'])] + more
        print('## %s  patches %d  to turn %d (%d tris), seen from outside %d' % (
            os.path.basename(path), len(res), len(bad), sum(len(r['faces']) for r in bad),
            sum(r['far'][1] > 0.03 for r in bad)))
        for w, d in per.items():
            for n, rs in d.items():
                print('   %-9s %-34s %4d  tris %5d  area %8.1f  seen %.2f  gap %.2f  biggest %s' % (
                    w, n, len(rs), sum(len(r['faces']) for r in rs), sum(r['area'] for r in rs),
                    sum(r['area'] * r['far'][1] for r in rs) / sum(r['area'] for r in rs),
                    float(np.median([r['gap'] for r in rs])), np.round(max(rs, key=lambda r: r['area'])['size'], 1).tolist()))
                if lst:
                    for r in sorted(rs, key=lambda r: -r['area'])[:12]:
                        print('        #%d tris %d size %s at %s far %.2f/%.2f near %.2f/%.2f high %.2f gap %.2f %s %s' % (
                            r['i'], len(r['faces']), np.round(r['size'], 2).tolist(), np.round(r['at'], 1).tolist(),
                            *r['far'], *r['near'], r['high'], r['gap'], 'closed' if r['closed'] else '', 'under %s' % r['cover'] if r['why'] == 'under' else ''))
        if js:
            json.dump([dict(i=r['i'], m=r['m'], name=r['name'], why=r['why'], area=r['area'], gap=r['gap'], seen=r['far'][1], faces=r['faces'].tolist())
                       for r in res if r['why'] and r['why'] not in ('both?', 'hidden?')], open(os.path.join(js, os.path.basename(path) + '.json'), 'w'))
        if out and bad:
            was = against(G, {r['m'] for r in bad})
            for r in bad:
                turn(G, r)
            odd = fix_normals(G, {r['m'] for r in bad})
            G.save({r['m'] for r in bad}, os.path.join(out, os.path.basename(path)))
            print('   written; faces against their normals: %d -> %d' % (was, odd))
        sys.stdout.flush()
