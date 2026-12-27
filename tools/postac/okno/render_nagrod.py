"""Renders the reward outfits (tools/postac/nagrody.py, docs/zespol/postac/NAGRODY.md) for their wardrobe tiles: the man of the
creator in the outfit, with the camera, lights and tone of render_postaci.py, transparent. Then ikony.py makes the tiles.

    GLOWA_LIB=<folder with scipy> /path/to/bpy-python render_nagrod.py --maps DIR OUT_DIR [--res 680x1000] [id ...]
        DIR: what `nagrody.py maps` wrote. OUT_DIR/<cosmetic id>_34.png
"""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
import nagrody  # noqa: E402
import nagrody_stroje  # noqa: E402

SRC = "/mnt/project-files/zespol/postac"
# The ornament sits on the left shoulder: seen from that side
LEFT = {
    "outfit_mage_ashen",
    "outfit_hunter_ashen",
    "outfit_s1_frostwarden",
    "outfit_warrior_meadows",
    "outfit_hunter_meadows",
    "outfit_warrior_frostpeak",
    "outfit_hunter_frostpeak",
}


def main():
    args = sys.argv[1:]
    maps = args.pop(args.index("--maps") + 1)
    args.remove("--maps")
    res = (680, 1000)
    if "--res" in args:
        res = tuple(int(v) for v in args.pop(args.index("--res") + 1).split("x"))
        args.remove("--res")
    out, ids = args[0], args[1:]
    os.makedirs(out, exist_ok=True)
    shoot = {"__file__": os.path.join(HERE, "render_postaci.py"), "__name__": "render_postaci"}
    exec(open(shoot["__file__"], encoding="utf-8").read().rsplit("\nmain()", 1)[0], shoot)  # it runs main() when imported
    for rid in ids or nagrody_stroje.OUTFITS:
        nagrody.figure(rid, nagrody_stroje.OUTFITS[rid], SRC, maps, False)
        cam = shoot["scene"](res)
        yaw = math.radians(38 if rid in LEFT else -38)
        d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
        cam.location = Vector((0, 0, 0.75)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = f"{os.path.abspath(out)}/{rid}_34.png"
        bpy.ops.render.render(write_still=True)
        print("done", rid, flush=True)


main()
