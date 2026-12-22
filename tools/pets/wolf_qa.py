"""Builds the wolves and measures them (postac.pet_wilk): triangles by part, size, and what the game's motion does to
the gear: sinking into the skin, skin through the plates, anything under the ground.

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
GEAR = (sw.LEATHER, sw.METAL, sw.ICE, sw.GEM)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--frames', required=True)
    a = ap.parse_args()
    report = {}
    for spec in sw.SPECS:
        res = cr.build(spec, a.out, preview=False)
        pet, arm = res['pet'], res['arm']
        part = spec.rest[1]
        faces = [tuple(p.vertices) for p in pet.data.polygons]
        fp = part[[f[0] for f in faces]]
        body = [f for f, p in zip(faces, fp) if p == 0]
        plates = [f for f, p in zip(faces, fp) if p == sw.LEATHER]
        gear = np.nonzero(np.isin(part, GEAR))[0]

        def state():
            dg = bpy.context.evaluated_depsgraph_get()
            co = pk.coords(pet.evaluated_get(dg))
            tree = BVHTree.FromPolygons([tuple(c) for c in co], body)
            sd = []
            for i in gear:
                p, n, _, dist = tree.find_nearest(Vector(co[i]))
                sd.append(dist if (Vector(co[i]) - p).dot(n) >= 0 else -dist)
            through = 0
            for f in plates:
                p = [Vector(co[i]) for i in f]
                n = (p[1] - p[0]).cross(p[2] - p[0])
                if n.length > 1e-9 and tree.ray_cast(sum(p, Vector()) / 3, n.normalized(), 0.12)[0] is not None:
                    through += 1
            return co, np.array(sd), through

        co, sd0, th0 = state()
        r = {'trojkaty': len(faces), 'czesci': {NAMES[k]: int((fp == k).sum()) for k in np.unique(fp)},
             'wymiary_studs_szer_wys_dl': res['dump']['size'], 'kosci': len(res['dump']['bones']),
             'glb_KB': os.path.getsize(res['glb']) // 1024, 'atlas': 1024, 'spoczynek_skora_przez_plyty': th0, 'ruch': {}}
        for path in sorted(glob.glob(f'{a.frames}/{spec.ID}_*_qa.json')):
            data = json.load(open(path))
            low, sunk, deep, th = 9.0, 0, 0.0, 0
            for fr in data['frames']:
                pose(arm, fr)
                co, sd, t = state()
                low = min(low, float(co[:, 2].min()))
                new = (sd0 > 0.01) & (sd < -0.02)
                sunk = max(sunk, int(new.sum()))
                deep = min(deep, float(sd[new].min()) if new.any() else 0.0)
                th = max(th, t - th0)
            r['ruch'][data['scenario']] = {'klatek': len(data['frames']), 'najnizszy_punkt': round(low, 3),
                                           'wierzcholki_osprzetu_w_ciele': f'{sunk}/{len(gear)}',
                                           'najglebiej': round(deep, 3), 'plyty_przebite_nowe': f'{th}/{len(plates)}'}
        report[spec.ID] = r
        print(json.dumps({spec.ID: r}, indent=1, ensure_ascii=False))
    json.dump(report, open(os.path.join(a.out, 'pomiary.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
