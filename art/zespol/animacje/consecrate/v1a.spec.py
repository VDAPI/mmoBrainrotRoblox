HEADER = """Consecrate v1a "the pillar": the mace swings up at the right side, turns head down in one even arc during a hop, and
the whole body, turned towards it, drives it into the ground right of the character at the hit (beside the legs, so the
player's camera sees it). With the second wave (0.75 s) the left palm, lifted out to the left, comes down on the pommel and
drives the pillar deeper; then the mace is pulled out and the feet step back to the stance."""
META = {"recover": 0.3, "hit": 0.25, "trail": (0.08, 0.28), "run": True}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
RW = (0.55, -1.95, 0.5); LW = (-0.86, -1.95, -0.35)  # the wide stance: the right foot behind the pillar


def p(root, waist, rs, re, rw, ls, le, neck=(1, 0, 0)):  # both arms solved together, kept out of the torso between the keys too
    return {"root": root, "waist": waist, "rShoulder": rs, "rElbow": [re, 0, 0], "rWrist": rw,
            "lShoulder": ls, "lElbow": [le, 0, 0], "neck": list(neck)}


KEYS = [
 (0.06, "load: knees bend, the mace rises at the right side, the left hand comes across", "out", {
   "pose": p([2, -8, 0, -0.2], [3, -14, 0], [20.5, -15.0, -8.5], 95.5, [-59.5, 0, -30.5],
             [-3.5, -12, 5], 94, [-4.8, 22.1, -1.4]),
   "rAnk": RA, "lAnk": LA}),
 (0.12, "off the ground: the mace halfway over, level, head out to the right", "linear", {
   "pose": p([3, -14, 0, 0.08], [6, -24, 0], [-0.5, -76.5, -80.5], 6.5, [-41, 0, -60],
             [16.5, -16, -8], 92.5, [-7.6, 38.4, -4.5]),
   "rAnk": (0.45, -1.72, 0.05), "lAnk": (-0.45, -1.72, -0.05)}),
 (0.18, "windup: top of the hop, mace head down over the spot, the left hand meets the pommel", "linear", {
   "pose": p([4, -18, 0, 0.3], [8, -32, 0], [-63.5, -77.0, -69], 3, [-13.5, 0, 1.5],
             [85.5, -61, -26], 2.5, [-8.9, 50.7, -7.4]),
   "rAnk": (0.55, -1.5, 0.2), "lAnk": (-0.62, -1.5, -0.15)}),
 (0.25, "HIT: landing wide, the mace head on the ground beside the right leg, both hands on the shaft", "in", {
   "pose": p([-8, -20, 0, -0.56], [-16, -34, 0], [-32.5, -84.5, -53.5], 0.5, [-53.5, 0, 1.5],
             [64, -79, -30], 3.5, [7.0, 54.2, 15.7]),
   "rAnk": RW, "lAnk": LW}),
 (0.32, "settle: the weight sinks onto the mace", "snap", {
   "pose": p([-9, -20, 0, -0.66], [-18, -34, 0], [-32.5, -82.5, -57], 0, [-54, 0, 4.5],
             [61.5, -84, -34], 10.5, [9.1, 54.7, 17.7]),
   "rAnk": RW, "lAnk": LW}),
 (0.54, "the left palm rises out to the left, the right hand keeps the pillar", "inOut", {
   "pose": p([-6, -18, 0, -0.56], [-13, -24, 0], [-28.0, -90, -46.5], 5.5, [-58.0, 0, -19.5],
             [169, 15.5, -46], 67, [10.3, 42.8, 10.6]),
   "rAnk": RW, "lAnk": LW}),
 (0.75, "second wave: the palm and the knees drive the pillar down", "in", {
   "pose": p([-10, -20, 0, -0.68], [-19, -34, 0], [-28, -78, -57.5], 0, [-54.5, 0, -12.0],
             [66.5, -63.5, -14], 9.5, [10.5, 55.0, 18.9]),
   "rAnk": RW, "lAnk": LW}),
 (0.88, "release: mace out of the ground, right foot steps in", "inOut", {
   "pose": p([-5, -10, 0, -0.34], [-9, -14, 0], [26, -67, -39], 0, [-60, 0, -60],
             [-47.0, 9.5, -9.5], 118.5, [13.1, 24.6, 4.6]),
   "rAnk": (0.45, -1.72, 0.25), "lAnk": LW}),
 (0.98, "left foot steps in", "inOut", {
   "pose": p([-2, -4, 0, -0.16], [-4, -4, 0], [20.0, -14.5, -10], 27.0, [-41.5, 0, 13.0],
             [-29, -17.0, -10], 68.5, [6.0, 8.0, 0.7]),
   "rAnk": RA, "lAnk": (-0.58, -1.72, -0.18)}),
 (1.08, "stance", "inOut", {
   "pose": p([0, 0, 0, -0.05], [-1, 0, 0], [12, -14, 2], 45, [-30, 0, 0], [-8, -14, -6], 24),
   "rAnk": RA, "lAnk": LA}),
]
