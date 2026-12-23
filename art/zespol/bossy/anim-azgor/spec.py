"""The keys of Azgor's motions (poser.py explains the units). A key: K(segment, place, ease, body and feet, R = the right
palm, B = where the blade points (left, up degrees), L = the left palm (a point) or its place on the shaft)."""

# the stance: broad and hunched, the blade low out on his right in one hand, the left claw open ahead of him
G = dict(py=-0.19, pz=0.0, pyaw=0.04, ppitch=0.12, syaw=-0.04, spitch=0.3, hyaw=0.0, hpitch=-0.24, cRu=0.14, cLu=0.2,
         cRf=0.1, cLf=0.2, fLz=0.07, fLx=-0.11, fLyaw=0.14, fRz=-0.11, fRx=0.11, fRyaw=-0.16)
# the base of the blows kept as they were in v1 (eruption, brand, meteor, spawn, death)
G1 = dict(py=-0.12, pz=0.0, pyaw=0.04, ppitch=0.1, syaw=0.06, spitch=0.2, hyaw=-0.06, hpitch=-0.12, cRu=0.12, cLu=0.12,
          cRf=0.15, cLf=0.15, fLz=0.06, fLx=-0.05, fLyaw=0.12, fRz=-0.1, fRx=0.05, fRyaw=-0.1)
KEPT = {"eruption", "brand", "meteor", "spawn", "death"}
GUARD1 = (G1, (0.24, 0.8, 0.5), (-54, -14), -0.4)
GUARD = (G, (0.6, 0.8, 0.36), (-14, -20), (-0.6, 0.94, 0.5))


def K(seg, u, ease, b, R=None, B=None, L=None, stiff=0.1, near=0.07, flat=None):
    return dict(flat=flat, seg=seg, u=u, ease=ease, b=b, R=R, B=B, L=L, stiff=stiff, near=near)


def home(feet, R, B, L, at=0.5, **b):
    """The way back to the guard: the stepped feet picked up half way."""
    return [K("R", at, "in", dict(feet, py=-0.17, **b), R, B, L), "guard"]


W = -0.37  # the left hand's place on the shaft
STANCES = {
    # enraged: the blade cocked high over the right shoulder in one hand, the left claw thrown forward (the core bare)
    "RAGE": (dict(G, py=-0.22, pyaw=-0.16, syaw=-0.2, spitch=0.24, hyaw=0.32, hpitch=-0.28, cRu=0.4, cLu=0.2, fRz=-0.13,
                  fRx=0.13, fLx=-0.12), (0.66, 1.5, 0.12), (-150, 48), (-0.5, 1.12, 0.66)),
    # shielded: the broad side of the blade across his chest and throat, the left palm braced behind it, sunk low
    "SHIELD": (dict(G, py=-0.27, pyaw=0, syaw=-0.05, spitch=0.32, hyaw=0.05, hpitch=-0.12, cLf=0.4, cRf=0.2, fLz=0.04,
                    fRz=-0.06, fLx=-0.12, fRx=0.12), (0.34, 0.92, 0.5), (76, 38), 0.42),
}
FLAT = {"SHIELD": (0, 0)}  # where the blade's broad side faces

A = {}

A["hew"] = dict(
    note="hew (the regular blow): both fists on the shaft, the blade hauled up over the right shoulder while the right\n"
         "leg lifts; the leg comes down and the trunk throws the blade slantwise across the front, out past his left leg",
    strike=0.24, follow=0.45, recover=0.62, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.4, "inout", dict(py=-0.2, pz=0.03, pyaw=-0.25, syaw=-0.3, spitch=0.18, hyaw=0.35, fRz=-0.08),
          (0.5, 1.1, 0.25), (-110, 25), W),
        K("A", 0.85, "out", dict(py=-0.05, pz=0.08, pyaw=-0.36, syaw=-0.42, spitch=-0.1, sroll=-0.1, hyaw=0.6, hpitch=0.05,
                                 cRu=0.4, cLu=0.35, fRz=-0.24, fRy=0.16, fRp=0.2), (0.4, 1.74, 0.0), (-150, 42), W),
        K("A", 1, "inout", dict(py=-0.06, pz=0.1, pyaw=-0.42, syaw=-0.5, spitch=-0.14, sroll=-0.12, hyaw=0.7, hpitch=0.05,
                                cRu=0.42, cLu=0.35, fRz=-0.26, fRy=0.18, fRp=0.2), (0.44, 1.76, -0.04), (-156, 38), W),
        K("S", 0.6, "in", dict(py=-0.1, pz=-0.02, pyaw=-0.1, syaw=-0.05, spitch=0.14, hyaw=0.2, cRu=0.35, cLu=0.3,
                               fRz=-0.38, fRy=0.08), (0.34, 1.6, 0.5), (-10, 44), W),
        K("S", 1, "lin", dict(py=-0.34, pz=-0.2, pyaw=0.24, ppitch=0.18, syaw=0.42, spitch=0.55, sroll=0.08, hyaw=-0.4,
                              hpitch=-0.25, fRz=-0.44), (-0.08, 0.62, 0.74), (40, -28), W),
        K("F", 0.35, "out", dict(py=-0.38, pz=-0.21, pyaw=0.32, ppitch=0.2, syaw=0.56, spitch=0.6, sroll=0.12, hyaw=-0.55,
                                 hpitch=-0.28, fRz=-0.44), (-0.22, 0.58, 0.62), (62, -26), W),
        K("F", 1, "inout", dict(tremble=0.006, py=-0.43, pz=-0.19, pyaw=0.36, ppitch=0.2, syaw=0.64, spitch=0.66, sroll=0.15,
                                hyaw=-0.6, hpitch=-0.34, fRz=-0.44), (-0.28, 0.56, 0.56), (74, -24), W),
        *home(dict(fRz=-0.27, fRy=0.08), (0.18, 0.78, 0.62), (24, -24), W, syaw=0.2, spitch=0.36)])

A["rend"] = dict(
    note="rend (the second regular blow): the blade carried low round to his left in one hand, the back turned on the\n"
         "target, the left fist cocked behind; then a flat backhand rips through the front and on out to the right",
    strike=0.26, follow=0.45, recover=0.6, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.45, "inout", dict(py=-0.2, pyaw=0.25, syaw=0.3, spitch=0.28, hyaw=-0.3, cRf=0.3),
          (-0.02, 0.88, 0.6), (38, -14), (-0.66, 0.98, 0.1)),
        K("A", 1, "out", dict(py=-0.27, pz=0.04, pyaw=0.45, syaw=0.6, spitch=0.34, hyaw=-0.7, cRf=0.45, cRu=0.05,
                              fLz=-0.02, fLy=0.1), (-0.36, 0.98, 0.58), (72, 6), (-0.72, 1.12, -0.16)),
        K("S", 0.6, "in", dict(py=-0.28, pz=-0.04, pyaw=0.2, syaw=0.25, spitch=0.32, hyaw=-0.35, cRf=0.35, fLz=-0.16,
                               fLy=0.05), (-0.04, 0.9, 0.78), (44, -4), (-0.72, 1.05, -0.05)),
        K("S", 1, "lin", dict(py=-0.27, pz=-0.12, pyaw=-0.1, syaw=-0.12, spitch=0.32, hyaw=0.1, cRf=0.2, fLz=-0.24),
          (0.34, 0.86, 0.8), (-12, -10), (-0.7, 1.0, 0.1)),
        K("F", 0.4, "out", dict(py=-0.25, pz=-0.12, pyaw=-0.4, syaw=-0.55, spitch=0.26, hyaw=0.6, cRf=-0.1, fLz=-0.24),
          (0.72, 1.0, 0.36), (-70, 2), (-0.55, 1.1, 0.42)),
        K("F", 1, "inout", dict(py=-0.29, pz=-0.09, pyaw=-0.5, syaw=-0.7, spitch=0.2, sroll=-0.08, hyaw=0.78, cRf=-0.2,
                                fLz=-0.24), (0.74, 1.06, 0.08), (-104, 14), (-0.4, 1.0, 0.6)),
        *home(dict(fLz=-0.1, fLy=0.07), (0.52, 0.86, 0.42), (-76, -20), (-0.15, 0.95, 0.5), syaw=-0.2, pyaw=-0.18,
              hyaw=0.2)])

A["smash"] = dict(
    note="smash (the fourth regular blow): square to the target, up onto his toes with the blade hung straight down his\n"
         "back, both arms over the head; then the whole body folds and the blade falls dead ahead into the floor",
    strike=0.22, follow=0.5, recover=0.65, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.35, "inout", dict(py=-0.26, pyaw=0, syaw=0, spitch=0.36, hyaw=0, hpitch=-0.15, fRz=-0.08, fLz=0.02),
          (0.2, 0.78, 0.52), (-70, -5), W),
        K("A", 0.66, "inout", dict(py=-0.08, pz=0.04, pyaw=0, ppitch=0.02, syaw=0, spitch=0.0, hyaw=0, hpitch=-0.05, cRu=0.3,
                                   cLu=0.3, fRz=-0.07, fLz=0.02), (0.26, 1.62, 0.4), (-120, 50), W),
        K("A", 1, "out", dict(py=0.03, pz=0.07, pyaw=0, ppitch=-0.04, syaw=0, spitch=-0.26, hyaw=0, hpitch=0.05, cRu=0.5,
                              cLu=0.5, fRz=-0.06, fLz=0.02, fRp=-0.22, fLp=-0.22), (0.1, 1.98, -0.08), (-178, -38), W),
        K("S", 0.6, "in", dict(py=-0.06, pz=-0.04, pyaw=0, syaw=0, spitch=0.1, hyaw=0, hpitch=0, cRu=0.45, cLu=0.45,
                               fRz=-0.06, fLz=0.02), (0.1, 1.86, 0.52), (-4, 58), W),
        K("S", 1, "lin", dict(py=-0.38, pz=-0.1, pyaw=0, ppitch=0.36, syaw=0, spitch=0.74, hyaw=0, hpitch=-0.35,
                              fRz=-0.06, fLz=0.02, fRx=0.1, fLx=-0.1), (0.04, 0.54, 0.84), (0, -32), W),
        K("F", 0.3, "out", dict(py=-0.43, pz=-0.1, pyaw=0, ppitch=0.38, syaw=0, spitch=0.78, hyaw=0, hpitch=-0.38,
                                fRz=-0.06, fLz=0.02, fRx=0.1, fLx=-0.1), (0.04, 0.5, 0.84), (0, -28), W),
        K("F", 0.7, "inout", dict(tremble=0.01, py=-0.46, pz=-0.06, pyaw=-0.08, ppitch=0.36, syaw=-0.14, spitch=0.84,
                                  sroll=-0.08, hyaw=0.12, hpitch=-0.45, fRz=-0.06, fLz=0.02, fRx=0.1, fLx=-0.1),
          (0.08, 0.48, 0.78), (-8, -26), W),
        K("F", 1, "in", dict(py=-0.34, pz=-0.02, pyaw=0.06, ppitch=0.26, syaw=0.1, spitch=0.56, sroll=0.05, hyaw=-0.1,
                             hpitch=-0.3, fRz=-0.06, fLz=0.02, fRx=0.1, fLx=-0.1), (0.08, 0.68, 0.72), (6, -30), W),
        *home(dict(fRz=-0.09, fRx=0.07, fLz=0.05, fLx=-0.07), (0.16, 0.76, 0.64), (-26, -28), W, spitch=0.38)])

A["cleave"] = dict(
    note="the flame cleave (a 110 degree cone, W 1.2): sunk low, wrung round to the right until the blade points behind\n"
         "him at the height of the hips; the hips go first, then one flat arc from side to side through the whole front",
    strike=0.34, follow=0.6, recover=0.7, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.45, "inout", dict(py=-0.22, pz=0.03, pyaw=-0.35, syaw=-0.4, spitch=0.22, hyaw=0.55, cLf=0.35, fRz=0.0,
                                   fRy=0.0, fLx=-0.1), (0.56, 1.02, 0.22), (-112, -4), W),
        K("A", 1, "inout", dict(tremble=0.01, py=-0.32, pz=0.07, pyaw=-0.55, syaw=-0.62, spitch=0.26, hyaw=0.85, cLf=0.5,
                                fRz=0.05, fLx=-0.12, fLz=-0.04), (0.62, 0.98, 0.0), (-150, -6), W),
        K("S", 0.55, "in", dict(py=-0.32, pz=-0.02, pyaw=-0.05, syaw=-0.4, spitch=0.3, hyaw=0.4, cLf=0.3, fRz=0.05,
                                fLx=-0.12, fLz=-0.12, fLy=0.05), (0.6, 0.94, 0.42), (-72, -8), W),
        K("S", 1, "lin", dict(py=-0.32, pz=-0.12, pyaw=0.22, syaw=0.12, spitch=0.34, hyaw=-0.15, cRf=0.3, fRz=0.05,
                              fLx=-0.12, fLz=-0.24), (0.16, 0.84, 0.82), (0, -16), W),
        K("F", 0.35, "out", dict(py=-0.31, pz=-0.13, pyaw=0.46, syaw=0.62, spitch=0.32, hyaw=-0.55, cRf=0.5, fRz=0.05,
                                 fLx=-0.12, fLz=-0.24), (-0.32, 0.9, 0.62), (84, -8), (-0.6, 0.86, 0.1)),
        K("F", 1, "inout", dict(py=-0.38, pz=-0.09, pyaw=0.6, syaw=0.84, spitch=0.4, sroll=0.1, hyaw=-0.85, cRf=0.5,
                                fRz=0.05, fRp=-0.25, fLx=-0.12, fLz=-0.24), (-0.44, 1.0, 0.44), (116, 6),
          (-0.66, 0.9, -0.06)),
        *home(dict(fRz=-0.02, fRy=0.06, fLz=-0.1, fLx=-0.08, fLy=0.03), (0.02, 0.88, 0.62), (28, -20), (-0.36, 0.86, 0.38),
              pyaw=0.26, syaw=0.3, hyaw=-0.3)])

A["flameWall"] = dict(
    note="the flame wall (W 1.8, a line of fire 40 studs long): the left hand laid along the line, the blade dragged\n"
         "behind him with its point in the floor; then ripped up along the line, the body rising with it, the blade high",
    strike=0.34, follow=0.7, recover=0.7, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.4, "inout", dict(py=-0.26, pz=0.06, pyaw=-0.42, syaw=-0.36, spitch=0.3, hyaw=0.65, hpitch=-0.15, fRz=0.2,
                                  fRy=0.0, fLz=-0.16), (0.62, 0.62, 0.0), (-138, -30), (-0.3, 1.24, 0.72)),
        K("A", 1, "inout", dict(tremble=0.012, py=-0.36, pz=0.1, pyaw=-0.54, syaw=-0.46, spitch=0.4, hyaw=0.85,
                                hpitch=-0.2, fRz=0.24, fLz=-0.18), (0.56, 0.56, -0.2), (-158, -33), (-0.2, 1.16, 0.78)),
        K("S", 0.55, "in", dict(py=-0.34, pz=-0.06, pyaw=-0.2, syaw=-0.25, spitch=0.45, hyaw=0.4, hpitch=-0.2, fRz=0.24,
                                fRy=0.03, fLz=-0.22), (0.62, 0.6, 0.3), (-74, -28), (-0.55, 1.0, 0.45)),
        K("S", 1, "lin", dict(py=-0.2, pz=-0.18, pyaw=0.12, syaw=0.2, spitch=0.28, hyaw=-0.15, hpitch=-0.2, cRu=0.2,
                              fRz=0.16, fLz=-0.26), (0.18, 0.96, 0.88), (0, 8), (-0.78, 0.95, 0.05)),
        K("F", 0.35, "out", dict(py=-0.05, pz=-0.16, pyaw=0.22, ppitch=0.02, syaw=0.3, spitch=-0.12, hyaw=-0.25,
                                 hpitch=-0.05, cRu=0.5, fRz=0.16, fRp=-0.25, fLz=-0.26), (0.12, 1.84, 0.6), (4, 66),
          (-0.78, 1.05, -0.05)),
        K("F", 0.7, "inout", dict(tremble=0.02, py=-0.02, pz=-0.13, pyaw=0.3, ppitch=0.0, syaw=0.42, spitch=-0.22, hyaw=-0.4,
                                  hpitch=-0.18, cRu=0.55, fRz=0.16, fRp=-0.3, fLz=-0.26), (0.06, 1.94, 0.46), (12, 82),
          (-0.8, 1.16, -0.12)),
        K("F", 1, "inout", dict(py=-0.14, pz=-0.13, pyaw=0.16, ppitch=0.04, syaw=0.2, spitch=0.04, hyaw=-0.15,
                                hpitch=-0.12, cRu=0.4, fRz=0.16, fRp=-0.15, fLz=-0.26), (0.26, 1.6, 0.62), (-10, 44),
          (-0.72, 0.98, 0.1)),
        *home(dict(fRz=0.0, fRy=0.08, fLz=-0.1), (0.26, 1.24, 0.6), (-28, 16), (-0.36, 0.95, 0.4), spitch=0.1,
              cRu=0.3)])

A["inferno"] = dict(
    note="the inferno (W 2.4, a ring of fire from his body): the blade barred over his bowed head in both fists, he folds\n"
         "over his core and keeps sinking, step by step, shaking harder; then he bursts open, arms and stance flung wide",
    strike=0.24, follow=0.9, recover=0.75, legs=True, full=True, lag=dict(head=0.04), keys=[
        K("A", 0.2, "inout", dict(py=-0.2, pyaw=0, ppitch=0.1, syaw=0, spitch=0.24, hyaw=0, hpitch=0.1, cRu=0.4, cLu=0.4,
                                  cRf=0.2, cLf=0.2, fRz=-0.02, fLz=0.0), (0.24, 1.62, 0.4), (76, 16), 0.36),
        K("A", 0.4, "inout", dict(tremble=0.008, py=-0.3, pyaw=0, ppitch=0.17, syaw=0, spitch=0.46, hyaw=0, hpitch=0.28,
                                  cRu=0.4, cLu=0.4, cRf=0.3, cLf=0.3, fRz=-0.02, fLz=0.0), (0.24, 1.46, 0.6), (76, 14), 0.36),
        K("A", 0.52, "lin", dict(tremble=0.012, py=-0.32, pyaw=0, ppitch=0.18, syaw=0.04, spitch=0.5, hyaw=0, hpitch=0.32,
                                 cRu=0.4, cLu=0.4, cRf=0.3, cLf=0.3, fRz=-0.02, fLz=0.0), (0.24, 1.42, 0.62), (78, 13), 0.36),
        K("A", 0.68, "inout", dict(tremble=0.018, py=-0.42, pyaw=0, ppitch=0.24, syaw=-0.04, spitch=0.64, hyaw=0, hpitch=0.42,
                                   cRu=0.42, cLu=0.42, cRf=0.35, cLf=0.35, fRz=-0.02, fLz=0.0), (0.24, 1.24, 0.72), (76, 12),
          0.36),
        K("A", 0.8, "lin", dict(tremble=0.024, py=-0.44, pyaw=0, ppitch=0.25, syaw=0.04, spitch=0.68, hyaw=0, hpitch=0.45,
                                cRu=0.42, cLu=0.42, cRf=0.35, cLf=0.35, fRz=-0.02, fLz=0.0), (0.24, 1.2, 0.73), (78, 11), 0.36),
        K("A", 1, "inout", dict(tremble=0.045, py=-0.58, pyaw=0, ppitch=0.32, syaw=0, spitch=0.84, hyaw=0, hpitch=0.55,
                                cRu=0.45, cLu=0.45, cRf=0.4, cLf=0.4, fRz=-0.02, fLz=0.0), (0.24, 0.94, 0.8), (76, 10), 0.36),
        K("S", 0.55, "in", dict(py=-0.3, pyaw=0, ppitch=0.12, syaw=0, spitch=0.28, hyaw=0, hpitch=0.1, cRu=0.3, cLu=0.3,
                                cRf=0.1, cLf=0.1, fRz=-0.02, fLz=0.0, fRx=0.13, fLx=-0.13, fRy=0.03, fLy=0.03),
          (0.58, 1.5, 0.56), (-30, 34), (-0.58, 1.42, 0.56)),
        K("S", 1, "lin", dict(py=-0.1, pz=-0.02, pyaw=0, ppitch=-0.04, syaw=0, spitch=-0.3, hyaw=0, hpitch=-0.35, cRu=0.4,
                             cLu=0.4, cRf=-0.35, cLf=-0.35, fRz=-0.02, fLz=0.0, fRx=0.16, fLx=-0.16),
          (0.92, 1.5, 0.08), (-72, 28), (-0.92, 1.5, 0.08)),
        K("F", 0.25, "out", dict(tremble=0.02, py=-0.14, pz=-0.03, pyaw=0, ppitch=-0.04, syaw=0, spitch=-0.38, hyaw=0,
                                 hpitch=-0.45, cRu=0.45, cLu=0.45, cRf=-0.4, cLf=-0.4, fRz=-0.02, fLz=0.0, fRx=0.16,
                                 fLx=-0.16), (0.95, 1.4, -0.02), (-86, 22), (-0.95, 1.4, -0.02)),
        K("F", 0.65, "inout", dict(tremble=0.024, py=-0.1, pz=-0.04, pyaw=0.03, ppitch=-0.05, syaw=0.12, spitch=-0.46, hyaw=0.1,
                                   hpitch=-0.52, cRu=0.5, cLu=0.5, cRf=-0.45, cLf=-0.45, fRz=-0.02, fLz=0.0, fRx=0.16,
                                   fLx=-0.16), (0.92, 1.56, -0.04), (-80, 34), (-0.94, 1.5, -0.1)),
        K("F", 1, "inout", dict(tremble=0.01, py=-0.2, pyaw=0, ppitch=0.03, syaw=0, spitch=-0.12, hyaw=0, hpitch=-0.3,
                                cRu=0.3, cLu=0.3, cRf=-0.25, cLf=-0.25, fRz=-0.02, fLz=0.0, fRx=0.16, fLx=-0.16),
          (0.88, 1.16, 0.1), (-74, 0), (-0.88, 1.16, 0.1)),
        *home(dict(fRz=-0.06, fRx=0.13, fRy=0.05, fLz=0.04, fLx=-0.13), (0.72, 0.98, 0.3), (-50, -10), (-0.7, 1.02, 0.36),
              spitch=0.06)])

A["eruption"] = dict(
    note="the eruption (W 2.0, pillars of fire under the fighters): the blade turned point down and raised in both\n"
         "fists over the brow; the plunge into the floor, a grind with the whole weight on the shaft, the wrench free",
    strike=0.22, follow=0.85, recover=0.75, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.35, "inout", dict(py=-0.22, pyaw=0, syaw=0, spitch=0.26, hyaw=0, fRz=-0.08, fLz=0.02),
          (0.22, 1.12, 0.56), (-60, -40), W),
        K("A", 0.7, "inout", dict(py=-0.02, pz=0.04, pyaw=0, ppitch=0, syaw=0, spitch=-0.12, hyaw=0, hpitch=0.2, cRu=0.45,
                                  cLu=0.45, fRz=-0.1, fLz=0.02), (0.12, 1.6, 0.5), (-8, -72), W),
        K("A", 1, "out", dict(tremble=0.012, py=0.03, pz=0.06, pyaw=0, ppitch=-0.03, syaw=0, spitch=-0.24, hyaw=0,
                              hpitch=0.3, cRu=0.55, cLu=0.55, fRz=-0.22, fRy=0.14, fLz=0.02, fLp=-0.15),
          (0.1, 1.76, 0.42), (0, -76), W),
        K("S", 1, "in", dict(py=-0.36, pz=-0.1, pyaw=0, ppitch=0.26, syaw=0, spitch=0.46, hyaw=0, hpitch=-0.2, fRz=-0.38,
                             fLz=0.1, fLp=-0.3), (0.06, 0.78, 0.66), (0, -64), W),
        K("F", 0.25, "out", dict(py=-0.42, pz=-0.12, pyaw=0.05, ppitch=0.3, syaw=0.05, spitch=0.52, hyaw=0, hpitch=-0.35,
                                 fRz=-0.38, fLz=0.1, fLp=-0.35), (0.06, 0.7, 0.66), (0, -62), W),
        K("F", 0.7, "inout", dict(tremble=0.012, py=-0.42, pz=-0.12, pyaw=-0.1, ppitch=0.3, syaw=-0.12, spitch=0.5,
                                  hyaw=0.2, hpitch=-0.42, fRz=-0.38, fLz=0.1, fLp=-0.35), (0.1, 0.7, 0.66), (-8, -62), W),
        K("F", 1, "in", dict(py=-0.26, pz=-0.05, pyaw=-0.05, ppitch=0.14, syaw=-0.1, spitch=0.22, hyaw=0.1, hpitch=-0.25,
                             fRz=-0.38, fLz=0.1, fLp=-0.1), (0.2, 0.98, 0.56), (-24, -50), W),
        *home(dict(fRz=-0.24, fRy=0.09, fLz=0.08), (0.24, 1.0, 0.52), (-42, -34), W, spitch=0.16)])

A["volcano"] = dict(
    note="the volcano heart (W 3.0, the blow the party shares): he digs the blade into the floor, hauls it up before his\n"
         "face, dips under its weight and stretches it straight up at the sky, shaking; then drives it upright into the\n"
         "floor between his feet and leans his whole weight on it",
    strike=0.34, follow=0.95, recover=0.95, legs=True, full=True, lag=dict(head=0.05), keys=[
        K("A", 0.16, "inout", dict(py=-0.48, pz=0.04, pyaw=0, ppitch=0.32, syaw=0, spitch=0.6, hyaw=0, hpitch=-0.45,
                                   fRz=0, fLz=0, fRx=0.13, fLx=-0.13), (0.12, 0.62, 0.62), (0, -36), W),
        K("A", 0.24, "lin", dict(tremble=0.018, py=-0.5, pz=0.05, pyaw=0, ppitch=0.33, syaw=0, spitch=0.64, hyaw=0,
                                 hpitch=-0.5, fRz=0, fLz=0, fRx=0.13, fLx=-0.13), (0.12, 0.6, 0.6), (0, -36), W),
        K("A", 0.46, "inout", dict(tremble=0.008, py=-0.14, pz=0.03, pyaw=0, ppitch=0, syaw=0, spitch=0.0, hyaw=0,
                                   hpitch=-0.1, cRu=0.35, cLu=0.35, cRf=0.3, cLf=0.3, fRz=0, fLz=0, fRx=0.13, fLx=-0.13),
          (0.1, 1.3, 0.56), (0, 80), W),
        K("A", 0.58, "inout", dict(tremble=0.012, py=-0.36, pz=0.03, pyaw=0, ppitch=0.08, syaw=0, spitch=0.18, hyaw=0,
                                   hpitch=-0.2, cRu=0.3, cLu=0.3, cRf=0.3, cLf=0.3, fRz=0, fLz=0, fRx=0.13, fLx=-0.13),
          (0.1, 1.02, 0.56), (0, 82), W),
        K("A", 0.76, "out", dict(tremble=0.016, py=-0.04, pz=0.0, pyaw=0, ppitch=-0.03, syaw=0, spitch=-0.14, hyaw=0,
                                 hpitch=-0.4, cRu=0.6, cLu=0.6, fRz=0, fLz=0, fRx=0.13, fLx=-0.13),
          (0.1, 1.98, 0.3), (0, 88), W),
        K("A", 1, "inout", dict(tremble=0.034, py=0.03, pz=0.02, pyaw=0, ppitch=-0.05, syaw=0, spitch=-0.26, hyaw=0,
                                hpitch=-0.5, cRu=0.75, cLu=0.75, fRz=0, fLz=0, fRx=0.13, fLx=-0.13, fRp=-0.25, fLp=-0.25),
          (0.1, 2.1, 0.16), (0, 90), W),
        K("S", 0.45, "in", dict(py=-0.06, pz=-0.01, pyaw=0, ppitch=0.04, syaw=0, spitch=0.06, hyaw=0, hpitch=0.05, cRu=0.55,
                                cLu=0.55, fRz=0, fLz=0, fRx=0.15, fLx=-0.15), (0.1, 1.78, 0.66), (0, 24), W),
        K("S", 0.72, "lin", dict(py=-0.2, pz=0.0, pyaw=0, ppitch=0.1, syaw=0, spitch=0.24, hyaw=0, hpitch=0.12, cRu=0.4,
                                 cLu=0.4, fRz=0, fLz=0, fRx=0.17, fLx=-0.17), (0.08, 1.46, 0.6), (0, -44), W),
        K("S", 1, "lin", dict(py=-0.46, pz=0.04, pyaw=0, ppitch=0.24, syaw=0, spitch=0.46, hyaw=0, hpitch=0.1, cRu=0.15,
                              cLu=0.15, cRf=0.25, cLf=0.25, fRz=0, fLz=0, fRx=0.2, fLx=-0.2, fRyaw=-0.35, fLyaw=0.35),
          (0.06, 0.78, 0.5), (0, -84), W),
        K("F", 0.2, "out", dict(py=-0.54, pz=0.04, pyaw=0, ppitch=0.28, syaw=0, spitch=0.56, hyaw=0, hpitch=0.2, cRf=0.25,
                                cLf=0.25, fRz=0, fLz=0, fRx=0.2, fLx=-0.2, fRyaw=-0.35, fLyaw=0.35),
          (0.06, 0.7, 0.52), (0, -84), W),
        K("F", 0.7, "inout", dict(tremble=0.022, py=-0.6, pz=0.03, pyaw=0.05, ppitch=0.32, syaw=0.12, spitch=0.66, hyaw=-0.05,
                                  hpitch=0.3, cRu=0.2, cLu=0.2, cRf=0.25, cLf=0.25, fRz=0, fLz=0, fRx=0.2, fLx=-0.2,
                                  fRyaw=-0.35, fLyaw=0.35), (0.06, 0.66, 0.54), (6, -80), W),
        K("F", 1, "inout", dict(tremble=0.01, py=-0.5, pz=0.04, pyaw=0, ppitch=0.24, syaw=-0.08, spitch=0.48, hyaw=0.05,
                                hpitch=-0.35, cRu=0.1, cLu=0.1, cRf=0.2, cLf=0.2, fRz=0, fLz=0, fRx=0.2, fLx=-0.2,
                                fRyaw=-0.35, fLyaw=0.35), (0.06, 0.72, 0.52), (-4, -82), W),
        K("R", 0.45, "in", dict(py=-0.26, pz=0, pyaw=0, ppitch=0.14, syaw=0, spitch=0.3, hyaw=0, hpitch=-0.25,
                                fRz=-0.05, fRx=0.15, fLz=0.03, fLy=0.07, fLx=-0.14), (0.2, 1.0, 0.56), (-20, -52), W),
        "guard"])

A["brand"] = dict(
    note="the cinder brand (W 1.2, a mark on one fighter): the blade drawn back over the shoulder like a javelin, its\n"
         "point already on the marked one; then run out level at the full length of the arm and held there, on him",
    strike=0.24, follow=0.75, recover=0.6, legs=True, lag=dict(head=0.04), keys=[
        K("A", 0.45, "inout", dict(py=-0.16, pz=0.05, pyaw=-0.3, syaw=-0.35, spitch=0.06, hyaw=0.55, hpitch=0, cRu=0.35,
                                   fRz=0.1, fLz=-0.1), (0.56, 1.5, 0.1), (-58, 40), (-0.24, 1.2, 0.56)),
        K("A", 1, "inout", dict(tremble=0.008, py=-0.2, pz=0.1, pyaw=-0.42, syaw=-0.55, spitch=0.0, hyaw=0.85, hpitch=0.05,
                                cRu=0.45, fRz=0.2, fLz=-0.16, fLy=0.0), (0.5, 1.56, -0.26), (6, -2),
          (-0.2, 1.36, 0.74)),
        K("S", 0.55, "in", dict(py=-0.22, pz=-0.02, pyaw=0.0, syaw=0.0, spitch=0.1, hyaw=0.0, hpitch=0, cRu=0.35, cRf=0.2,
                                fRz=0.2, fRp=-0.1, fLz=-0.3, fLy=0.07), (0.36, 1.42, 0.42), (4, -5),
          (-0.5, 1.15, 0.45), near=0.6),
        K("S", 1, "lin", dict(py=-0.24, pz=-0.2, pyaw=0.35, syaw=0.5, spitch=0.22, hyaw=-0.7, hpitch=-0.1, cRf=0.45,
                             cRu=0.2, fRz=0.2, fRp=-0.3, fLz=-0.36), (0.06, 1.28, 1.02), (0, -9), (-0.72, 0.95, -0.2), stiff=0.6),
        K("F", 0.2, "out", dict(py=-0.26, pz=-0.22, pyaw=0.38, syaw=0.54, spitch=0.24, hyaw=-0.75, hpitch=-0.1, cRf=0.5,
                                cRu=0.2, fRz=0.2, fRp=-0.32, fLz=-0.36), (0.05, 1.25, 1.04), (0, -11),
          (-0.72, 0.92, -0.22), stiff=0.6),
        K("F", 1, "inout", dict(tremble=0.006, py=-0.24, pz=-0.18, pyaw=0.34, syaw=0.5, spitch=0.2, hyaw=-0.68,
                                hpitch=-0.1, cRf=0.45, cRu=0.2, fRz=0.2, fRp=-0.28, fLz=-0.36), (0.06, 1.3, 1.0),
          (0, -7), (-0.7, 0.95, -0.15), stiff=0.6),
        *home(dict(fRz=0.04, fRy=0.05, fLz=-0.16, fLy=0.05), (0.2, 1.06, 0.72), (-28, -16), (-0.36, 0.98, 0.32),
              pyaw=0.16, syaw=0.24, hyaw=-0.3)])

A["fireballs"] = dict(
    note="the fireballs (W 1.4, five in a fan): the left claw tears a fistful of fire out of the floor, up and back over\n"
         "the shoulder; then hurls it off the open palm, the arm swept on across the fan; the blade waits on his right",
    strike=0.24, follow=0.6, recover=0.6, legs=True, lag=dict(head=0.04), keys=[
        K("A", 0.32, "inout", dict(py=-0.42, pz=0.0, pyaw=-0.1, ppitch=0.24, syaw=-0.2, spitch=0.56, sroll=0.12, hyaw=0.15,
                                   hpitch=-0.2, cLf=0.3, cLu=0, fLz=-0.12, fRz=0.1), (0.66, 0.85, 0.16), (-105, 24),
          (-0.42, 0.24, 0.6)),
        K("A", 0.72, "inout", dict(py=-0.14, pz=0.08, pyaw=0.3, syaw=0.42, spitch=-0.04, sroll=0.06, hyaw=-0.6,
                                   hpitch=0.05, cLu=0.4, cLf=-0.2, fLz=-0.16, fLy=0.04, fRz=0.14), (0.52, 0.9, 0.5),
          (-68, 34), (-0.66, 1.7, -0.22)),
        K("A", 1, "inout", dict(tremble=0.012, py=-0.16, pz=0.1, pyaw=0.36, syaw=0.52, spitch=-0.1, sroll=0.08, hyaw=-0.75,
                                hpitch=0.08, cLu=0.45, cLf=-0.25, fLz=-0.24, fLy=0.12, fRz=0.14), (0.5, 0.9, 0.52),
          (-64, 36), (-0.6, 1.76, -0.32)),
        K("S", 1, "in", dict(py=-0.26, pz=-0.16, pyaw=-0.24, syaw=-0.34, spitch=0.3, hyaw=0.45, hpitch=-0.15, cLf=0.4,
                             fLz=-0.38, fRz=0.14, fRp=-0.25, wLp=-0.8), (0.72, 0.95, 0.02), (-100, 26),
          (-0.16, 1.2, 0.94)),
        K("F", 0.4, "out", dict(py=-0.29, pz=-0.18, pyaw=-0.38, syaw=-0.52, spitch=0.34, hyaw=0.75, hpitch=-0.18,
                                cLf=0.5, fLz=-0.38, fRz=0.14, fRp=-0.28, wLp=-0.7), (0.72, 0.92, -0.08), (-112, 22),
          (0.16, 1.0, 0.92)),
        K("F", 1, "inout", dict(py=-0.37, pz=-0.16, pyaw=-0.48, syaw=-0.7, spitch=0.46, sroll=-0.1, hyaw=0.95, hpitch=-0.25,
                                cLf=0.55, fLz=-0.38, fRz=0.14, fRp=-0.36, wLp=-0.3), (0.7, 1.0, -0.2), (-132, 26),
          (0.34, 0.78, 0.72)),
        *home(dict(fLz=-0.16, fLy=0.08, fRz=0.02), (0.5, 0.9, 0.36), (-80, -4), (0.0, 0.92, 0.6), pyaw=-0.14,
              syaw=-0.2, hyaw=0.26)])

BAR = -0.45  # the left hand of a wide grip
A["magma"] = dict(
    note="the magma slam (W 1.2, magma bursting from where he stands): the shaft pressed crosswise over his head, the right\n"
         "knee hauled up to the belly; then the foot stamps down in a long low lunge and the blade is rammed flat along the\n"
         "floor, ploughs on and is wrenched out of the crack",
    strike=0.3, follow=0.65, recover=0.75, legs=True, full=True, lag=dict(head=0.05), keys=[
        K("A", 0.35, "inout", dict(py=-0.4, pz=0.03, pyaw=0, ppitch=0.24, syaw=0, spitch=0.44, hyaw=0, hpitch=-0.3,
                                   fRz=-0.02, fLz=0.0, fRx=0.08, fLx=-0.08), (0.3, 0.72, 0.52), (-88, 0), BAR),
        K("A", 0.78, "inout", dict(py=-0.04, pz=0.05, px=-0.06, pyaw=-0.1, ppitch=-0.04, syaw=-0.12, spitch=-0.14, sroll=0.08,
                                   hyaw=0.2, hpitch=0.05, cRu=0.6, cLu=0.6, fRz=-0.24, fRy=0.4, fRp=0.15, fRx=0.06, fLz=0.02,
                                   fLx=-0.04), (0.34, 1.98, 0.14), (-88, 6), BAR),
        K("A", 1, "inout", dict(tremble=0.016, py=-0.02, pz=0.08, px=-0.07, pyaw=-0.16, ppitch=-0.06, syaw=-0.2, spitch=-0.24,
                                sroll=0.1, hyaw=0.32, hpitch=0.1, cRu=0.65, cLu=0.65, fRz=-0.26, fRy=0.48, fRp=0.2, fRx=0.06,
                                fLz=0.02, fLx=-0.04), (0.36, 2.0, 0.04), (-94, 10), BAR),
        K("S", 0.5, "in", dict(py=-0.22, pz=-0.06, pyaw=-0.2, ppitch=0.1, syaw=-0.3, spitch=0.3, hyaw=0.45, hpitch=-0.1,
                               cRu=0.3, cLu=0.3, fRz=-0.46, fRy=0.2, fRx=0.1, fLz=0.14, fLx=-0.06, fLp=-0.3),
          (0.56, 1.0, 0.3), (-52, -12), W),
        K("S", 1, "lin", dict(py=-0.5, pz=-0.2, pyaw=0.12, ppitch=0.42, syaw=0.2, spitch=0.7, hyaw=-0.2, hpitch=-0.55,
                              cRf=0.4, cLf=0.2, fRz=-0.6, fRy=0, fRx=0.12, fLz=0.36, fLx=-0.08, fLp=-0.7),
          (0.12, 0.26, 1.02), (0, -5), W),
        K("F", 0.3, "out", dict(py=-0.56, pz=-0.27, pyaw=0.18, ppitch=0.46, syaw=0.28, spitch=0.74, hyaw=-0.28, hpitch=-0.6,
                                cRf=0.45, cLf=0.2, fRz=-0.6, fRx=0.12, fLz=0.36, fLx=-0.08, fLp=-0.75),
          (0.1, 0.2, 1.14), (2, -3), W),
        K("F", 0.68, "inout", dict(tremble=0.02, py=-0.58, pz=-0.25, pyaw=0.1, ppitch=0.44, syaw=0.12, spitch=0.8, hyaw=-0.12,
                                   hpitch=-0.6, cRf=0.4, cLf=0.2, fRz=-0.6, fRx=0.12, fLz=0.36, fLx=-0.08, fLp=-0.75),
          (0.12, 0.2, 1.08), (-6, -4), W),
        K("F", 1, "in", dict(py=-0.36, pz=-0.18, pyaw=-0.02, ppitch=0.28, syaw=-0.05, spitch=0.5, hyaw=0.05, hpitch=-0.4,
                             cRu=0.2, cLu=0.2, fRz=-0.6, fRx=0.12, fLz=0.36, fLx=-0.08, fLp=-0.6),
          (0.18, 0.6, 0.9), (-10, 18), W),
        *home(dict(fRz=-0.36, fRx=0.12, fRy=0.09, fLz=0.2, fLx=-0.09, fLp=-0.25), (0.34, 0.8, 0.64), (-26, 0), W,
              spitch=0.38)])

A["meteor"] = dict(
    note="the meteor (W 1.6, rocks from the sky): the left claw thrown up at the sky, the whole side stretched after it,\n"
         "it closes on something heavy; then he tears it down to the floor, the trunk falling with the fist",
    strike=0.28, follow=0.65, recover=0.65, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.22, "inout", dict(py=-0.28, pyaw=-0.1, syaw=-0.15, spitch=0.42, hyaw=0.1, fLz=0.0, fRz=0.06),
          (0.56, 0.78, 0.26), (-95, -20), (-0.4, 0.6, 0.6)),
        K("A", 0.55, "out", dict(py=-0.01, pz=0.03, pyaw=0.15, syaw=0.2, spitch=-0.22, sroll=-0.12, hyaw=-0.05,
                                 hpitch=-0.55, cLu=0.65, fLz=-0.06, fRz=0.12, fLp=-0.2), (0.66, 0.86, 0.02), (-122, -22),
          (-0.36, 2.22, 0.16)),
        K("A", 0.72, "inout", dict(tremble=0.02, py=-0.1, pz=0.04, pyaw=0.18, syaw=0.26, spitch=-0.2, sroll=-0.1,
                                   hyaw=-0.1, hpitch=-0.5, cLu=0.5, fLz=-0.06, fRz=0.12), (0.66, 0.84, 0.0), (-126, -24),
          (-0.38, 2.02, 0.14)),
        K("A", 1, "inout", dict(tremble=0.026, py=-0.06, pz=0.06, pyaw=0.24, syaw=0.34, spitch=-0.3, sroll=-0.12,
                                hyaw=-0.15, hpitch=-0.5, cLu=0.6, fLz=-0.16, fLy=0.12, fRz=0.12), (0.64, 0.86, -0.04),
          (-130, -24), (-0.36, 2.12, 0.02)),
        K("S", 0.5, "in", dict(py=-0.12, pz=-0.02, pyaw=0.05, syaw=0.05, spitch=0.1, hyaw=0, hpitch=-0.25, cLu=0.4,
                               cLf=0.2, fLz=-0.26, fLy=0.07, fRz=0.12), (0.7, 0.92, 0.0), (-122, -14),
          (-0.3, 1.7, 0.66)),
        K("S", 1, "lin", dict(py=-0.42, pz=-0.14, pyaw=-0.2, ppitch=0.28, syaw=-0.32, spitch=0.62, hyaw=0.35, hpitch=-0.3,
                              cLf=0.4, fLz=-0.36, fRz=0.16, fRp=-0.35), (0.74, 0.96, -0.12), (-126, 2),
          (-0.14, 0.28, 0.8)),
        K("F", 0.25, "out", dict(py=-0.47, pz=-0.14, pyaw=-0.24, ppitch=0.3, syaw=-0.38, spitch=0.68, hyaw=0.42,
                                 hpitch=-0.32, cLf=0.4, fLz=-0.36, fRz=0.16, fRp=-0.4), (0.74, 1.0, -0.18), (-128, 8),
          (-0.12, 0.2, 0.78)),
        K("F", 1, "inout", dict(py=-0.42, pz=-0.12, pyaw=-0.2, ppitch=0.26, syaw=-0.32, spitch=0.58, hyaw=0.36,
                                hpitch=-0.35, cLf=0.4, fLz=-0.36, fRz=0.16, fRp=-0.35), (0.74, 0.94, -0.1), (-124, 0),
          (-0.14, 0.3, 0.76)),
        *home(dict(fLz=-0.16, fLy=0.08, fRz=0.04), (0.5, 0.88, 0.28), (-88, -12), (-0.14, 0.68, 0.64), spitch=0.36,
              syaw=-0.14, pyaw=-0.1, hyaw=0.15)])

A["roar"] = dict(
    note="the roar (the first aggro and the second phase): a long breath, the chest filling, the weight on the heels;\n"
         "then he throws the roar at the fighters in two surges, the head up and shaking, the arms dragged wide and high",
    strike=0.26, follow=1.05, recover=0.65, legs=True, lag=dict(head=0.07), keys=[
        K("A", 0.3, "inout", dict(py=-0.26, pyaw=0, syaw=0, spitch=0.42, hyaw=0, hpitch=0.3, fRz=-0.08, fLz=0.02),
          (0.46, 0.76, 0.46), (-50, -20), (-0.4, 0.8, 0.44)),
        K("A", 1, "inout", dict(tremble=0.008, py=-0.02, pz=0.1, pyaw=0, ppitch=-0.06, syaw=0, spitch=-0.32, hyaw=0,
                                hpitch=0.25, cRu=0.55, cLu=0.55, fRz=-0.1, fRy=0.1, fRp=0.15, fLz=0.02), (0.5, 1.12, 0.32),
          (-80, 10), (-0.42, 1.24, 0.38)),
        K("S", 1, "in", dict(py=-0.28, pz=-0.12, pyaw=0, ppitch=0.1, syaw=0, spitch=0.1, hyaw=0, hpitch=-0.85, cRu=0.3,
                             cLu=0.3, cRf=-0.25, cLf=-0.25, fRz=-0.3, fRx=0.12, fLz=0.08, fLx=-0.12),
          (0.8, 0.84, 0.0), (-98, 0), (-0.86, 0.9, 0.06)),
        K("F", 0.24, "out", dict(tremble=0.05, py=-0.34, pz=-0.16, pyaw=0.06, ppitch=0.12, syaw=0.18, spitch=0.06, hyaw=0.12,
                                 hpitch=-1.0, cRu=0.4, cLu=0.4, cRf=-0.35, cLf=-0.35, fRz=-0.3, fRx=0.12, fLz=0.08,
                                 fLx=-0.12), (0.86, 0.96, 0.0), (-90, 16), (-0.86, 1.0, -0.1)),
        K("F", 0.46, "inout", dict(tremble=0.03, py=-0.22, pz=-0.08, pyaw=0, ppitch=0.06, syaw=0.02, spitch=0.16, hyaw=0,
                                   hpitch=-0.7, cRu=0.5, cLu=0.5, cRf=-0.35, cLf=-0.35, fRz=-0.3, fRx=0.12, fLz=0.08,
                                   fLx=-0.12), (0.86, 1.2, 0.02), (-84, 26), (-0.88, 1.22, 0.02)),
        K("F", 0.72, "inout", dict(tremble=0.055, py=-0.36, pz=-0.17, pyaw=-0.07, ppitch=0.12, syaw=-0.2, spitch=-0.02,
                                   hyaw=-0.12, hpitch=-1.05, cRu=0.45, cLu=0.45, cRf=-0.45, cLf=-0.45, fRz=-0.3, fRx=0.12,
                                   fLz=0.08, fLx=-0.12), (0.84, 1.1, -0.22), (-112, 30), (-0.92, 1.18, 0.0)),
        K("F", 1, "inout", dict(tremble=0.015, py=-0.28, pz=-0.1, pyaw=0, ppitch=0.14, syaw=0, spitch=0.34, hyaw=0,
                                hpitch=-0.5, cRu=0.25, cLu=0.25, cRf=-0.15, cLf=-0.15, fRz=-0.3, fRx=0.12, fLz=0.08,
                                fLx=-0.12), (0.78, 0.86, 0.1), (-70, 0), (-0.8, 0.94, 0.14)),
        *home(dict(fRz=-0.2, fRy=0.08, fRx=0.11, fLz=0.07, fLx=-0.11), (0.68, 0.82, 0.3), (-40, -12),
              (-0.68, 0.92, 0.4), spitch=0.3)])

A["rage"] = dict(
    note="the rage (his last phase, the enrage): he shuts round his core like a fist, shaking; it blows him upright, the\n"
         "blade stabbed at the sky, the left fist flung out; then the butt of the shaft comes down like a gavel",
    strike=0.26, follow=1.25, recover=0.7, legs=True, lag=dict(head=0.05), keys=[
        K("A", 0.45, "inout", dict(py=-0.34, pyaw=0, ppitch=0.2, syaw=-0.1, spitch=0.58, hyaw=0, hpitch=0.4, cRf=0.4,
                                   cLf=0.4, fRz=-0.04, fLz=0.02), (0.34, 0.8, 0.5), (-70, 2), (-0.06, 1.0, 0.56)),
        K("A", 1, "inout", dict(tremble=0.03, py=-0.44, pyaw=0, ppitch=0.26, syaw=-0.14, spitch=0.68, hyaw=0, hpitch=0.48,
                                cRf=0.45, cLf=0.45, fRz=-0.04, fLz=0.02), (0.34, 0.66, 0.5), (-72, 6),
          (-0.04, 0.86, 0.6)),
        K("S", 0.55, "in", dict(py=-0.24, pyaw=0, ppitch=0.1, syaw=-0.05, spitch=0.24, hyaw=0, hpitch=0.1, cRu=0.35, cLu=0.15,
                                cLf=0.1, fRz=-0.04, fLz=0.02, fRx=0.08, fLx=-0.08), (0.52, 1.3, 0.5), (-72, 48),
          (-0.52, 1.18, 0.5)),
        K("S", 1, "lin", dict(py=0.02, pz=0.0, pyaw=0, ppitch=-0.05, syaw=0, spitch=-0.3, hyaw=0, hpitch=-0.45, cRu=0.65,
                             cLu=0.3, cLf=-0.35, fRz=-0.04, fLz=0.02, fRx=0.1, fLx=-0.1, fRp=-0.2, fLp=-0.2),
          (0.4, 2.14, 0.08), (-70, 74), (-0.94, 1.52, 0.06)),
        K("F", 0.14, "out", dict(tremble=0.026, py=0.0, pz=0.02, pyaw=0, ppitch=-0.05, syaw=0, spitch=-0.36, hyaw=0,
                                 hpitch=-0.55, cRu=0.7, cLu=0.35, cLf=-0.4, fRz=-0.04, fLz=0.02, fRx=0.1, fLx=-0.1),
          (0.42, 2.16, 0.0), (-80, 78), (-0.95, 1.42, -0.04)),
        K("F", 0.32, "inout", dict(tremble=0.045, py=0.02, pz=0.04, pyaw=0.05, ppitch=-0.06, syaw=0.16, spitch=-0.44, hyaw=0.05,
                                   hpitch=-0.62, cRu=0.75, cLu=0.4, cLf=-0.45, fRz=-0.04, fLz=0.02, fRx=0.1, fLx=-0.1,
                                   fRp=-0.2, fLp=-0.2), (0.34, 2.2, 0.04), (10, 76), (-0.94, 1.54, -0.14)),
        K("F", 0.48, "inout", dict(tremble=0.03, py=-0.02, pz=0.02, pyaw=-0.04, ppitch=-0.04, syaw=-0.14, spitch=-0.28,
                                   hyaw=0, hpitch=-0.5, cRu=0.7, cLu=0.35, cLf=-0.4, fRz=-0.04, fRy=0.02, fLz=0.02, fRx=0.1,
                                   fLx=-0.1), (0.5, 2.1, 0.06), (-96, 72), (-0.9, 1.26, 0.06)),
        K("F", 0.62, "in", dict(py=-0.3, pz=-0.06, pyaw=0, ppitch=0.16, syaw=-0.05, spitch=0.34, hyaw=0.05, hpitch=-0.55,
                                cRf=0.2, cLf=-0.2, fRz=-0.04, fLz=0.02, fRx=0.1, fLx=-0.1), (0.48, 0.56, 0.62), (-60, 74),
          (-0.84, 0.96, 0.1)),
        K("F", 0.8, "inout", dict(tremble=0.03, py=-0.4, pz=-0.09, pyaw=0.04, ppitch=0.2, syaw=0.1, spitch=0.5, hyaw=-0.05,
                                  hpitch=-0.75, cRf=0.2, cLf=-0.3, fRz=-0.04, fLz=0.02, fRx=0.1, fLx=-0.1),
          (0.48, 0.56, 0.64), (-60, 78), (-0.84, 0.84, 0.0)),
        K("F", 1, "inout", dict(tremble=0.016, py=-0.24, pz=-0.04, pyaw=0, ppitch=0.12, syaw=-0.08, spitch=0.22, hyaw=0.05,
                                hpitch=-0.55, cRu=0.25, cLu=0.25, cRf=0.1, cLf=-0.2, fRz=-0.04, fLz=0.02, fRx=0.1,
                                fLx=-0.1), (0.5, 0.62, 0.6), (-60, 70), (-0.8, 1.06, 0.16)),
        *home(dict(fRz=-0.07, fRx=0.07, fRy=0.05, fLz=0.04, fLx=-0.07), (0.38, 0.86, 0.56), (-64, 26), (-0.4, 0.94, 0.4),
              spitch=0.24)])

A["stagger"] = dict(
    note="the stagger (a broken cast): the blow turns him, his right knee gives and the blade drops to the floor; he folds\n"
         "over the planted shaft, the left hand pressed on the core, sways on it and heaves himself up",
    strike=0.2, follow=1.7, recover=0.9, legs=True, lag=dict(head=0.1), keys=[
        K("S", 1, "out", dict(py=-0.32, pz=0.14, pyaw=-0.3, ppitch=-0.08, proll=-0.08, syaw=-0.35, spitch=-0.12, sroll=-0.24,
                              hyaw=0.3, hpitch=0.2, hroll=-0.22, cRu=-0.05, cLu=0.35, fRz=0.2, fRx=0.12, fRp=-0.45, fLz=-0.1),
          (0.74, 0.7, 0.04), (-84, -38), (-0.44, 1.16, 0.5)),
        K("F", 0.3, "in", dict(py=-0.44, pz=0.02, pyaw=-0.1, ppitch=0.26, syaw=-0.12, spitch=0.5, sroll=0.05, hyaw=0,
                               hpitch=0.45, hroll=0.1, cRu=0.2, cRf=0.3, fRz=0.16, fRp=-0.3, fLz=-0.1),
          (0.3, 0.82, 0.66), (-20, -72), (-0.02, 1.0, 0.5)),
        K("F", 0.4, "out", dict(py=-0.48, pz=0.0, pyaw=-0.1, ppitch=0.3, syaw=-0.12, spitch=0.58, sroll=0.08, hyaw=0,
                                hpitch=0.55, hroll=0.15, cRu=0.25, cRf=0.3, fRz=0.16, fRp=-0.32, fLz=-0.1),
          (0.3, 0.8, 0.66), (-20, -72), (-0.02, 0.92, 0.54)),
        K("F", 0.55, "inout", dict(tremble=0.014, py=-0.36, pz=0.04, px=-0.05, pyaw=0.02, ppitch=0.2, syaw=0.12, spitch=0.42,
                                   sroll=-0.16, hyaw=0.2, hpitch=0.3, hroll=-0.24, cRu=0.2, cRf=0.3, fRz=0.16, fRp=-0.25,
                                   fLz=-0.1), (0.3, 0.88, 0.62), (-28, -72), (-0.04, 1.04, 0.5)),
        K("F", 0.72, "inout", dict(tremble=0.024, py=-0.54, pz=0.0, px=0.04, pyaw=-0.12, ppitch=0.32, syaw=-0.18, spitch=0.68,
                                   sroll=0.16, hyaw=-0.1, hpitch=0.6, hroll=0.2, cRu=0.3, cRf=0.3, fRz=0.16, fRp=-0.36,
                                   fLz=-0.1), (0.3, 0.76, 0.66), (-16, -72), (-0.04, 0.86, 0.56)),
        K("F", 1, "inout", dict(py=-0.44, pz=0.0, pyaw=-0.05, ppitch=0.28, syaw=-0.05, spitch=0.5, sroll=0.05, hyaw=0.05,
                                hpitch=0.15, hroll=0.05, cRu=0.25, cRf=0.3, fRz=0.16, fRp=-0.3, fLz=-0.1),
          (0.3, 0.8, 0.66), (-20, -72), (-0.02, 0.94, 0.54)),
        *home(dict(fRz=0.03, fRy=0.08, fLz=-0.02), (0.28, 0.95, 0.56), (-36, -46), (-0.06, 0.95, 0.5), at=0.55,
              spitch=0.28)])

KNEEL = dict(pyaw=0, syaw=0, hyaw=0, fRz=-0.36, fRx=0.08, fLz=0.42, fLx=-0.06, fLy=0.13, fLp=-0.95)
A["spawn"] = dict(
    note="the entrance: on one knee over his planted blade like a cooled statue; the head comes up first, then the whole\n"
         "weight on the shaft; he stands, takes his full height and shakes the ash off",
    strike=0.4, follow=1.3, recover=0.7, legs=True, full=True, lag=dict(head=0.05), keys=[
        K("A", 0, "lin", dict(KNEEL, py=-0.5, ppitch=0.2, spitch=0.5, hpitch=0.55), (0.26, 0.82, 0.66), (-14, -70), W),
        K("S", 1, "inout", dict(KNEEL, py=-0.47, ppitch=0.2, spitch=0.38, hpitch=-0.25, tremble=0.01),
          (0.26, 0.84, 0.64), (-14, -70), W),
        K("F", 0.4, "inout", dict(py=-0.18, pz=0, pyaw=0, ppitch=0.12, syaw=0, spitch=0.24, hyaw=0, hpitch=-0.2, fRz=-0.36,
                                  fRx=0.08, fLz=0.2, fLy=0.06, fLp=-0.3), (0.28, 0.98, 0.58), (-22, -62), W),
        K("F", 0.72, "inout", dict(tremble=0.012, py=0.0, pz=0.03, pyaw=0, ppitch=-0.03, syaw=0, spitch=-0.26, hyaw=0,
                                   hpitch=-0.3, cRu=0.5, cLu=0.5, cRf=-0.25, cLf=-0.25, fRz=-0.36, fRx=0.08, fLz=0.06),
          (0.78, 1.12, 0.14), (-84, 4), (-0.8, 1.14, 0.12)),
        K("F", 1, "inout", dict(tremble=0.008, py=-0.06, pz=0.0, pyaw=0, ppitch=0.02, syaw=0, spitch=-0.08, hyaw=0,
                                hpitch=-0.35, cRu=0.4, cLu=0.4, cRf=-0.2, cLf=-0.2, fRz=-0.36, fRx=0.08, fLz=0.06),
          (0.76, 1.06, 0.16), (-82, 0), (-0.78, 1.08, 0.16)),
        *home(dict(fRz=-0.23, fRy=0.08, fLz=0.06), (0.54, 0.96, 0.38), (-68, -14), (-0.36, 0.96, 0.42), spitch=0.1)])

A["death"] = dict(
    note="the death (about 5.5 s, the look's clone crumbling over it): the last blow stiffens him upright, the fire going\n"
         "out of him; he sags onto one knee over the planted blade, holds there swaying, then the arm gives way and he\n"
         "falls on his face",
    strike=0.25, follow=2.0, recover=3.0, legs=True, hold=True, full=True, lag=dict(head=0.12), keys=[
        K("S", 1, "out", dict(tremble=0.02, py=-0.03, pz=0.08, pyaw=0, ppitch=-0.08, syaw=0, spitch=-0.34, hyaw=0,
                              hpitch=-0.5, cRu=0.4, cLu=0.4, fRz=-0.08, fLz=0.06), (0.74, 1.26, 0.02), (-96, 8),
          (-0.8, 1.3, 0.05)),
        K("F", 0.4, "inout", dict(py=-0.22, pz=0.0, pyaw=0, ppitch=0.14, syaw=0, spitch=0.4, hyaw=0, hpitch=0.4,
                                  cRu=0.05, cLu=0, fRz=-0.26, fRy=0.05, fLz=0.12, fLp=-0.2), (0.34, 0.92, 0.62),
          (-20, -66), (-0.42, 0.74, 0.3)),
        K("F", 0.85, "in", dict(KNEEL, py=-0.52, ppitch=0.2, spitch=0.42, sroll=0.06, hpitch=0.55, hroll=0.12, cRu=0.25),
          (0.28, 0.82, 0.66), (-16, -70), W),
        K("F", 1, "out", dict(KNEEL, py=-0.55, ppitch=0.23, spitch=0.5, sroll=0.08, hpitch=0.65, hroll=0.14, cRu=0.3),
          (0.28, 0.8, 0.66), (-16, -70), W),
        K("R", 0.3, "inout", dict(KNEEL, py=-0.53, ppitch=0.22, spitch=0.48, sroll=-0.06, hpitch=0.7, hroll=-0.2,
                                  hyaw=0.15, cRu=0.25), (0.28, 0.82, 0.64), (-18, -70), W),
        K("R", 0.58, "in", dict(py=-0.64, pz=-0.25, pyaw=0, ppitch=0.95, proll=0.06, syaw=0, spitch=0.25, sroll=-0.04,
                                hpitch=0.2, hyaw=0.4, cRu=0.2, cLu=0, fLz=0.55, fLx=-0.1, fLy=0.06, fLp=-1.1, fRz=0.2,
                                fRx=0.1, fRy=0.12, fRp=-0.6, fRyaw=0, fLyaw=0), (0.36, 0.4, 1.05), (-30, -16),
          (-0.5, 0.34, 0.72)),
        K("R", 0.7, "lin", dict(py=-0.82, pz=-0.4, pyaw=0, ppitch=1.42, proll=0.08, syaw=0, spitch=0.1, sroll=-0.05,
                                hpitch=-0.2, hyaw=0.8, cRu=0.3, cLu=0, fLz=0.6, fRz=0.62, fLx=-0.08, fRx=0.1, fLy=0.02,
                                fRy=0.02, fLp=-1.3, fRp=-1.35, fRyaw=0, fLyaw=0), (0.5, 0.12, 1.3), (-32, 0),
          (-0.66, 0.12, 0.7)),
        K("R", 0.82, "out", dict(py=-0.79, pz=-0.41, pyaw=0, ppitch=1.38, proll=0.08, syaw=0, spitch=0.08, sroll=-0.05,
                                 hpitch=-0.25, hyaw=0.85, cRu=0.3, cLu=0, fLz=0.6, fRz=0.62, fLx=-0.08, fRx=0.1, fLy=0.02,
                                 fRy=0.02, fLp=-1.35, fRp=-1.4, fRyaw=0, fLyaw=0), (0.5, 0.14, 1.3), (-33, 1),
          (-0.66, 0.14, 0.7)),
        K("R", 1, "inout", dict(py=-0.84, pz=-0.4, pyaw=0, ppitch=1.46, proll=0.08, syaw=0, spitch=0.05, hpitch=-0.25,
                                hyaw=0.85, cRu=0.3, cLu=0, fLz=0.6, fRz=0.62, fLx=-0.08, fRx=0.1, fLy=0.02, fRy=0.02,
                                fLp=-1.35, fRp=-1.4, fRyaw=0, fLyaw=0), (0.5, 0.11, 1.3), (-33, 0),
          (-0.66, 0.1, 0.7))])
