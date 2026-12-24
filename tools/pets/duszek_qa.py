"""Measures the wisp (postac.pet_duszek): triangles by part, bones, size, and what the game's own motion does to it: how
near the splinters that go round it come to the rest, how far cloth sinks into the dark inside, how near the heart comes
to the cloth, how far the robe's tatters cut into the heart's rear end.

  python duszek_qa.py --out DIR --frames DIR        (frames: pet_wisp_<scenario>.json of qa_motion.luau)"""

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
import spec_wisp as sw  # noqa: E402
from plansza_sowa import pose  # noqa: E402
from sowa_qa import inside  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--frames', required=True)
    a = ap.parse_args()
    spec = sw.SPEC
    res = cr.build(spec, a.out, preview=False)
    pet, arm = res['pet'], res['arm']
    part, gid, bone, t = (spec.rest[k] for k in ('part', 'gid', 'bone', 't'))
    names = [b.name for b in spec.skeleton()]
    mote = np.array([names[b].startswith('Mote') for b in bone])
    faces = [tuple(p.vertices) for p in pet.data.polygons]
    fp = part[[f[0] for f in faces]]
    rest = [f for f in faces if not mote[f[0]]]
    core = [f for f, p in zip(faces, fp) if p == cr.PART_BODY]
    cloth = np.nonzero(np.isin(part, (sw.CLOTH, sw.LINING)) & ~((part == sw.LINING) & (gid == sw.HOOD)))[0]  # (the hood's lining ends in the dark)
    heart = (part == sw.CRYSTAL) & (gid == sw.HEART)
    behind = heart & (spec.rest['co'][:, 1] < 0.1)
    heart &= ~behind
    rear = [f for f in faces if behind[f[0]]]
    robe = np.nonzero((part == sw.CLOTH) & (gid == sw.ROBE) & (t > 0.35))[0]
    fabric = [f for f, p in zip(faces, fp) if p == sw.CLOTH]

    def state():
        dg = bpy.context.evaluated_depsgraph_get()
        co = pk.coords(pet.evaluated_get(dg)) * spec.GAME
        pts = [tuple(c) for c in co]
        whole, dark, weave = (BVHTree.FromPolygons(pts, f) for f in (rest, core, fabric))
        # the splinters' edges too, not only their corners
        near = min(whole.find_nearest(Vector(co[i] * (1 - k) + co[j] * k))[3] for f in faces if mote[f[0]] for i, j in ((f[0], f[1]), (f[1], f[2])) for k in (0, 0.5))
        deep = [dark.find_nearest(Vector(co[i]))[3] for i in cloth if inside(dark, Vector(co[i]))]
        gap = min(weave.find_nearest(Vector(c))[3] for c in co[heart])
        stone = BVHTree.FromPolygons(pts, rear)
        cut = [stone.find_nearest(Vector(co[i]))[3] for i in robe if inside(stone, Vector(co[i]))]
        if os.environ.get('WISP_WHERE'):
            print('in the dark:', {int(g): int((gid[cloth][[inside(dark, Vector(co[i])) for i in cloth]] == g).sum()) for g in range(1, 7)})
        return co, near, len(deep), max(deep, default=0.0), gap, len(cut), max(cut, default=0.0)

    r = {'trojkaty': len(faces), 'limit_trojkatow': 6000, 'wariant': spec.VARIANT, 'czesci': {sw.NAMES[k]: int((fp == k).sum()) for k in np.unique(fp)},
         'wymiary_studs_w_grze_szer_wys_dl': [round(v * spec.GAME, 2) for v in res['dump']['size']], 'skala_w_grze': spec.GAME, 'kosci': len(names),
         'siatki': 1, 'swiatla_w_grze': 1, 'emitery_w_grze': 1, 'przezroczystosc': 0, 'glb_KB': os.path.getsize(res['glb']) // 1024, 'atlas': 1024, 'pozy': {}}

    def add(name, st):
        r['pozy'][name] = {'klatek': len(st), 'odlamki_od_reszty_min': round(min(s[1] for s in st), 3), 'plotno_w_wnetrzu': f'{max(s[2] for s in st)}/{len(cloth)}, najglebiej {max(s[3] for s in st):.3f}',
                           'serce_od_plotna_min': round(min(s[4] for s in st), 3),
                           'strzepy_w_tylnym_krysztale': f'{max(s[5] for s in st)}/{len(robe)}, najglebiej {max(s[6] for s in st):.3f}'}

    add('spoczynek', [state()])
    for path in sorted(glob.glob(f'{a.frames}/{spec.ID}_*.json')):
        data = json.load(open(path))
        st = []
        for fr in data['frames']:
            pose(arm, fr)
            st.append(state())
        add(data['scenario'], st)
    json.dump(r, open(os.path.join(a.out, 'pomiary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(r, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
