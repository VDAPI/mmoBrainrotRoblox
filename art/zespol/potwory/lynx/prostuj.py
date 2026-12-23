"""Straightens the lynx: the model rests with its head turned 48 degrees to its left; the neck and the head are turned
back smoothly, so the skeleton (szkielet.py) and every motion start from a head that looks ahead. The groove behind each
upper arm is filled level with the flank (`fill`; at most 0.15 studs): in the gallop the arm swung back past it and it
opened into a pocket.

  python3 art/zespol/potwory/lynx/prostuj.py MESH_DIR OUT_DIR

Reads MESH_DIR/Monsters.lynx.json (tools/anim/meshdump), writes OUT_DIR/Monsters.lynx.json (the meshes for rigskin.py).
"""
import json, os, sys
import numpy as np

NECK, NECK_TURN = np.array([0.0, 0, -0.8]), 23.0  # the neck's base (studs, model frame), degrees to the right
SKULL, SKULL_TURN = np.array([-0.3, 0, -1.5]), 25.0  # the skull's own turn, about its middle
FROM, TO = np.array([-0.05, 2.15, -0.75]), np.array([-0.3, 2.85, -1.45])  # along the neck: still .. turned in full


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def turn(p, about, a):
    """p turned by a (radians per point, + to the model's right) about the vertical through `about`."""
    c, s = np.cos(-a), np.sin(-a)
    x, z = p[:, 0] - about[0], p[:, 2] - about[2]
    q = p.copy()
    q[:, 0], q[:, 2] = about[0] + c * x + s * z, about[2] - s * x + c * z
    return q


def straighten(p):
    d = TO - FROM
    t = (p - FROM) @ d / (d @ d)
    p2 = turn(p, SKULL, np.radians(SKULL_TURN) * smooth((t - 0.25) / 0.75))
    return turn(p2, NECK, np.radians(NECK_TURN) * smooth(t / 0.8))


def fill(p):
    q = p.copy()
    for sg, wide in ((1, 0.61), (-1, 0.56)):
        x, y, z = p[:, 0] * sg, p[:, 1], p[:, 2]
        w = smooth((y - 1.3) / 0.3) * smooth((2.1 - y) / 0.25) * smooth((z + 0.75) / 0.2) * smooth((0.35 - z) / 0.35)
        on = (x > wide - 0.2) & (x < wide)
        q[on, 0] = sg * (x + (wide - x) * w)[on]
    return q


def main(src, out):
    d = json.load(open(f"{src}/Monsters.lynx.json"))
    part = next(p for p in d["parts"] if p.get("mesh"))
    v = np.array(part["mesh"]["verts"], float).reshape(-1, 3)
    cf = np.array(part["cf"], float)
    r = cf[3:].reshape(3, 3)
    p = fill(straighten(v @ r.T + cf[:3]))
    v2 = (p - cf[:3]) @ r
    # the part's frame sits in the middle of the new box, as Roblox has a mesh part's
    mid = (v2.min(0) + v2.max(0)) / 2
    part["mesh"]["verts"] = [round(float(x), 5) for x in (v2 - mid).ravel()]
    part["size"] = [round(float(x), 5) for x in v2.max(0) - v2.min(0)]
    part["cf"][:3] = [round(float(x), 5) for x in cf[:3] + r @ mid]
    os.makedirs(out, exist_ok=True)
    json.dump(d, open(f"{out}/Monsters.lynx.json", "w"), separators=(",", ":"))


main(*sys.argv[1:3])
