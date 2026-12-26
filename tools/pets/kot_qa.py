"""Builds the witch's cat and measures it (postac.pet_kot) with the wolf's measures (wolf_qa.py): triangles by part,
size, the gear and the fur in the game's motion. The hood counts as a plate, like the collar and the pouch.

  python kot_qa.py --out DIR --frames DIR"""

import os
import sys

import bpy  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_cat as sc  # noqa: E402
import wolf_qa as wq  # noqa: E402

wq.sw.SPECS = [sc.SPEC]
wq.NAMES.update({sc.LEAF: 'ziola', sc.WHISKER: 'wasy', sc.LEATHER: 'kaptur_i_obroza'})
wq.GEAR = wq.GEAR + (sc.LEAF,)
build = wq.cr.build


def measured(spec, *args, **kw):
    out = build(spec, *args, **kw)
    part = spec.rest[1]
    part[part == sc.CLOTH] = sc.LEATHER
    return out


wq.cr.build = measured

if __name__ == '__main__':
    wq.main()
