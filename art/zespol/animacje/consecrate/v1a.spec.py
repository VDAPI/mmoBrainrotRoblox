HEADER = """Consecrate v1a "the pillar": a hop with the mace turned head down in both hands, then the whole body drives it into
the ground at the hit. With the second wave (0.75 s) the left palm comes down on the pommel and drives the pillar deeper;
then the mace is pulled out and the feet step back to the stance."""
META = {"recover": 0.3, "hit": 0.25, "trail": (0.08, 0.28), "run": True}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
RW = (0.86, -1.95, -0.35); LW = (-0.86, -1.95, -0.35)  # the wide stance around the mace


def r(sx, sy, sz, elbow, wx, wz=0):
    return {"rShoulder": [sx, sy, sz], "rElbow": [elbow, 0, 0], "rWrist": [wx, 0, wz]}


def l(sx, sy, sz, elbow):  # the elbow kept out of the chest (checked against the torso between the keys too)
    return {"lShoulder": [sx, sy, sz], "lElbow": [elbow, 0, 0]}


HIT = [-59, -64, -76, 24, -60, 19]
KEYS = [
 (0.09, "load: knees bend, mace cocked high by the right ear, left hand comes to it", "out", {
   "pose": {"root": [2, -4, 0, -0.22], "waist": [3, -10, 0], **r(87, -72, -56, 80, -20), **l(38, -18, -5, 98)},
   "rAnk": RA, "lAnk": LA}),
 (0.17, "windup: off the ground, mace turned head down over the spot, both hands on it", "inOut", {
   "pose": {"root": [4, 0, 0, 0.3], "waist": [8, 0, 0], **l(61, -90, -59, 36)},
   "arm": ((0.4, 1.95, -1.0), -62, 4, [-81, -75, -76, 0, -19, -60]),
   "rAnk": (0.62, -1.5, -0.05), "lAnk": (-0.62, -1.5, -0.05)}),
 (0.25, "HIT: landing wide, mace head on the ground between the feet, both hands on the shaft", "in", {
   "pose": {"root": [-8, 0, 0, -0.5], "waist": [-18, 0, 0], **l(25, -84, -54, 56)},
   "arm": ((0.1, -0.2, -1.22), -84, 0, HIT), "rAnk": RW, "lAnk": LW}),
 (0.32, "settle: the weight sinks onto the mace", "snap", {
   "pose": {"root": [-9, 0, 0, -0.6], "waist": [-20, 0, 0], **l(23, -82, -55, 65)},
   "arm": ((0.1, -0.25, -1.24), -85, 0, HIT), "rAnk": RW, "lAnk": LW}),
 (0.56, "the left palm rises, the right hand keeps the pillar", "inOut", {
   "pose": {"root": [-6, 2, 0, -0.5], "waist": [-15, 8, 0], **l(102, -73, -34, 60), "lWrist": [30, 0, 0]},
   "arm": ((0.1, -0.2, -1.2), -84, 0, HIT), "rAnk": RW, "lAnk": LW}),
 (0.75, "second wave: the palm and the knees drive the pillar down", "in", {
   "pose": {"root": [-10, 0, 0, -0.62], "waist": [-21, 0, 0], **l(29, -76, -45, 69), "lWrist": [0, 0, 0]},
   "arm": ((0.1, -0.25, -1.24), -85, 0, HIT), "rAnk": RW, "lAnk": LW}),
 (0.88, "release: mace out of the ground, right foot steps in", "inOut", {
   "pose": {"root": [-5, 0, 0, -0.34], "waist": [-9, 4, 0], **r(1, -74, -78, 14, -43), **l(-10, -53, -48, 73)},
   "rAnk": (0.55, -1.72, -0.18), "lAnk": LW}),
 (0.98, "left foot steps in", "inOut", {
   "pose": {"root": [-2, 0, 0, -0.16], "waist": [-4, 4, 0], **r(3, -72, -34, 21, -56), **l(-26, -59, -27, 59)},
   "rAnk": RA, "lAnk": (-0.58, -1.72, -0.18)}),
 (1.08, "stance", "inOut", {
   "pose": {"root": [0, 0, 0, -0.05], "waist": [-1, 0, 0], **r(12, -14, 2, 45, -30), **l(-8, -14, -6, 24)},
   "rAnk": RA, "lAnk": LA}),
]
