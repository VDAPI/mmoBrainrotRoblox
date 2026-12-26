"""Builds a fox and measures it (postac.pet_lis, postac.pet_sniezny_lis) with the wolf's measures (wolf_qa.py): triangles by part, size, the gear
and the fur in the game's motion. The neckerchief counts as a plate, like the straps.

  python lis_qa.py --out DIR --frames DIR     (frames: pet_fox_<scenario>_qa.json of qa_motion.luau)
  LIS_QA=snowfox python lis_qa.py ...          the snow fox"""

import importlib
import os
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_fox as sf  # noqa: E402
import wolf_qa as wq  # noqa: E402

wq.sw.SPECS = [importlib.import_module('spec_' + os.environ.get('LIS_QA', 'fox')).SPEC]
wq.NAMES.update({sf.PAPER: 'listy', sf.WAX: 'lak', sf.LEATHER: 'juki_paski_i_chusta', sf.METAL: 'sznurek'})
wq.GEAR = wq.GEAR + (sf.PAPER, sf.WAX)
build = wq.cr.build


def measured(spec, *args, **kw):
    out = build(spec, *args, **kw)
    part = spec.rest[1]
    part[part == sf.CLOTH] = sf.LEATHER
    spec.rest[3][(spec.rest[3] > 1.5) & np.isin(part, (sf.LEATHER,))] = 0  # a bag's back lies in the coat on purpose
    return out


wq.cr.build = measured

if __name__ == '__main__':
    wq.main()
