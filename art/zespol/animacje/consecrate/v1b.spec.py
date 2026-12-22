HEADER = """Consecrate v1b "the seal": the right knee comes up with the mace raised like a banner, then the foot stamps the seal at
the hit while the mace head strikes the ground beside it and the left palm presses the light down. The back stays upright;
the eyes go down to the seal; a shorter stamp comes with the second wave (0.75 s)."""
META = {"recover": 0.3, "hit": 0.25, "trail": (0.12, 0.3), "run": True}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
RF = (0.72, -1.95, -0.8)  # the stamped foot
UP = [106, -30, 10, 25, -60, -60]
DOWN = [12, -90, -31, 0, -60, -60]
KEYS = [
 (0.08, "gather: weight on the left leg, mace rising at the side, left palm up", "out", {
   "pose": {"root": [2, -3, 0, -0.12], "waist": [2, -6, 0], "lWrist": [-20, 0, 0]},
   "arm": ((1.6, 0.9, -0.7), 45, -60), "off": (-1.0, 0.7, -0.9), "rAnk": (0.4, -1.65, -0.25), "lAnk": LA}),
 (0.17, "windup: tall on one leg, right knee high, mace up like a banner, left palm gathers the light", "inOut", {
   "pose": {"root": [4, -4, 0, 0.0], "waist": [8, -6, 0], "lWrist": [30, 0, 0]},
   "arm": ((1.6, 2.2, -0.3), 75, -90, UP), "off": (-1.15, 1.35, -1.05), "rAnk": (0.5, -0.8, -0.8), "lAnk": LA}),
 (0.25, "HIT: the foot stamps, the mace head strikes the ground beside it, left palm presses down", "in", {
   "look": (-15, 0), "pose": {"root": [-3, -8, 0, -0.42], "waist": [-7, -8, -8], "lWrist": [55, 0, 0]},
   "arm": ((1.45, -0.38, -0.45), -58, -70, DOWN), "off": (-1.55, 0.05, -0.6), "rAnk": RF, "lAnk": LA}),
 (0.32, "settle: the weight sinks into the front leg", "snap", {
   "look": (-16, 0), "pose": {"root": [-4, -8, 0, -0.56], "waist": [-9, -8, -6], "lWrist": [58, 0, 0]},
   "arm": ((1.45, -0.42, -0.45), -58, -70, DOWN), "off": (-1.6, -0.1, -0.55), "rAnk": RF, "lAnk": LA}),
 (0.58, "the foot and the mace head lift for the second wave", "inOut", {
   "look": (-8, 0), "pose": {"root": [1, -7, 0, -0.24], "waist": [0, -8, -3], "lWrist": [30, 0, 0]},
   "arm": ((1.45, 0.0, -0.5), -34, -70, DOWN), "off": (-1.6, 0.75, -0.7), "rAnk": (0.68, -1.45, -0.8), "lAnk": LA}),
 (0.75, "second wave: a shorter stamp, mace and palm press again", "in", {
   "look": (-15, 0), "pose": {"root": [-4, -8, 0, -0.5], "waist": [-8, -8, -7], "lWrist": [58, 0, 0]},
   "arm": ((1.45, -0.4, -0.45), -58, -70, DOWN), "off": (-1.6, -0.1, -0.55), "rAnk": RF, "lAnk": LA}),
 (0.9, "the foot lifts off the seal", "inOut", {
   "pose": {"root": [-1, -3, 0, -0.18], "waist": [-3, -4, -2], "lWrist": [20, 0, 0]},
   "arm": ((1.35, -0.15, -0.55), -25, -45, [20, -50, -10, 15, -45, 0]), "off": (-1.2, -0.05, -0.4),
   "rAnk": (0.54, -1.72, -0.4), "lAnk": LA}),
 (1.02, "stance", "inOut", {
   "pose": {"root": [0, 0, 0, -0.05], "waist": [-1, 0, 0], "lWrist": [4, 0, 0],
            "rShoulder": [14, -10, 6], "rElbow": [45, 0, 0], "rWrist": [-30, 0, 0]},
   "off": (-0.98, -0.12, -0.18), "rAnk": RA, "lAnk": LA}),
]
