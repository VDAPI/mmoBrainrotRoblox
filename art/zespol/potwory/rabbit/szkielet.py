"""Rabbit: a hare's skeleton. The model sits (haunch, shin and the long hind foot folded over each other), so the hind
legs open from their rest bend; the back is hinged in the middle (chest forward, loin and rump back), so it can curl and
stretch in a bound; three bones an ear."""
MODEL = "rabbit"


def leg(s, fx, wx, hx, tx):
    f, h = "F" + s, "H" + s
    return [
        (f + "_Shoulder", "Chest", (fx, 1.14, -0.64), (fx, 0.74, -0.42)),
        (f + "_Elbow", f + "_Shoulder", (fx * 0.93, 0.74, -0.42), (wx, 0.16, -0.64)),
        (f + "_Paw", f + "_Elbow", (wx, 0.13, -0.66), (wx, 0.05, -0.90)),
        (h + "_Croup", "Rump", (hx * 0.86, 0.75, 0.10), (hx * 0.86, 0.73, 0.50)),
        (h + "_Hip", h + "_Croup", (hx * 0.86, 0.72, 0.55), (hx, 0.52, 0.06)),
        (h + "_Knee", h + "_Hip", (hx, 0.50, 0.04), (hx * 0.92, 0.14, 0.54)),
        (h + "_Hock", h + "_Knee", (hx * 0.88, 0.10, 0.55), (tx, 0.08, 0.02)),
        (h + "_Paw", h + "_Hock", (tx, 0.08, -0.01), (tx, 0.05, -0.16)),
    ]


def ear(s, a, b):
    at = lambda t: tuple(p + (q - p) * t for p, q in zip(a, b))
    return [
        (f"Ear{s}1", "Head", a, at(0.33)),
        (f"Ear{s}2", f"Ear{s}1", at(0.33), at(0.66)),
        (f"Ear{s}3", f"Ear{s}2", at(0.66), b),
    ]


BONES = [
    ("Root", None, (0, 0, 0), (0, 0.4, 0)),
    ("Loin", "Root", (0, 1.05, -0.05), (0, 0.95, 0.30)),
    ("Rump", "Loin", (0, 0.92, 0.32), (0, 0.60, 0.72)),
    ("Tail1", "Rump", (-0.03, 0.33, 0.78), (-0.03, 0.42, 1.26)),
    ("Chest", "Root", (0, 1.10, -0.10), (0, 1.25, -0.55)),
    ("Neck", "Chest", (0, 1.50, -0.52), (0.01, 1.82, -0.66)),
    ("Head", "Neck", (0.02, 1.88, -0.68), (0.09, 1.86, -1.20)),
] + ear("L", (-0.13, 2.18, -0.72), (-0.37, 2.95, -0.42)) + ear("R", (0.19, 2.17, -0.69), (0.63, 2.82, -0.36)) + leg(
    "R", 0.29, 0.18, 0.47, 0.46) + leg("L", -0.31, -0.23, -0.51, -0.51)

RADIUS = {"Loin": 0.4, "Rump": 0.33, "Chest": 0.4, "Neck": 0.17, "Head": 0.27, "Tail1": 0.14}
for s in "LR":
    RADIUS[f"F{s}_Shoulder"] = 0.24
    RADIUS[f"H{s}_Hip"] = 0.24
    RADIUS[f"H{s}_Knee"] = 0.12


def haunch(x, y, z):
    """The round thigh on the flank."""
    return ((z - 0.36) / 0.47) ** 2 + ((y - 0.60) / 0.45) ** 2 < 1
MASK = {}
for s, sg in (("R", 1), ("L", -1)):
    MASK[f"F{s}_Shoulder"] = lambda x, y, z, sg=sg: (x * sg > 0.13) & (y < 1.25) & (z < -0.2) & (z > -0.75)
    MASK[f"F{s}_Elbow"] = lambda x, y, z, sg=sg: (x * sg > 0.03) & (y < 0.80) & (z < -0.25)
    MASK[f"F{s}_Paw"] = lambda x, y, z, sg=sg: (x * sg > 0) & (y < 0.30) & (z < -0.4)
    MASK[f"H{s}_Hip"] = lambda x, y, z, sg=sg: (x * sg > 0.33) & haunch(x, y, z)
    MASK[f"H{s}_Knee"] = lambda x, y, z, sg=sg: (x * sg > 0.3) & (y < 0.45) & (z > -0.12) & (z < 0.68)
    MASK[f"H{s}_Hock"] = lambda x, y, z, sg=sg: (x * sg > 0.25) & (y < 0.22) & (z > -0.1)
    MASK[f"H{s}_Paw"] = lambda x, y, z, sg=sg: (x * sg > 0.25) & (y < 0.22) & (z < 0.1)
    for i in (1, 2, 3):
        MASK[f"Ear{s}{i}"] = lambda x, y, z, sg=sg: ((x - 0.03) * sg > 0) & (y > 2.14)
MASK["Neck"] = lambda x, y, z: y > 1.3
MASK["Tail1"] = lambda x, y, z: (z > 0.72) & (y < 0.56)
for b in ("Loin", "Rump", "Chest"):
    MASK[b] = lambda x, y, z: ~((abs(x) > 0.43) & haunch(x, y, z)) & ((y > 0.24) | (abs(x) < 0.3) | (z > 0.62))
# The croup only says where the hind feet work: the engine centres a stride under the leg's first joint, and a hare's
# hind feet come down far ahead of its hips. It never turns, so a patch of the rump's side may ride on it with no change
# to the skin; likewise a band under the back's hinge on Root. The import drops bones without vertices, so they own some.
for s, sg in (("R", 1), ("L", -1)):
    RADIUS[f"H{s}_Croup"] = 0.6
    MASK[f"H{s}_Croup"] = lambda x, y, z, sg=sg: (x * sg > 0.1) & (y > 0.45) & (y < 0.95) & (z > 0.7) & ~((abs(x) > 0.43) & haunch(x, y, z))
RADIUS["Root"] = 1.2
MASK["Root"] = lambda x, y, z: (abs(x) < 0.3) & (abs(z + 0.07) < 0.05)
SMOOTH = {"": 8, "Head": 16, "Neck": 16, "Chest": 12, "FR_Paw": 3, "FL_Paw": 3, "HR_Paw": 3, "HL_Paw": 3, "HR_Hock": 4, "HL_Hock": 4}
