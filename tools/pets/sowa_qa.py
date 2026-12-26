"""Builds an owl (`--pet nightowl|owl`) and measures it (postac.pet_nocna_sowa, postac.pet_sowa): triangles by part, size, and what the game's motion and
the perch do to it: feathers and gear sinking into the skin, body feathers standing out through a folded wing.

  python sowa_qa.py --pet owl --out DIR --frames DIR        (frames: <pet id>_<scenario>.json of qa_motion.luau)"""

import argparse
import glob
import importlib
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
import spec_nightowl as sn  # noqa: E402
from plansza_sowa import perch, pose  # noqa: E402

NAMES = {0: 'cialo', 1: 'oczy', 2: 'powieki', sn.FEATHER: 'piora', sn.LEATHER: 'skora', sn.METAL: 'metal',
         sn.PAPER: 'papier', sn.CLAW: 'szpony'}
DIRS = [Vector(d).normalized() for d in ((0.31, 0.22, 0.92), (-0.83, 0.41, 0.37), (0.12, -0.94, 0.33))]


def inside(tree, q):
    """Whether q lies inside the closed skin: an odd number of crossings for most of three rays."""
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
    ap.add_argument('--pet', default='nightowl')
    a = ap.parse_args()
    spec = importlib.import_module(f'spec_{a.pet}').SPEC
    res = cr.build(spec, a.out, preview=False)
    pet, arm = res['pet'], res['arm']
    part, gid, t = spec.rest['part'], spec.rest['gid'], spec.rest['t']
    faces = [tuple(p.vertices) for p in pet.data.polygons]
    fp = part[[f[0] for f in faces]]
    cls = np.array([-1] + [fe['cls'] for fe in spec.fe])[np.where(part == sn.FEATHER, np.clip(gid, 0, None), 0)]
    skin = [f for f, p in zip(faces, fp) if p == 0]
    wing = np.isin(cls, (sn.PRIM, sn.SEC, sn.COV))
    flight = [f for f in faces if wing[f[0]]]
    free = t > 0.4  # past the root, which is sunk on purpose
    groups = {'piora_skrzydla': wing & free, 'piora_ciala': np.isin(cls, (sn.BODY, sn.BREAST, sn.HEAD, sn.LEG)) & free,
              'osprzet': np.isin(part, (sn.LEATHER, sn.METAL, sn.PAPER))}
    over = np.array([False] + [fe['root'] == 2 for fe in spec.fe])[np.where(part == sn.FEATHER, np.clip(gid, 0, None), 0)]
    fur = np.nonzero(np.isin(cls, (sn.BODY, sn.BREAST)) & free & ~over)[0]  # (the scapulars lie over the wing on purpose)

    def state(folded):
        dg = bpy.context.evaluated_depsgraph_get()
        co = pk.coords(pet.evaluated_get(dg)) * spec.GAME
        tree = BVHTree.FromPolygons([tuple(c) for c in co], skin)
        sunk = {}
        for name, m in groups.items():
            ix = np.nonzero(m)[0]
            deep = np.zeros(len(ix))
            for j, i in enumerate(ix):
                dist = tree.find_nearest(Vector(co[i]))[3]
                if dist > 0.012 and inside(tree, Vector(co[i])):
                    deep[j] = dist
            sunk[name] = (int((deep > 0).sum()), len(ix), float(deep.max()))
        out = 0
        if folded:  # body feathers whose point lies outside the wing that covers them
            w = BVHTree.FromPolygons([tuple(c) for c in co], flight)
            for i in fur:
                o = Vector((0, co[i][1] * 0.3, co[i][2]))
                d = Vector(co[i]) - o
                hit = w.ray_cast(o, d.normalized(), d.length - 0.02)[0]
                out += hit is not None
        return co, sunk, out

    r = {'trojkaty': len(faces), 'limit_trojkatow': 7000,
         'czesci': {NAMES[k]: int((fp == k).sum()) for k in np.unique(fp)}, 'pior': len(spec.fe),
         'wymiary_studs_w_grze_szer_wys_dl': [round(v * spec.GAME, 2) for v in res['dump']['size']], 'skala_w_grze': spec.GAME, 'kosci': len(res['dump']['bones']),
         'glb_KB': os.path.getsize(res['glb']) // 1024, 'atlas': 1024, 'pozy': {}}

    def add(name, results):
        r['pozy'][name] = {'klatek': len(results), 'najnizszy_punkt': round(min(float(c[:, 2].min()) for c, _, _ in results), 3)}
        for g in groups:
            n, of, deep = max((s[g] for _, s, _ in results), key=lambda q: q[0])
            r['pozy'][name][g + '_w_ciele'] = f'{n}/{of}, najglebiej {deep:.3f}'
        if name == 'siad':
            r['pozy'][name]['piora_ciala_przez_skrzydlo'] = f'{results[0][2]}/{len(fur)}'

    add('spoczynek', [state(False)])
    for path in sorted(glob.glob(f'{a.frames}/{spec.ID}_*.json')):
        data = json.load(open(path))
        rs = []
        for fr in data['frames']:
            pose(arm, fr)
            rs.append(state(False))
        add('lot_' + data['scenario'], rs)
    perch(arm, spec)
    add('siad', [state(True)])
    json.dump(r, open(os.path.join(a.out, 'pomiary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(r, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
