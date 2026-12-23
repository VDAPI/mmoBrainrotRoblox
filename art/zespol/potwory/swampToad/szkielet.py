"""Bog toad: a frog's folded hind legs (hip, knee forward, heel back, toes), short bowed fore legs, no neck, a jaw and
a throat sac hinged at the chin (Data/MonsterRigs/swampToad `ears.L`)."""
import numpy as np

MODEL = "swampToad"


def leg(side, s):
    f, h = "F" + side, "H" + side
    return [
        (f + "_Shoulder", "Chest", (s * 0.76, 1.02, -0.06), (s * 0.80, 0.62, -0.12)),
        (f + "_Elbow", f + "_Shoulder", (s * 0.80, 0.62, -0.12), (s * 0.62, 0.22, -0.40)),
        (f + "_Paw", f + "_Elbow", (s * 0.62, 0.20, -0.42), (s * 0.52, 0.08, -0.72)),
        (h + "_Hip", "Pelvis", (s * 0.66, 0.92, 0.78), (s * 1.02, 0.78, 0.24)),
        (h + "_Knee", h + "_Hip", (s * 1.02, 0.74, 0.22), (s * 0.86, 0.32, 0.94)),
        (h + "_Hock", h + "_Knee", (s * 0.84, 0.26, 0.98), (s * 0.94, 0.16, 0.62)),
        (h + "_Paw", h + "_Hock", (s * 0.94, 0.16, 0.60), (s * 1.06, 0.08, 0.36)),
    ]


BONES = [
    ("Root", None, (0, 0, 0), (0, 0.4, 0)),
    ("Pelvis", "Root", (0, 1.0, 0.95), (0, 0.95, 0.55)),
    ("Spine", "Pelvis", (0, 1.05, 0.55), (0, 1.05, 0.2)),
    ("Chest", "Spine", (0, 1.1, 0.2), (0, 1.1, -0.25)),
    ("Head", "Chest", (0, 1.4, -0.2), (0, 1.68, -1.3)),
    ("Jaw", "Head", (0, 1.38, -0.42), (0, 1.42, -1.3)),
    ("Maw", "Head", (0, 2.6, -1.0), (0, 1.5, -1.2)),
    ("Throat", "Jaw", (0, 1.36, -0.98), (0, 1.02, -0.6)),
] + leg("R", 1) + leg("L", -1)

RADIUS = {"Pelvis": 0.75, "Spine": 0.72, "Chest": 0.7, "Head": 0.35, "Jaw": 0.15, "Throat": 0.26}
for s in "LR":
    RADIUS.update({f"H{s}_Hip": 0.1, f"H{s}_Knee": 0.03, f"H{s}_Hock": 0.03, f"F{s}_Elbow": 0.05, f"F{s}_Paw": 0.06})


# the groove between the lips, front to the mouth's corner: (z, half width, height); its vertices ride the Maw bone,
# which draws them back into the head as the jaw opens, so the mouth is a hollow, not a skin from lip to lip
GROOVE = np.array([
    (-1.38, 0.01, 1.529), (-1.372, 0.083, 1.524), (-1.34, 0.173, 1.516), (-1.285, 0.256, 1.502), (-1.19, 0.343, 1.483),
    (-1.067, 0.432, 1.462), (-0.932, 0.517, 1.431), (-0.72, 0.636, 1.422), (-0.572, 0.625, 1.396), (-0.44, 0.62, 1.37)])


def lips(z):
    return np.interp(z, GROOVE[:, 0], GROOVE[:, 2])


def maw(x, y, z):
    d = [np.hypot(np.hypot(np.abs(x) - w, y - h), z - at) for at, w, h in GROOVE[:8]]
    return np.min(d, 0) < 0.03


def hand(x, y, z):
    return (z < 0) & (y < 0.3) & (np.abs(x) > 0.15)


def sole(x, z):  # how far along the hind foot from the heel
    return (0.98 - z) * 0.96 + (np.abs(x) - 0.84) * 0.27


MASK = {
    "Head": lambda x, y, z: (z < 0.0) & (y > lips(z) + 0.004) & (y > 1.25) & ~maw(x, y, z),
    "Jaw": lambda x, y, z: (z < -0.42) & (y <= lips(z) + 0.004) & (y > 1.0) & ~maw(x, y, z),
    "Maw": maw,
    "Throat": lambda x, y, z: (z < -0.45) & (z > -1.05) & (y < 1.3) & (y > 0.75) & (abs(x) < 0.45),
    "Chest": lambda x, y, z: ~((z < -0.5) & (y > 1.3)) & ~((z < -0.52) & (y > 0.92) & (abs(x) < 0.45)) & ~hand(x, y, z),
    "Spine": lambda x, y, z: ~hand(x, y, z),
    "Pelvis": lambda x, y, z: ~hand(x, y, z),
}
for s, g in (("R", 1), ("L", -1)):
    MASK[f"F{s}_Shoulder"] = lambda x, y, z, g=g: (x * g > 0.5) & (y < 1.15) & (z < 0.05)
    MASK[f"F{s}_Elbow"] = lambda x, y, z, g=g: (x * g > 0.3) & (y < 0.8) & (z < 0.05)
    MASK[f"F{s}_Paw"] = lambda x, y, z, g=g: (x * g > 0.1) & (y < 0.32) & (z < 0.0)
    # the lobe beside the belly is the shin with the knee at its front; the thigh is hidden in the flank above it
    MASK[f"H{s}_Hip"] = lambda x, y, z, g=g: (x * g > 0.72) & (y < 1.05) & (z > 0.0) & (z < 1.2)
    MASK[f"H{s}_Knee"] = lambda x, y, z, g=g: (x * g > 0.6) & (y < 0.88) & (z > 0.0)
    MASK[f"H{s}_Hock"] = lambda x, y, z, g=g: (x * g > 0.5) & (y < 0.42) & (z > 0.3) & (sole(x, z) < 0.46)
    MASK[f"H{s}_Paw"] = lambda x, y, z, g=g: (x * g > 0.5) & (y < 0.3) & (sole(x, z) > 0.3)
SMOOTH = {"": 8, "Head": 2, "Jaw": 1, "Maw": 0, "Throat": 8}
for s in "LR":
    SMOOTH.update({f"F{s}_Paw": 4, f"H{s}_Paw": 3, f"H{s}_Hock": 4, f"F{s}_Elbow": 6})
NOSKIN = ["Root"]
