HEADER = """Holy Strike v1b: a pendulum from below. The mace swings back past the hip, passes low at the side and rises into the
target; the Cleric rises with it and ends tall, the mace held up like a torch."""
META = {"recover": 0.32, "hit": 0.25, "trail": (0.15, 0.36)}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
STEP = (-0.38, -1.95, -0.62)
KEYS = [
 (0.12, "windup: mace swung back past the hip, free palm forward, long step", "out", {
   "pose": {"root": [-6, -14, 0, -0.22], "waist": [-8, -22, 0], "lShoulder": [78, 4, 0], "lElbow": [12, 0, 0], "lWrist": [40, 0, 0],
            "rShoulder": [-52, 0, 14], "rElbow": [6, 0, 0], "rWrist": [-50, 0, 0]},
   "rAnk": RA, "lAnk": (-0.38, -1.75, -0.55)}),
 (0.19, "pass: the hips lead, mace low at the side", "in", {
   "pose": {"root": [-4, -4, 0, -0.3], "waist": [-6, -6, 0], "lShoulder": [58, 0, -24], "lElbow": [16, 0, 0], "lWrist": [10, 0, 0],
            "rShoulder": [6, 0, 16], "rElbow": [26, 0, 0], "rWrist": [-60, 0, 0]},
   "rAnk": RA, "lAnk": STEP}),
 (0.25, "HIT: arm straight ahead, mace head into the target from below, legs push up", "linear", {
   "pose": {"root": [0, 6, 0, -0.18], "waist": [4, 12, 0], "lShoulder": [18, 0, -44], "lElbow": [14, 0, 0], "lWrist": [-30, 0, 0]},
   "arm": ((0.5, 0.95, -1.45), 14, 4, [82,5,-10,8,-60,0]), "rAnk": (0.34, -1.9, -0.02), "lAnk": STEP}),
 (0.36, "follow-through: full height, mace lifted to the sky, palm low and open", "out", {
   "pose": {"root": [-2, 8, 0, -0.12], "waist": [8, 14, 0], "lShoulder": [-8, 0, -52], "lElbow": [8, 0, 0], "lWrist": [-45, 0, 0]},
   "arm": ((0.6, 2.35, -1.1), 74, 0, [140,5,-10,10,-60,0]), "rAnk": (0.34, -1.8, -0.05), "lAnk": STEP}),
 (0.47, "hold", "inOut", {
   "pose": {"root": [-2, 7, 0, -0.12], "waist": [6, 11, 0], "lShoulder": [-4, 0, -44], "lElbow": [10, 0, 0], "lWrist": [-38, 0, 0]},
   "arm": ((0.65, 2.15, -1.2), 68, 0, [130,5,-10,10,-60,0]), "rAnk": (0.34, -1.84, -0.03), "lAnk": STEP}),
 (0.58, "front foot steps back, mace comes down", "inOut", {
   "pose": {"root": [0, 3, 0, -0.04], "waist": [2, 5, 0], "lShoulder": [2, 0, -20], "lElbow": [12, 0, 0], "lWrist": [-14, 0, 0]},
   "arm": ((0.85, 0.7, -1.1), 25, 0, [60,0,0,25,-50,0]), "rAnk": RA, "lAnk": (-0.35, -1.83, -0.35)}),
]
