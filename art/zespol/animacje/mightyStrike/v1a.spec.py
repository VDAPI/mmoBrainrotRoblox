HEADER = """Mighty Strike v1a: diagonal cut from over the right shoulder (example spec; v1a.luau came from an earlier solver)."""
META = {"recover": 0.3, "hit": 0.3, "trail": (0.2, 0.42)}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
FRONT = (0.40, -1.95, -0.85)
KEYS = [
 (0.09, "draw: blade rising, weight back, shield out", "out", {
   "pose": {"root": [4, -8, 0, -0.15], "waist": [6, -18, 0], "lShoulder": [62, 18, -8], "lElbow": [50, 0, 0]},
   "arm": ((0.95, 1.85, 0.2), 55, 175, [130,0,30,90,-30,0]), "arm2h": ((0.55, 1.8, 0.2), 55, 175), "rAnk": RA, "lAnk": LA}),
 (0.18, "windup: cocked over the shoulder, front foot up", "inOut", {
   "pose": {"root": [6, -14, 0, -0.22], "waist": [10, -28, 0], "lShoulder": [80, 22, -10], "lElbow": [22, 0, 0]},
   "arm": ((0.9, 2.35, 0.55), 22, 168, [165,0,25,60,-40,0]), "arm2h": ((0.45, 2.3, 0.5), 22, 172), "rAnk": (0.38, -1.62, -0.3), "lAnk": LA}),
 (0.3, "HIT: stamp, blade points at the target, going down-left", "in", {
   "pose": {"root": [-12, 6, 0, -0.22], "waist": [-14, 12, 0], "lShoulder": [-15, 0, -22], "lElbow": [45, 0, 0]},
   "arm": ((0.35, 0.3, -1.4), -16, 12, [70,10,-5,10,-60,0]), "arm2h": ((0.05, 0.3, -1.3), -14, 8, [70,15,-10,10,-60,0]), "rAnk": FRONT, "lAnk": LA}),
 (0.38, "follow-through: low at the left hip", "snap", {
   "pose": {"root": [-16, 14, 0, -0.42], "waist": [-18, 26, 0], "lShoulder": [-30, 0, -30], "lElbow": [55, 0, 0]},
   "arm": ((-0.55, -0.35, -0.95), -42, 62, [30,30,-35,5,-50,0]), "rAnk": FRONT, "lAnk": LA}),
 (0.52, "hold, a small rebound", "inOut", {
   "pose": {"root": [-12, 12, 0, -0.36], "waist": [-12, 20, 0], "lShoulder": [-18, 0, -24], "lElbow": [48, 0, 0]},
   "arm": ((-0.35, -0.2, -1.0), -30, 50, [38,25,-28,10,-45,0]), "rAnk": FRONT, "lAnk": LA}),
 (0.64, "front foot steps back", "inOut", {
   "pose": {"root": [-3, 4, 0, -0.12], "waist": [-3, 6, 0], "lShoulder": [5, 0, -10], "lElbow": [30, 0, 0]},
   "arm": ((0.75, 0.0, -0.8), -5, 10, [30,0,0,30,-40,0]), "arm2h": ((0.35, 0.1, -1.0), -10, 8), "rAnk": (0.36, -1.8, -0.22), "lAnk": LA}),
]

VARIANTS = [{"weapon": "slash2h", "two": True, "trail": (0.2, 0.42), "keys": [
    (t, n, e, {**s, "arm": s.get("arm2h", s["arm"])}) for t, n, e, s in KEYS]}]
