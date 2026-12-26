"""Builds the wolves and measures them (postac.pet_wilk): triangles by part, size, and what the game's motion does to
the gear and the fur: sinking into the skin, skin through the plates, anything under the ground (the paws apart).

  python wolf_qa.py --out DIR --frames DIR   (frames: <model>_<scenario>_qa.json of qa_motion.luau, many times)"""

import argparse
import glob
import json
import os
import sys

import bpy  # noqa: F401
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creature as cr  # noqa: E402
import petkit as pk  # noqa: E402
import spec_wolf as sw  # noqa: E402
from plansza_wilk import pose  # noqa: E402

NAMES = {0: 'cialo', 1: 'oczy', 2: 'powieki', sw.LOCK: 'futro', sw.LEATHER: 'skora', sw.METAL: 'metal', sw.ICE: 'lod',
         sw.CLOTH: 'tkanina', sw.CLAW: 'pazury', sw.GEM: 'kamien'}
PAWS = ('PawL', 'PawR', 'FootL', 'FootR')
GEAR = (sw.LEATHER, sw.METAL, sw.ICE, sw.GEM)


DIRS = [Vector(d).normalized() for d in ((0.31, 0.22, 0.92), (-0.83, 0.41, 0.37), (0.12, -0.94, 0.33))]


def inside(tree, q):
    """Whether q lies inside the closed skin: an odd number of crossings for most of three rays (the nearest face's
    normal alone lies at creases)."""
    votes = 0
    for d in DIRS:
        o, n = q, 0
        while n < 40:
            hit = tree.ray_cast(o, d)[0]
            if hit is None:
                break
            n += 1
            o = hit + d * 1e-5
        votes += n % 2
    return votes >= 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--frames', required=True)
    a = ap.parse_args()
    report = {}
    for spec in sw.SPECS:
        res = cr.build(spec, a.out, preview=False)
        pet, arm = res['pet'], res['arm']
        part, lk, skirt = spec.rest[1], spec.rest[2], spec.rest[3] < -0.5
        faces = [tuple(p.vertices) for p in pet.data.polygons]
        fp = part[[f[0] for f in faces]]
        body = [f for f, p in zip(faces, fp) if p == 0]
        # the plates' visible faces, the locks' free length (their roots are sunk in the skin on purpose)
        plates = np.array([f for f, p in zip(faces, fp) if p == sw.LEATHER and not skirt[list(f)].any()])
        fur = np.array([f for f, p in zip(faces, fp) if p == sw.LOCK and lk[list(f)].min() > 0.2], dtype=int).reshape(-1, 3)
        gear = np.nonzero(np.isin(part, GEAR))[0]
        inner = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)]) / np.array([[3], [6], [6], [6]])
        paws = {b: [v.index for v in pet.data.vertices if any(e.group == pet.vertex_groups[b].index and e.weight > 0.5
                                                              for e in v.groups)] for b in PAWS}

        def through(tree, co, tris, deep=0.004):
            """Which of the triangles lie under the skin at one of their inner points."""
            pts = np.einsum('kj,njx->nkx', inner, co[tris])
            out = np.zeros(len(tris), dtype=bool)
            for i, row in enumerate(pts):
                for q in row:
                    p, n, _, dist = tree.find_nearest(Vector(q))
                    if (Vector(q) - p).dot(n) < 0 and dist > deep and inside(tree, Vector(q)):
                        out[i] = True
                        break
            return out

        def state():
            dg = bpy.context.evaluated_depsgraph_get()
            co = pk.coords(pet.evaluated_get(dg))
            tree = BVHTree.FromPolygons([tuple(c) for c in co], body)
            sd = []
            for i in gear:
                p, n, _, dist = tree.find_nearest(Vector(co[i]))
                sd.append(dist if (Vector(co[i]) - p).dot(n) >= 0 or not inside(tree, Vector(co[i])) else -dist)
            return co, np.array(sd), through(tree, co, plates), through(tree, co, fur, 0.012)

        folded = set()  # the locks whose free length goes under the skin while it sits or stands (spec SKIP)
        co, sd0, th0, fu0 = state()
        r = {'trojkaty': len(faces), 'czesci': {NAMES[k]: int((fp == k).sum()) for k in np.unique(fp)},
             'wymiary_studs_szer_wys_dl': res['dump']['size'], 'kosci': len(res['dump']['bones']),
             'glb_KB': os.path.getsize(res['glb']) // 1024, 'atlas': 1024, 'spoczynek_cialo_przez_plyty': f'{int(th0.sum())}/{len(plates)}',
             'spoczynek_futro_w_ciele': f'{int(fu0.sum())}/{len(fur)}', 'ruch': {}}
        for path in sorted(glob.glob(f'{a.frames}/{spec.ID}_*_qa.json')):
            data = json.load(open(path))
            low, sunk, deep, th, fu = 9.0, 0, 0.0, 0, 0
            paw = {b: 9.0 for b in PAWS}
            for fr in data['frames']:
                pose(arm, fr)
                co, sd, t, f = state()
                low = min(low, float(co[:, 2].min()))
                new = (sd0 > 0.01) & (sd < -0.02)
                sunk = max(sunk, int(new.sum()))
                deep = min(deep, float(sd[new].min()) if new.any() else 0.0)
                th = max(th, int(t.sum()))
                fu = max(fu, int((f & ~fu0).sum()))
                if data['scenario'] in ('sit', 'stand'):
                    folded |= {int(spec.rest[4][q[0]]) for q in fur[f & ~fu0]}
                for b, ix in paws.items():
                    paw[b] = min(paw[b], float(co[ix, 2].min()))
            r['ruch'][data['scenario']] = {'klatek': len(data['frames']), 'najnizszy_punkt': round(low, 3),
                                           'wierzcholki_osprzetu_w_ciele': f'{sunk}/{len(gear)}',
                                           'najglebiej': round(deep, 3), 'plyty_przebite': f'{th}/{len(plates)}',
                                           'futro_w_ciele_nowe': f'{fu}/{len(fur)}',
                                           'lapy_najnizej': round(min(paw.values()), 3)}
        r['kepki_w_ciele_w_siadzie'] = sorted(folded)
        report[spec.ID] = r
        print(json.dumps({spec.ID: r}, indent=1, ensure_ascii=False))
    json.dump(report, open(os.path.join(a.out, 'pomiary.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
