"""How near a hanging light (light_latarnia) comes to each outfit, on the game's own motion: `odstep` of the lantern's
views.py (its GLB on every outfit, at rest and in both halves of a run stride) with the places of Logic/LightMotion.

    lune run tools/postac/swiatla/zwis.luau light_latarnia > HANG.json
    bpy-python -I odstepy.py HANG.json VIEWS.py --glb LANTERN.glb --ver v4 --out DIR --outfits A.glb,B.glb --tools DIR
"""
import json
import math
import sys

hang, views = sys.argv[1:3]
sys.argv = [views] + sys.argv[3:]
data = json.load(open(hang))
V = {"__file__": views, "__name__": "views"}
src = open(views).read()
src = src[:src.rindex("\nos.makedirs(TMP")]
moves = src[src.index('    moves = {"stoi"'):].split("\n", 1)[0]
src = src.replace(moves, "    moves = MOVES")
exec(compile(src, views, "exec"), V)
V["MOVES"] = {name: tuple(v["run"]) for name, v in data["moves"].items()}
by_run = {tuple(v["run"]): v["pose"] for v in data["moves"].values()}


def hangs(vx=0.0, vz=0.0):
    """Every extreme of the swing round the resting place of this run (LightMotion.at with no bob and no swing)."""
    Matrix = V["Matrix"]
    x, y, z, pitch, yaw, roll = by_run[(vx, vz)]
    to_game = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    a, b = data["angle"], data["bob"]
    for bob in (-b, 0, b):
        for r in (-a, 0, a):
            for p in (-a * 0.45, 0, a * 0.45):
                pose = (x, y + bob, z, pitch + math.radians(p), yaw, roll + math.radians(r))
                yield V["R"]["AXES"] @ V["R"]["pose"](pose) @ to_game


V["hangs"] = hangs
V["odstep"]()
