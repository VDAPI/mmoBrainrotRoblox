"""Measures the dragon (postac.pet_smok): triangles by part, size, and what the game's own flight does to it: how much of the
harness, the wings' skins and the ribs sinks into the body, and how far the skins leave their ribs.

  python smok_qa.py --out DIR --frames DIR        (frames: pet_dragon_<scenario>.json of qa_motion.luau)"""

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
import spec_dragon as sd  # noqa: E402
from plansza_sowa import pose  # noqa: E402
from sowa_qa import inside  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--frames', required=True)
    a = ap.parse_args()
    spec = sd.SPEC
    res = cr.build(spec, a.out, preview=False)
    pet, arm = res['pet'], res['arm']
    part, gid = spec.rest['part'], spec.rest['gid']
    faces = [tuple(p.vertices) for p in pet.data.polygons]
    fp = part[[f[0] for f in faces]]
    skin = [f for f, p in zip(faces, fp) if p == 0]
    wing = (part == sd.SKINW) & (gid < 100)
    # the skins' last strip lies on the flank on purpose: only what is out on the wing counts
    root = max(abs(spec.wing(1)['root'][0]), 0.3) / spec.GAME * 1.0
    groups = {'blona': wing & (np.abs(spec.rest['co'][:, 0]) > root), 'osprzet': np.isin(part, (sd.LEATHER, sd.METAL)),
              'zebra': (part == sd.RIB) & (gid > 0)}

    def state():
        dg = bpy.context.evaluated_depsgraph_get()
        co = pk.coords(pet.evaluated_get(dg)) * spec.GAME
        tree = BVHTree.FromPolygons([tuple(c) for c in co], skin)
        sunk = {}
        for name, m in groups.items():
            ix = np.nonzero(m)[0]
            deep = np.zeros(len(ix))
            for j, i in enumerate(ix):
                dist = tree.find_nearest(Vector(co[i]))[3]
                if dist > 0.02 and inside(tree, Vector(co[i])):
                    deep[j] = dist
            sunk[name] = (int((deep > 0).sum()), len(ix), float(deep.max()))
        return co, sunk

    r = {'trojkaty': len(faces), 'limit_trojkatow': 8000, 'wariant': spec.VARIANT,
         'czesci': {sd.NAMES[k]: int((fp == k).sum()) for k in np.unique(fp)},
         'wymiary_studs_w_grze_szer_wys_dl': [round(v * spec.GAME, 2) for v in res['dump']['size']], 'skala_w_grze': spec.GAME,
         'kosci': len(res['dump']['bones']), 'glb_KB': os.path.getsize(res['glb']) // 1024, 'atlas': 1024, 'pozy': {}}

    def add(name, results):
        r['pozy'][name] = {'klatek': len(results), 'szerokosc': round(max(float(np.ptp(c[:, 0])) for c, _ in results), 2)}
        for g in groups:
            n, of, deep = max((s[g] for _, s in results), key=lambda q: q[0])
            r['pozy'][name][g + '_w_ciele'] = f'{n}/{of}, najglebiej {deep:.3f}'

    add('spoczynek', [state()])
    for path in sorted(glob.glob(f'{a.frames}/{spec.ID}_*.json')):
        data = json.load(open(path))
        rs = []
        for fr in data['frames']:
            pose(arm, fr)
            rs.append(state())
        add(data['scenario'], rs)
    json.dump(r, open(os.path.join(a.out, 'pomiary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(r, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
