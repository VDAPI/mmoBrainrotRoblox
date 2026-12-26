"""Builds the frog and measures it (postac.pet_zabka) with the wolf's measures (wolf_qa.py): triangles by part, size, and
what the game's hop does to the moss and what grows on it, and to the feet.

  python zabka_qa.py --out DIR --frames DIR     (frames: pet_frog_<scenario>_qa.json of qa_motion.luau)"""

import os
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_frog as sf  # noqa: E402
import wolf_qa as wq  # noqa: E402

wq.sw.SPECS = [sf.SPEC]
wq.PAWS = ('HandL', 'HandR', 'ToesL', 'ToesR')
# (the moss counts as a plate: is the skin through it; the rest as gear: does it sink in the skin)
wq.NAMES.update({wq.sw.LEATHER: 'mech', sf.PETAL: 'lilia', sf.HEART: 'serce_lilii', sf.PAD: 'lisc_lilii', sf.CAP: 'kapelusze',
                 sf.STEM: 'trzony', sf.FERN: 'paproc', sf.STONE: 'glazy'})
wq.GEAR = (wq.sw.LEATHER, sf.PETAL, sf.HEART, sf.PAD, sf.CAP, sf.STEM, sf.FERN, sf.STONE)
build = wq.cr.build


def measured(spec, *args, **kw):
    out = build(spec, *args, **kw)
    part = spec.rest[1]
    part[part == sf.MOSS] = wq.sw.LEATHER
    return out


wq.cr.build = measured

if __name__ == '__main__':
    wq.main()
