"""Builds the wolf pups and measures them (postac.pet_szczenie) with the wolf's measures (wolf_qa.py): triangles by
part, size, the gear and the fur in the game's motion. The scarf counts as a plate, like the belt.

  python szczenie_qa.py --out DIR --frames DIR"""

import os
import sys

import bpy  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pup as sp  # noqa: E402
import wolf_qa as wq  # noqa: E402

wq.sw.SPECS = sp.SPECS
wq.NAMES.update({sp.WOOD: 'drewno', sp.LEAF: 'liscie', sp.LEATHER: 'pas_lub_szalik'})
wq.GEAR = wq.GEAR + (sp.WOOD, sp.LEAF)
build = wq.cr.build


def measured(spec, *args, **kw):
    out = build(spec, *args, **kw)
    part = spec.rest[1]
    part[part == sp.CLOTH] = sp.LEATHER
    return out


wq.cr.build = measured

if __name__ == '__main__':
    wq.main()
