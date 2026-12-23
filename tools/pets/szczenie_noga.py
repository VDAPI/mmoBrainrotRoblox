"""How thick a pup's legs stay in the game's motion (postac.pet_szczenie v4): the width across the forearm and the shank
at stations along them, in every frame where the joint folds further than at rest, as a share of the width at rest.
At a joint it is the leg's side silhouette, between the joints the ring of skin that sits there at rest. The elbow itself
is left out: there the leg runs into the trunk.

  python szczenie_noga.py DIR   (the GLBs and <model>_{walk,jog,trot,run}_qa.json; writes DIR/leg.json)"""

import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import petkit as pk  # noqa: E402
from plansza_wilk import load, pose, scene  # noqa: E402

LEGS = ((('Arm', 'Fore', 'Wrist'), (0.25, 0.5, 0.75, 1)), (('Thigh', 'Shin', 'Hock'), (0, 0.65, 0.8, 1)))


def unit(v):
    return v / np.linalg.norm(v)


def axis(B, s, bones, t):
    """The leg's middle point at station t of its middle bone, its direction there, the way across it."""
    a, b, c = (B[x + s] for x in bones)
    d0, d1, d2 = (unit(q[1] - q[0]) for q in (a, b, c))
    w = min(abs(t - 0.5), 0.5)
    d = unit(d1 * (1 - w) + (d0 if t < 0.5 else d2) * w)
    return b[0] + (b[1] - b[0]) * t, d, unit(np.cross((1, 0, 0), d))


def bends(B):
    out = {}
    for s in 'LR':
        for bones, _ in LEGS:
            d = [unit(B[x + s][1] - B[x + s][0]) for x in bones]
            for i in (0, 1):
                out[bones[1] + s, bool(i)] = float(np.degrees(np.arccos(np.clip(d[i] @ d[i + 1], -1, 1))))
    return out


def silhouette(tri, p, d, n):
    """The unbroken stretch of the triangles' side view across the line through p."""
    T = tri - p
    h, x = T @ d, T @ n
    ends = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        c = h[:, a] * h[:, b] < 0
        q = np.full(len(h), np.nan)
        q[c] = x[c, a] + (x[c, b] - x[c, a]) * h[c, a] / (h[c, a] - h[c, b])
        ends.append(q)
    ends = np.array(ends)
    ends = ends[:, ~np.isnan(ends).all(axis=0)]
    iv = np.stack([np.nanmin(ends, axis=0), np.nanmax(ends, axis=0)], axis=1)
    iv = iv[np.argsort(iv[:, 0])]
    lo, hi = iv[0]
    for a, b in iv[1:]:
        if a > hi + 1e-3:
            if lo <= 0 <= hi:
                break
            lo, hi = a, b
        else:
            hi = max(hi, b)
    return hi - lo


def main():
    D, report = sys.argv[1], {}
    for model in ('pet_pup_snow', 'pet_pup_wolf'):
        scene(1)
        _, arm = load(f'{D}/{model}.glb')
        pet = max((o for o in bpy.data.objects if o.type == 'MESH' and '__' not in o.name), key=lambda o: len(o.data.vertices))
        names = [g.name for g in pet.vertex_groups]
        W = np.zeros((len(pet.data.vertices), len(names)))
        for v in pet.data.vertices:
            for g in v.groups:
                W[v.index, g.group] = g.weight

        def state():
            co = pk.coords(pet.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            mw = arm.matrix_world
            return co, {b.name: (np.array(mw @ b.head), np.array(mw @ b.tail)) for b in arm.pose.bones}

        co, B = state()
        E = np.array([tuple(e.vertices) for e in pet.data.edges])
        F = np.array([tuple(q.vertices) for q in pet.data.polygons])
        rings = {}
        for s in 'LR':
            for bones, stations in LEGS:
                own = W[:, [names.index(x + s) for x in bones]].sum(axis=1)
                for t in stations:
                    p, d, _ = axis(B, s, bones, t)
                    h, near = (co - p) @ d, (np.linalg.norm(co - p, axis=1) < 0.2) & (own > 0.6)
                    g = E[near[E].all(axis=1) & (h[E[:, 0]] * h[E[:, 1]] < 0)]
                    k = (h[g[:, 0]] / (h[g[:, 0]] - h[g[:, 1]]))[:, None]
                    rings[bones[1] + s, t] = (g, k, bones, s, F[(own > 0.25)[F].any(axis=1)])

        def widths(co, B):
            out = {}
            for key, (g, k, bones, s, faces) in rings.items():
                p, d, n = axis(B, s, bones, key[1])
                out[key] = silhouette(co[faces], p, d, n) if key[1] in (0, 1) else \
                    np.ptp((co[g[:, 0]] * (1 - k) + co[g[:, 1]] * k) @ n)
            return out

        rest, bent, best = widths(co, B), bends(B), {}
        for sc in ('walk', 'jog', 'trot', 'run'):
            for i, fr in enumerate(json.load(open(f'{D}/{model}_{sc}_qa.json'))['frames']):
                pose(arm, fr)
                co, B = state()
                now = bends(B)
                for key, w in widths(co, B).items():
                    at = key[0], key[1] > 0.5
                    if now[at] > bent[at] + 10 and w / rest[key] < best.get(key, (9,))[0]:
                        best[key] = (round(float(w / rest[key]), 2), sc, i)
        for (bone, t), v in best.items():
            print(model, bone, t, *v)
        report[model] = {'przedramie_min': min(v[0] for (b, _), v in best.items() if b.startswith('Fore')),
                         'podudzie_min': min(v[0] for (b, _), v in best.items() if b.startswith('Shin'))}
    print(report)
    json.dump(report, open(f'{D}/leg.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
