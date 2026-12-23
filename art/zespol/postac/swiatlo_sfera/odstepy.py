"""How near the Star Sphere comes to every outfit: the whole ball its rings sweep (its reach round the centre) against the
outfit's surface (points at most 0.05 apart) with a plain head and hair, at rest and in both halves of a run stride, the
capes and tails hanging or streaming by 30 degrees, the player running ahead, sideways and back at any speed.

    python -I odstepy.py CLOUDS_DIR POMIARY.json     (CLOUDS_DIR: chmury.py)

The least distance over the whole path of the centre (bob, `follow`), minus the reach; written into POMIARY.json.
"""
import glob
import json
import os
import sys

import numpy as np

clouds, path = sys.argv[1:3]
rep = json.load(open(path))
m, reach = rep["ruch"][-1], rep["promien_zasiegu"]
MOVES = {"stoi": (0, 0), "bieg w przód": (0, -1), "bokiem w lewo": (-1, 0), "bokiem w prawo": (1, 0), "tyłem": (0, 1)}


def to_path(p, a, b):
    d = b - a
    u = np.clip((p - a) @ d / max(d @ d, 1e-9), 0, 1)
    return np.sqrt(((p - a - u[:, None] * d) ** 2).sum(1))


out, worst = {}, {k: (9, "") for k in MOVES}
for f in sorted(glob.glob(clouds + "/*.npz")):
    z = np.load(f)
    name = os.path.basename(f)[:-4]
    rest, run = z["0_0"], np.concatenate([z[k] for k in z.files if k != "0_0"])
    row = {}
    for move, (vx, vz) in MOVES.items():
        pts = rest if move == "stoi" else run
        pts = pts[pts[:, 0] > 0]
        near = 9.0
        for bob in (-m["bob"], 0, m["bob"]):
            a = np.array(m["at"]) + (0, bob, 0)
            near = min(near, float(to_path(pts, a, a - np.array((vx, 0, vz)) * m["follow"]).min()))
        row[move] = round(near - reach, 3)
        worst[move] = min(worst[move], (row[move], name))
    out[name] = row
rep["odstep_od_stroju"] = out
rep["odstep_najmniejszy"] = {k: list(v) for k, v in worst.items()}
json.dump(rep, open(path, "w"), indent=1, ensure_ascii=False)
print(len(out), "strojów", rep["odstep_najmniejszy"])
