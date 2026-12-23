"""Rot ent: a trunk of four bones (the stump holds the roots and never turns), two arms, four branches, eight roots."""
import numpy as np

MODEL = "rotEnt"
CX, CZ = -0.3, 0.45  # the trunk's middle at the ground

# the two sideways branches are the arms (R = the model's right, +X)
ARMS = {
    "R": [(0.1, 3.95, 0.6), (0.7, 4.6, 0.45), (1.2, 4.85, 0.3), (1.75, 5.35, 0.35)],
    "L": [(-1.25, 3.85, 0.4), (-1.75, 4.45, 0.35), (-2.35, 4.7, 0.3), (-3.0, 4.95, 0.3)],
}
# (trunk bone, joint, tail)
BRANCHES = {
    "Branch_F": ("Trunk_2", (0.05, 4.15, 0.1), (0.3, 5.0, -0.7)),
    "Branch_FL": ("Trunk_3", (-1.05, 4.75, 0.5), (-1.6, 5.95, -0.55)),
    "Branch_BL": ("Trunk_3", (-1.05, 4.65, 1.35), (-1.95, 6.2, 2.0)),
    "Branch_C": ("Trunk_2", (-1.0, 3.45, -0.1), (-1.65, 3.8, -0.95)),
}
# base, knee (over the line from base to tip, so it bends up), tip and the sector of the ground (degrees from the front, clockwise from above) each root owns; R1 and
# R2, B1 and B2 of the mesh go in pairs
ROOTS = {
    "F1": ((0.15, 0.75, -0.95), (0.35, 0.58, -1.95), (0.55, 0.14, -3.2), (-12, 24)),
    "F2": ((0.55, 0.65, -0.95), (1.2, 0.56, -1.65), (1.8, 0.14, -2.75), (24, 57)),
    "R": ((0.85, 0.8, 0.4), (1.65, 0.68, 0.3), (2.75, 0.16, 0.15), (57, 114)),
    "RB": ((0.45, 0.7, 1.45), (1.3, 0.56, 1.6), (2.35, 0.16, 1.95), (114, 148)),
    "B": ((-0.45, 0.75, 1.75), (-0.5, 0.6, 2.4), (-0.95, 0.14, 3.2), (148, 221)),
    "LB": ((-1.2, 0.8, 1.2), (-1.85, 0.62, 1.27), (-2.8, 0.15, 1.5), (221, 262)),
    "L": ((-1.35, 0.95, -0.15), (-2.0, 0.76, -0.38), (-2.95, 0.15, -0.65), (262, 303)),
    "FL": ((-0.65, 0.75, -0.8), (-1.25, 0.57, -1.5), (-2.15, 0.13, -2.2), (303, 348)),
}

BONES = [
    ("Trunk_0", None, (CX, 0.3, CZ), (-0.35, 1.3, 0.5)),
    ("Trunk_1", "Trunk_0", (-0.35, 1.3, 0.5), (-0.42, 2.7, 0.55)),
    ("Trunk_2", "Trunk_1", (-0.42, 2.7, 0.55), (-0.42, 4.25, 0.7)),
    ("Trunk_3", "Trunk_2", (-0.42, 4.25, 0.7), (-0.2, 6.6, 1.05)),
]
for side, p in ARMS.items():
    for i in range(3):
        BONES.append((f"Arm{side}_{i + 1}", f"Arm{side}_{i}" if i else "Trunk_2", p[i], p[i + 1]))
for name, (on, a, b) in BRANCHES.items():
    BONES.append((name, on, a, b))
for name, (a, k, t, _) in ROOTS.items():
    BONES.append((f"Root{name}_1", "Trunk_0", a, k))
    BONES.append((f"Root{name}_2", f"Root{name}_1", k, t))

RADIUS = {"Trunk_0": 1.0, "Trunk_1": 0.95, "Trunk_2": 0.85, "Trunk_3": 0.6}
for name in ROOTS:
    RADIUS[f"Root{name}_1"] = 0.35
    RADIUS[f"Root{name}_2"] = 0.3
RADIUS.update({"ArmR_1": 0.25, "ArmL_1": 0.3, "Branch_F": 0.3, "Branch_FL": 0.3, "Branch_BL": 0.2, "Branch_C": 0.15})


def sector(lo, hi, near):
    def mask(x, y, z):
        a = np.degrees(np.arctan2(x - CX, -(z - CZ)))
        return ((a - lo) % 360 < hi - lo) & (y < 1.35) & (np.hypot(x - CX, z - CZ) > near)

    return mask


MASK = {f"Root{n}_{i}": sector(*r[3], 0.95) for n, r in ROOTS.items() for i in (1, 2)}
MASK["Trunk_0"] = lambda x, y, z: (y < 2.2) & (np.hypot(x - CX, z - CZ) < 1.9)
MASK["Trunk_1"] = lambda x, y, z: (y > 0.9) & (y < 3.4)
MASK["Trunk_2"] = lambda x, y, z: y > 2.2
MASK["Trunk_3"] = lambda x, y, z: y > 3.9
for i in (1, 2, 3):
    MASK[f"ArmR_{i}"] = lambda x, y, z: (x > 0.1) & (y > 3.7) & (z > 0.02) & (z < 0.95) & (y < 5.75) & ((x > 0.45) | (y < 4.6))
    MASK[f"ArmL_{i}"] = lambda x, y, z: (x < -1.15) & (y > 3.4) & (y < 5.4) & (z > -0.3) & (z < 0.95) & (y < 4.2 - 1.6 * (x + 1.0))
MASK["Branch_F"] = lambda x, y, z: (z < 0.3) & (y > 3.9) & (x > -0.5)
MASK["Branch_FL"] = lambda x, y, z: (x < -0.85) & (y > 4.4) & (z < 1.0)
MASK["Branch_BL"] = lambda x, y, z: (x < -0.8) & (y > 4.4) & (z > 1.0)
MASK["Branch_C"] = lambda x, y, z: (z < 0.05) & (x < -0.8) & (y > 3.0) & (y < 4.3)
SMOOTH = {"": 8, "Trunk_0": 14, "Trunk_1": 14, "Trunk_2": 14, "Trunk_3": 14}
SHELL = 0.02
