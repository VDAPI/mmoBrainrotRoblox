"""Builds the hound and measures it (postac.pet_ogar) with the wolf's measures (wolf_qa.py): triangles by part, size, the
gear (harness, rope, horn, brass) and the fur in the game's motion.

  python ogar_qa.py --out DIR --frames DIR     (frames: pet_hound_<scenario>_qa.json of qa_motion.luau)"""

import os
import sys

import bpy  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_hound as sh  # noqa: E402
import wolf_qa as wq  # noqa: E402

wq.sw.SPECS = [sh.SPEC]
wq.NAMES.update({sh.ROPE: 'lina', sh.HORN: 'rog', sh.LEATHER: 'szelki', sh.METAL: 'mosiadz', sh.CLOTH: 'chusta'})
wq.GEAR = wq.GEAR + (sh.ROPE, sh.HORN)

if __name__ == '__main__':
    wq.main()
