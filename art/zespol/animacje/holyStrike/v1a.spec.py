HEADER = """Holy Strike v1a: a solemn overhead blow. The Cleric rises to full height, the free palm shows the way, the mace
comes down in one vertical arc; the palm opens to the side at the hit. The back stays upright."""
META = {"recover": 0.32, "hit": 0.25, "trail": (0.17, 0.33)}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
STEP = (-0.36, -1.95, -0.5)
KEYS = [
 (0.08, "raise: mace up past the shoulder, palm towards the target, front foot off", "out", {
   "pose": {"root": [2, -4, 0, 0], "waist": [4, -10, 0], "lShoulder": [68, 6, -4], "lElbow": [22, 0, 0], "lWrist": [30, 0, 0]},
   "arm": ((1.0, 1.75, -0.35), 80, 180, [120,0,15,75,-20,0]), "rAnk": RA, "lAnk": (-0.36, -1.75, -0.3)}),
 (0.17, "windup: full height, mace high behind the head, palm on the target", "inOut", {
   "pose": {"root": [3, -6, 0, 0.06], "waist": [9, -14, 0], "lShoulder": [98, 8, 0], "lElbow": [6, 0, 0], "lWrist": [48, 0, 0]},
   "arm": ((0.95, 2.65, 0.1), 28, 180, [168,0,10,35,-20,0]), "rAnk": (0.34, -1.8, 0.0), "lAnk": (-0.36, -1.85, -0.44)}),
 (0.25, "HIT: mace head on the target, back upright, the free palm opens to the side", "in", {
   "pose": {"root": [-3, 4, 0, -0.1], "waist": [-7, 10, 0], "lShoulder": [52, 0, -62], "lElbow": [14, 0, 0], "lWrist": [-45, 0, 0]},
   "arm": ((0.45, 0.68, -1.45), 7, 5, [80,5,-10,10,-60,0]), "rAnk": (0.34, -1.9, 0.02), "lAnk": STEP}),
 (0.33, "follow-through: a firm stop just under the target, back still upright", "snap", {
   "pose": {"root": [-4, 6, 0, -0.18], "waist": [-9, 13, 0], "lShoulder": [44, 0, -76], "lElbow": [10, 0, 0], "lWrist": [-50, 0, 0]},
   "arm": ((0.35, 0.2, -1.35), -16, 7, [50,5,-15,10,-55,0]), "rAnk": (0.34, -1.88, 0.02), "lAnk": STEP}),
 (0.46, "hold: mace settles, palm still open", "inOut", {
   "pose": {"root": [-3, 4, 0, -0.16], "waist": [-6, 9, 0], "lShoulder": [36, 0, -56], "lElbow": [16, 0, 0], "lWrist": [-40, 0, 0]},
   "arm": ((0.45, 0.25, -1.3), -8, 6, [50,5,-15,10,-55,0]), "rAnk": (0.34, -1.93, 0.0), "lAnk": STEP}),
 (0.57, "front foot steps back", "inOut", {
   "pose": {"root": [-1, 1, 0, -0.05], "waist": [-2, 3, 0], "lShoulder": [16, 0, -24], "lElbow": [14, 0, 0], "lWrist": [-14, 0, 0]},
   "arm": ((0.78, 0.0, -0.8), 2, 4, [30,0,0,30,-40,0]), "rAnk": RA, "lAnk": (-0.35, -1.83, -0.25)}),
]
