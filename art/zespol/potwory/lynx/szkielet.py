"""Lynx (also snowLeopard): a cat's skeleton, 29 bones: a loose shoulder blade over each fore leg, a back that bends in
three places, two neck bones, ears, a jaw, the long hind foot (hock to toes) of its own.

The meshes are the straightened ones (prostuj.py, the head looks ahead):
  python3 art/zespol/potwory/lynx/prostuj.py MESH_DIR /tmp/lynx_prosty
  python3 tools/anim/rigskin/rigskin.py art/zespol/potwory/lynx/szkielet.py --meshes /tmp/lynx_prosty --out OUT ...
The left hind leg stands half a paw further back than the right (Data/MonsterRigs/lynx `footShift`)."""
MODEL = "lynx"

BONES = [
    ("Root", None, (0, 0, 0), (0, 0.4, 0)),
    ("Pelvis", "Root", (0, 1.95, 1.2), (0, 2.0, 0.75)),
    ("Spine1", "Pelvis", (0, 2.0, 0.7), (0, 1.98, 0.3)),
    ("Spine2", "Spine1", (0, 1.98, 0.25), (0, 1.95, -0.15)),
    ("Chest", "Spine2", (0, 1.95, -0.2), (0, 1.95, -0.95)),
    ("Neck1", "Chest", (0, 2.2, -0.95), (0, 2.45, -1.2)),
    ("Neck2", "Neck1", (0, 2.45, -1.2), (0, 2.75, -1.5)),
    ("Head", "Neck2", (0, 2.75, -1.5), (0, 2.8, -2.1)),
    ("Jaw", "Head", (0, 2.62, -1.72), (0, 2.52, -2.1)),
    ("EarR", "Head", (0.33, 3.12, -1.58), (0.42, 3.5, -1.62)),
    ("EarL", "Head", (-0.33, 3.12, -1.58), (-0.42, 3.5, -1.62)),
    ("Tail1", "Pelvis", (0, 2.1, 1.52), (0, 2.06, 1.75)),
    ("Tail2", "Tail1", (0, 2.06, 1.75), (0, 2.04, 2.0)),
    # right fore, left fore (the shoulder blade turns about its middle, so its top works under the back's skin)
    ("FR_Blade", "Chest", (0.36, 2.15, -0.72), (0.3, 2.62, -0.52)),
    ("FR_Shoulder", "FR_Blade", (0.38, 1.72, -0.92), (0.38, 1.18, -0.56)),
    ("FR_Elbow", "FR_Shoulder", (0.38, 1.15, -0.55), (0.35, 0.42, -0.79)),
    ("FR_Paw", "FR_Elbow", (0.34, 0.33, -0.83), (0.34, 0.14, -1.2)),
    ("FL_Blade", "Chest", (-0.38, 2.15, -0.7), (-0.31, 2.62, -0.5)),
    ("FL_Shoulder", "FL_Blade", (-0.4, 1.72, -0.88), (-0.43, 1.18, -0.48)),
    ("FL_Elbow", "FL_Shoulder", (-0.43, 1.15, -0.47), (-0.44, 0.42, -0.69)),
    ("FL_Paw", "FL_Elbow", (-0.45, 0.33, -0.73), (-0.53, 0.14, -1.08)),
    # right hind, left hind
    ("HR_Hip", "Pelvis", (0.34, 1.95, 1.18), (0.45, 1.25, 0.92)),
    ("HR_Knee", "HR_Hip", (0.46, 1.2, 0.92), (0.56, 0.9, 1.65)),
    ("HR_Hock", "HR_Knee", (0.57, 0.87, 1.72), (0.64, 0.36, 1.52)),
    ("HR_Paw", "HR_Hock", (0.66, 0.27, 1.47), (0.66, 0.14, 1.12)),
    ("HL_Hip", "Pelvis", (-0.34, 1.95, 1.18), (-0.45, 1.25, 0.95)),
    ("HL_Knee", "HL_Hip", (-0.46, 1.2, 0.95), (-0.52, 0.92, 1.75)),
    ("HL_Hock", "HL_Knee", (-0.53, 0.9, 1.83), (-0.61, 0.36, 1.84)),
    ("HL_Paw", "HL_Hock", (-0.64, 0.27, 1.82), (-0.65, 0.14, 1.48)),
]
RADIUS = {"Pelvis": 0.42, "Spine1": 0.57, "Spine2": 0.6, "Chest": 0.6, "Neck1": 0.48, "Neck2": 0.43, "Head": 0.34,
          "FR_Blade": 0.4, "FL_Blade": 0.4, "Jaw": 0.6, "Tail1": 0.2, "HR_Hip": 0.22, "HL_Hip": 0.22, "FR_Shoulder": 0.2, "FL_Shoulder": 0.2}
MASK = {
    # under the line of the lips, back to the corner of the mouth
    "Jaw": lambda x, y, z: (z < -1.8) & (y < 2.6 + 0.06 * (z < -1.95)) & (abs(x) < 0.3),
    "Tail1": lambda x, y, z: (z > 1.5) & (abs(x) < 0.25) & (y > 1.8),
    "Tail2": lambda x, y, z: (z > 1.75) & (abs(x) < 0.25) & (y > 1.8),
    "Neck1": lambda x, y, z: (z < -0.75) & (y > 1.6),
    "Neck2": lambda x, y, z: (z < -0.95) & (y > 1.9),
    "Head": lambda x, y, z: (z < -1.15) & (y > 2.1),
}
for s, sg in (("R", 1), ("L", -1)):
    def side(f, sg=sg):
        return lambda x, y, z: f(x * sg, y, z)

    MASK["Ear" + s] = side(lambda x, y, z: (x > 0.15) & (y > 3.26 - (x - 0.17) * 0.75) & (z > -1.8) & (z < -1.35))
    MASK[f"F{s}_Blade"] = side(lambda x, y, z: (x > 0.1) & (y > 1.5) & (y < 2.8) & (z > -1.2) & (z < -0.15))
    MASK[f"F{s}_Shoulder"] = side(lambda x, y, z: (x > 0.1) & (y < 1.95) & (y > 0.85) & (z > -1.25) & (z < -0.1))
    MASK[f"F{s}_Elbow"] = side(lambda x, y, z: (x > 0.02) & (y < 1.4) & (z < -0.05))
    MASK[f"F{s}_Paw"] = side(lambda x, y, z: (x > 0) & (y < 0.5) & (z < 0))
    MASK[f"H{s}_Hip"] = side(lambda x, y, z: (x > 0.08) & (y < 2.25) & (z > 0.4))
    MASK[f"H{s}_Knee"] = side(lambda x, y, z: (x > 0.1) & (y < 1.45) & (z > 0.5))
    MASK[f"H{s}_Hock"] = side(lambda x, y, z: (x > 0.1) & (y < 1.1) & (z > 1.2))
    MASK[f"H{s}_Paw"] = side(lambda x, y, z: (x > 0) & (y < 0.45) & (z > 0.5))
SMOOTH = {"": 14, "Jaw": 2, "EarR": 3, "EarL": 3,
          # the skin behind the elbow stretches over a wide strip as the arm swings back
          "FR_Blade": 30, "FR_Shoulder": 30, "FL_Blade": 30, "FL_Shoulder": 30}
NOSKIN = ["Root"]
