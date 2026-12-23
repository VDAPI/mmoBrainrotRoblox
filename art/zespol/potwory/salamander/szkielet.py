"""Fire salamander: a small biped (Logic/BipedPose's bone names), its long tail in three joints, both ears on one bone.

The legs stand unevenly at rest (the right foot ahead and turned out, the left one behind), so each side has its own
joints. Tail1 swings the whole tail, Tail2 lifts it, Flame is the burning end; the pose keys that drive them and the
ears: src/shared/Data/MonsterRigs/salamander.luau.
"""
MODEL = "salamander"

BONES = [
    ("Hips", None, (0.03, 0.5, -0.4), (0.02, 0.6, -0.46)),
    ("Spine", "Hips", (0.02, 0.64, -0.48), (0.01, 0.78, -0.54)),
    ("Spine1", "Spine", (0.01, 0.8, -0.55), (0, 0.93, -0.58)),
    ("Spine2", "Spine1", (0, 0.95, -0.58), (0, 1.12, -0.59)),
    ("Neck", "Spine2", (0, 1.16, -0.59), (0, 1.34, -0.62)),
    ("Head", "Neck", (0, 1.38, -0.62), (-0.02, 1.48, -1.0)),
    ("Ears", "Head", (0, 1.5, -0.62), (0, 1.62, -0.46)),
    ("RightArm", "Spine2", (0.2, 1.05, -0.58), (0.36, 0.9, -0.57)),
    ("RightForeArm", "RightArm", (0.37, 0.88, -0.58), (0.38, 0.77, -0.88)),
    ("RightHand", "RightForeArm", (0.38, 0.76, -0.92), (0.36, 0.62, -1.02)),
    ("LeftArm", "Spine2", (-0.2, 1.05, -0.54), (-0.37, 0.9, -0.43)),
    ("LeftForeArm", "LeftArm", (-0.38, 0.88, -0.42), (-0.44, 0.74, -0.62)),
    ("LeftHand", "LeftForeArm", (-0.44, 0.72, -0.65), (-0.45, 0.58, -0.71)),
    ("RightUpLeg", "Hips", (0.2, 0.5, -0.5), (0.36, 0.38, -0.64)),
    ("RightLeg", "RightUpLeg", (0.37, 0.35, -0.65), (0.35, 0.18, -0.47)),
    ("RightFoot", "RightLeg", (0.35, 0.14, -0.46), (0.5, 0.04, -0.7)),
    ("LeftUpLeg", "Hips", (-0.18, 0.5, -0.36), (-0.36, 0.38, -0.45)),
    ("LeftLeg", "LeftUpLeg", (-0.37, 0.35, -0.46), (-0.32, 0.18, -0.23)),
    ("LeftFoot", "LeftLeg", (-0.32, 0.14, -0.21), (-0.52, 0.04, -0.34)),
    ("Tail1", "Hips", (0.08, 0.36, -0.08), (0.14, 0.26, 0.1)),
    ("Tail2", "Tail1", (0.17, 0.22, 0.18), (0.29, 0.14, 0.5)),
    ("Flame", "Tail2", (0.33, 0.15, 0.6), (0.42, 0.75, 0.92)),
]
RADIUS = {"Hips": 0.2, "Spine": 0.2, "Spine1": 0.2, "Spine2": 0.18, "Neck": 0.17, "Head": 0.19, "Tail1": 0.1}


def ear(x, y, z):
    return ((abs(x) > 0.225) & (z > -0.68) & (y > 1.41)) | ((abs(x) > 0.18) & (z > -0.56) & (y > 1.6))


# outside the belly's side: an arm or a leg never takes the trunk it lies against
def arm(sg):
    return lambda x, y, z: (x * sg > 0.17) & (y > 0.8) & (y < 1.18)


def low_arm(sg):
    return lambda x, y, z: ((x * sg > 0.27) | ((x * sg > 0.22) & (z < -0.82))) & (y > 0.5) & (y < 1.0)


def thigh(sg):
    return lambda x, y, z: (x * sg > 0.13) & (y < 0.68) & (z < -0.12)


def shin(sg):
    return lambda x, y, z: (x * sg > 0.2) & (y < 0.45) & (z < -0.1)


def trunk(x, y, z):
    return (abs(x) < 0.3) & (y > 0.2) & (z > -0.88)


MASK = {
    "Ears": ear,
    "Head": lambda x, y, z: (y > 1.24) & ~ear(x, y, z),
    "Neck": lambda x, y, z: (y > 1.05) & (y < 1.43) & ~ear(x, y, z),
    "Hips": trunk, "Spine": trunk, "Spine1": lambda x, y, z: trunk(x, y, z) & (y < 1.1), "Spine2": lambda x, y, z: trunk(x, y, z) & (y < 1.3),
    "Tail1": lambda x, y, z: z > -0.25,
    "Tail2": lambda x, y, z: z > 0.1,
    "Flame": lambda x, y, z: z > 0.3,
}
for side, sg in (("Right", 1), ("Left", -1)):
    MASK[side + "Arm"], MASK[side + "ForeArm"], MASK[side + "Hand"] = arm(sg), low_arm(sg), low_arm(sg)
    MASK[side + "UpLeg"], MASK[side + "Leg"], MASK[side + "Foot"] = thigh(sg), shin(sg), shin(sg)
SMOOTH = {"": 7, "Tail1": 16, "Tail2": 16, "Flame": 16, "Spine": 12, "Spine1": 12, "Spine2": 10, "Neck": 10, "Ears": 3}
