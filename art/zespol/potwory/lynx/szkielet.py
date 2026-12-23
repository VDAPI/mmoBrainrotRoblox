"""Lynx (also snowLeopard): a cat's skeleton, first draft."""
MODEL = "lynx"


def leg(side, x):
    f, h = "F" + side, "H" + side
    return [
        (f + "_Shoulder", "Chest", (x, 2.35, -0.6), (x, 1.42, -0.52)),
        (f + "_Elbow", f + "_Shoulder", (x, 1.42, -0.52), (x, 0.52, -0.8)),
        (f + "_Paw", f + "_Elbow", (x, 0.42, -0.85), (x, 0.12, -1.3)),
        (h + "_Hip", "Pelvis", (x, 2.1, 1.2), (x, 1.4, 0.85)),
        (h + "_Knee", h + "_Hip", (x, 1.4, 0.85), (x, 0.95, 1.75)),
        (h + "_Hock", h + "_Knee", (x, 0.95, 1.75), (x, 0.25, 1.65)),
        (h + "_Paw", h + "_Hock", (x, 0.25, 1.6), (x, 0.12, 1.05)),
    ]


BONES = [
    ("Root", None, (0, 0, 0), (0, 0.4, 0)),
    ("Pelvis", "Root", (0, 2.25, 1.25), (0, 2.2, 0.6)),
    ("Spine", "Pelvis", (0, 2.2, 0.6), (0, 2.2, -0.1)),
    ("Chest", "Spine", (0, 2.2, -0.1), (0, 2.2, -0.9)),
    ("Neck", "Chest", (0, 2.55, -0.95), (-0.15, 2.85, -1.35)),
    ("Head", "Neck", (-0.15, 2.85, -1.35), (-0.35, 2.85, -1.95)),
    ("Tail1", "Pelvis", (0, 2.2, 1.6), (0, 2.2, 2.0)),
] + leg("R", 0.47) + leg("L", -0.47)
RADIUS = {"Pelvis": 0.35, "Spine": 0.4, "Chest": 0.35}
MASK = {}
for s, sg in (("R", 1), ("L", -1)):
    for part, top in (("F%s_Shoulder", 2.3), ("F%s_Elbow", 1.6), ("F%s_Paw", 0.6)):
        MASK[part % s] = lambda x, y, z, sg=sg, top=top: (x * sg > 0) & (y < top) & (z < 0)
    for part, top in (("H%s_Hip", 2.2), ("H%s_Knee", 1.6), ("H%s_Hock", 1.15), ("H%s_Paw", 0.45)):
        MASK[part % s] = lambda x, y, z, sg=sg, top=top: (x * sg > 0) & (y < top) & (z > 0.3)
SMOOTH = 10
NOSKIN = ["Root"]
