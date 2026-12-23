"""Basilisk: a stocky lizard sitting on its belly, the chest raised, the legs out to the sides, a thick hooked tail."""
MODEL = "basilisk"

BONES = [
    ("Root", None, (0, 0.45, 0.05), (0, 0.65, 0.05)),
    ("Pelvis", "Root", (0, 0.45, 0.2), (0, 0.5, -0.1)),
    ("Spine", "Pelvis", (0, 0.5, -0.1), (0, 0.7, -0.38)),
    ("Chest", "Spine", (0, 0.7, -0.38), (0, 0.95, -0.6)),
    ("Neck1", "Chest", (0, 0.95, -0.6), (0, 1.15, -0.72)),
    ("Neck2", "Neck1", (0, 1.15, -0.72), (0, 1.32, -0.82)),
    ("Head", "Neck2", (0, 1.32, -0.82), (-0.05, 1.6, -1.45)),
    ("Jaw", "Head", (0, 1.4, -0.88), (-0.08, 1.24, -1.48)),
    ("Tail1", "Pelvis", (-0.02, 0.42, 0.32), (-0.08, 0.34, 0.58)),
    ("Tail2", "Tail1", (-0.08, 0.34, 0.58), (-0.16, 0.31, 0.84)),
    ("Tail3", "Tail2", (-0.16, 0.31, 0.84), (-0.27, 0.31, 1.1)),
    ("Tail4", "Tail3", (-0.27, 0.31, 1.1), (-0.35, 0.38, 1.32)),
    ("Tail5", "Tail4", (-0.35, 0.38, 1.32), (-0.3, 0.56, 1.5)),
    ("Tail6", "Tail5", (-0.3, 0.56, 1.5), (0.02, 0.73, 1.4)),
    ("FR_Shoulder", "Chest", (0.38, 0.72, -0.68), (0.54, 0.38, -0.61)),
    ("FR_Elbow", "FR_Shoulder", (0.54, 0.38, -0.61), (0.67, 0.14, -0.72)),
    ("FR_Paw", "FR_Elbow", (0.67, 0.14, -0.72), (0.73, 0.05, -0.97)),
    ("FL_Shoulder", "Chest", (-0.33, 0.7, -0.63), (-0.43, 0.38, -0.65)),
    ("FL_Elbow", "FL_Shoulder", (-0.43, 0.38, -0.65), (-0.51, 0.14, -0.83)),
    ("FL_Paw", "FL_Elbow", (-0.51, 0.14, -0.83), (-0.58, 0.05, -1.1)),
    ("HR_Hip", "Pelvis", (0.4, 0.5, 0.0), (0.58, 0.42, -0.3)),
    ("HR_Knee", "HR_Hip", (0.58, 0.42, -0.3), (0.57, 0.14, 0.08)),
    ("HR_Hock", "HR_Knee", (0.57, 0.14, 0.08), (0.66, 0.05, -0.2)),
    ("HL_Hip", "Pelvis", (-0.4, 0.5, 0.0), (-0.58, 0.42, -0.3)),
    ("HL_Knee", "HL_Hip", (-0.58, 0.42, -0.3), (-0.58, 0.14, 0.08)),
    ("HL_Hock", "HL_Knee", (-0.58, 0.14, 0.08), (-0.7, 0.05, -0.2)),
]
RADIUS = {"Pelvis": 0.3, "Spine": 0.33, "Chest": 0.33, "Neck1": 0.27, "Neck2": 0.27, "Tail1": 0.24, "Tail2": 0.2,
          "Tail3": 0.17, "Tail4": 0.14, "Tail5": 0.1, "HR_Hip": 0.14, "HL_Hip": 0.14}


def over(z):  # the head's lower edge: from the throat up to the nape
    return 1.13 + (z + 1.0) * 0.8


def lip(z):  # the mouth's line
    return 1.29 + (z + 1.54) * 0.22


MASK = {
    "Head": lambda x, y, z: (y > over(z)) & ((y > lip(z)) | (z > -0.92)),
    "Jaw": lambda x, y, z: (y > over(z)) & (y <= lip(z)) & (z < -0.92),
    "Tail1": lambda x, y, z: z > 0.26,
}
for b in ("Neck1", "Neck2", "Chest"):
    MASK[b] = lambda x, y, z: (y <= over(z)) & ((abs(x) < 0.5) | (y > 0.75))
for b in ("Pelvis", "Spine"):
    MASK[b] = lambda x, y, z: (y <= over(z)) & ((abs(x) < 0.5) | (y > 0.72))
for s, sg in (("R", 1), ("L", -1)):
    # (the bent hind leg leans on the belly and on the fore leg's elbow: the masks are wide where it meets the belly,
    # so the skin there blends, and keep the elbow's spikes off the thigh)
    for part, lo, hi in (("Shoulder", 0.25, 0.9), ("Elbow", 0.1, 0.45), ("Paw", -1, 0.2)):
        MASK[f"F{s}_{part}"] = lambda x, y, z, sg=sg, lo=lo, hi=hi: (
            (x * sg > 0.24) & (y > lo) & (y < hi) & (z < -0.4))
    for part, lo, hi, i in (("Hip", 0.16, 0.85, 0.22), ("Knee", 0.08, 0.5, 0.33), ("Hock", -1, 0.17, 0.33)):
        MASK[f"H{s}_{part}"] = lambda x, y, z, sg=sg, lo=lo, hi=hi, i=i: (
            (x * sg > i) & (y > lo) & (y < hi) & (z > -0.48) & (z < 0.3)
            & ~((x * sg > 0.6) & (y > 0.5) & (z < -0.43)))
SMOOTH = {"": 10, "Jaw": 2, "Head": 6, "HR_Hip": 22, "HL_Hip": 22, "Spine": 22, "Chest": 16, "FR_Shoulder": 16, "FL_Shoulder": 16}
NOSKIN = ["Root"]
