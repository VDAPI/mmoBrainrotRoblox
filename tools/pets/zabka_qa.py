"""Builds the frog and measures it (postac.pet_zabka) with the wolf's measures (wolf_qa.py): triangles by part, size, and
what the game's hop does to the crown, the moss and what grows on it, and to the feet.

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
wq.NAMES.update({wq.sw.LEATHER: 'mech', sf.REED: 'sitowie', sf.RUSH: 'palki', sf.PETAL: 'lilia', sf.PAD: 'lisc_lilii', sf.CAP: 'kapelusze',
                 sf.STEM: 'trzony', sf.FERN: 'paproc'})
wq.GEAR = (wq.sw.LEATHER, sf.REED, sf.RUSH, sf.PETAL, sf.PAD, sf.CAP, sf.STEM, sf.FERN)
build = wq.cr.build


def measured(spec, *args, **kw):
    out = build(spec, *args, **kw)
    part = spec.rest[1]
    part[part == sf.MOSS] = wq.sw.LEATHER
    return out


wq.cr.build = measured

if __name__ == '__main__':
    wq.main()
