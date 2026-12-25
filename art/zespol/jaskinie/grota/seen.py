"""R09: drops the faces of a model no player ever sees: python3 build.py --seen <view.json> [names]. The view is the bare cave (lune run
tools/maps/caveview.luau frostpeak_grotto view.json 1). Eyes stand on every open spot of the halls, from the knee to the ceiling; a face stays when
its front is seen from one of them in any place the model stands in (place.json). A model that moves has to be built again."""
import json, math, os, re, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../../../..')
sys.path.insert(0, os.path.join(HERE, '../../miasto/okna'))
from odwroc import closed  # noqa: E402
from sprawdz_belki import judge, pieces  # noqa: E402
SHEETS = tuple(re.findall(r'^\t\t"(cave_grotto_\w+)"', open(os.path.join(ROOT, 'tools/studio/sort_imports.luau')).read(), re.M))


def turn_out(G):
    """the closed bodies that came inside out the right way round, as cave_models.py does it: once a body is open it cannot tell"""
    for m, (v, f) in G.items():
        T, of_ = [], {}
        for k, (g, _) in enumerate(f):
            for i in range(1, len(g) - 1):
                T.append((g[0], g[i], g[i + 1])); of_[T[-1]] = k
        P = np.array([tuple(x) for x in v]); bad = set()
        for t in pieces(P, np.array(T)):
            if closed(P, t) and judge(P, t) < 0 and np.ptp(P[t.ravel()], axis=0).min() >= .05:
                bad.update(of_[tuple(x)] for x in t.tolist())
        G[m] = (v, [(tuple(reversed(g)), s) if k in bad else (g, s) for k, (g, s) in enumerate(f)])


class Eyes:
    def __init__(s, path):
        D = json.load(open(path)); s.half, s.st = D['half'], D['step']; F = np.array([[np.nan if v is False or v is None else v for v in r] for r in D['floor']], float); C = np.array([[np.nan if v is False or v is None else v for v in r] for r in D['ceiling']], float)
        s.open = np.nan_to_num(C - F, nan=0) > 6; near = s.open.copy()  # sight goes two studs into the rock: the game's walls are not exactly these
        for _ in range(2):
            n = near.copy(); n[1:] |= near[:-1]; n[:-1] |= near[1:]; n[:, 1:] |= near[:, :-1]; n[:, :-1] |= near[:, 1:]; near = n
        free = s.open.copy()  # nobody stands within three studs of a wall: there the models are
        for _ in range(max(1, int(round(3 / s.st)))):
            n = free.copy(); n[1:] &= free[:-1]; n[:-1] &= free[1:]; n[:, 1:] &= free[:, :-1]; n[:, :-1] &= free[:, 1:]; free = n
        s.near = near; E = []; k = max(1, int(round(6 / s.st)))
        for j in range(0, F.shape[0], k):
            for i in range(0, F.shape[1], k):
                if free[j, i] and C[j, i] - F[j, i] > 7:
                    x, z = -s.half + i * s.st, -s.half + j * s.st; top = min(C[j, i] - 1.5, F[j, i] + 34); E += [(x, -z, h) for h in F[j, i] + np.array((2, 6, 12, 19, 27, 34)) if h <= top]
        s.E = np.array(E); s.place = json.load(open(os.path.join(HERE, 'place.json')))

    def sight(s, eyes, at):
        """which eyes look at the place `at` (x, y) without a wall between: along the ground plan, the last 9 studs do not count"""
        d = np.hypot(eyes[:, 0] - at[0], eyes[:, 1] - at[1]); ok = d < 260
        for t in np.linspace(0, 1, 60):
            p = eyes[:, :2] + (np.array(at) - eyes[:, :2]) * t; i = np.clip(np.rint((p[:, 0] + s.half) / s.st).astype(int), 0, s.near.shape[1] - 1); j = np.clip(np.rint((-p[:, 1] + s.half) / s.st).astype(int), 0, s.near.shape[0] - 1)
            ok &= s.near[j, i] | (d * (1 - t) < 9)
        return ok

    def local(s, glb):
        """the eyes round every placement of the model, in the model's own axes"""
        out = []
        for e in s.place:
            if not e['glb'].endswith(glb + '.glb'):
                continue
            x, y, z = e['p']; k = e['s'] if isinstance(e['s'], list) else [e['s']] * 3; a = math.radians(e['rot']); c, n = math.cos(a), math.sin(a)
            wide = 12; ok = np.zeros(len(s.E), bool)
            for q in (-wide, 0, wide):  # its left, middle and right
                ok |= s.sight(s.E, (x + c * q, -z + n * q))
            ok |= '_ground_' in glb  # made for its place, all over the map
            P = s.E[ok] - np.array((x, -z, y)); out.append(np.stack([(P[:, 0] * c + P[:, 1] * n) / k[0], (-P[:, 0] * n + P[:, 1] * c) / k[1], P[:, 2] / k[2]], 1))
        return np.concatenate(out) if out else np.zeros((0, 3))


def cull(G, NR, glb, eyes, mats):
    E = eyes.local(glb)
    if not len(E):
        print('  not placed, whole:', glb); return
    q = np.random.default_rng(5); E = E[q.permutation(len(E))[:6000]]; V, F, W = [], [], []
    for m, (v, f) in G.items():
        o = len(V); V += [Vector(p) for p in v]
        for k, (g, _) in enumerate(f):
            F.append(tuple(i + o for i in g)); W.append((m, k))
    glass = {k for k, (m, _) in enumerate(W) if mats[m][1] == 'Glass'}; tree = BVHTree.FromPolygons(V, [g for k, g in enumerate(F) if k not in glass]); gone = {}
    for g, (m, k) in zip(F, W):
        P = [V[i] for i in g]; c = sum(P, Vector()) / len(P); n = Vector()
        for i in range(1, len(P) - 1):
            n += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if n.length < 1e-7 or mats[m][1] == 'Glass':
            continue
        n.normalize(); r = E - np.array(c); d = r @ np.array(n) / (np.linalg.norm(r, axis=1) + 1e-6); two = mats[m][1] == 'Fabric' or f'{glb}_{m}'.startswith(SHEETS); seen = False
        S = [c] + [c.lerp(p, .93) for p in P] + [c.lerp((p + P[i - 1]) / 2, .8) for i, p in enumerate(P)]
        for i in np.nonzero(np.abs(d) > .0 if two else d > -.04)[0][:260]:
            e = Vector(E[i]); side = 1 if d[i] > 0 or not two else -1
            for p in S if len(S) < 8 else S[:8]:
                a = p + n * .03 * side; t = e - a; L = t.length
                if tree.ray_cast(a, t / L, L)[0] is None:
                    seen = True; break
            if seen:
                break
        if not seen:
            gone.setdefault(m, set()).add(k)
    for m, ks in gone.items():
        v, f = G[m]; f = [x for k, x in enumerate(f) if k not in ks]; used = sorted({i for g, _ in f for i in g}); at = {i: j for j, i in enumerate(used)}
        G[m] = ([v[i] for i in used], [(tuple(at[i] for i in g), s) for g, s in f])
        if m in NR:
            NR[m] = {at[i]: x for i, x in NR[m].items() if i in at}
    for m in [m for m, (_, f) in G.items() if not f]:
        del G[m]
