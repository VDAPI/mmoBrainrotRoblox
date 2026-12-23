"""beard_muttonchops (paid): bushy side whiskers. They grow from the hairline before the ears, widen over the jaw where
they flare out past it, and run along the cheeks into a full moustache; the chin and the lower lip are bare."""
import wlosy as w
from zarost.beard_full import tuft
from zarost.beard_moustache import cheek, hair, lip, shell


def build(seed=13):
    k = w.Kit(seed)

    def whisker(pts, width, thick, n=6, role="hair", ridge=0.0, **kw):
        """Its root lies flat under the skin and it thickens only on its way down; mirrored."""
        kw = {"root": 0.14, "belly": 0.55, "tip": 0.08, "rise": 0.6, "arch": 0.9, **kw}
        for s in (1, -1):
            tuft(k, cheek(pts, n) * (s, 1, 1), width, thick, role, ridge=s * ridge, **kw)
    # the skin of dark hair: from the sideburn over the cheek to the corner of the mouth
    shell(k, [(78, 6), (64, -8), (48, -18), (32, -23), (17, -25)], [(91, -4), (91, -34), (72, -53), (42, -47), (21, -37)],
          thick=0.018, nu=7, nv=4)
    # two wide: down before the ear, and back along the jaw
    whisker([(81, 13, -0.036), (82, -8, 0.022), (84, -28, 0.040), (85, -47, 0.066)], 0.250, 0.036, prof=5)
    whisker([(18, -28, -0.036), (34, -34, 0.018), (50, -43, 0.034), (64, -56, 0.058)], 0.215, 0.030, prof=5)
    # three middling, each over half of its neighbour
    whisker([(64, -3, -0.036), (70, -16, 0.030), (76, -32, 0.056), (80, -52, 0.088)], 0.175, 0.036, prof=5)
    whisker([(29, -21, -0.036), (44, -29, 0.022), (59, -41, 0.052), (69, -58, 0.080)], 0.170, 0.033, prof=5)
    whisker([(46, -13, -0.036), (57, -22, 0.027), (67, -36, 0.066), (75, -54, 0.102)], 0.165, 0.036, 7, "hairlight", prof=5)
    # thin ones on the seams and the edges
    whisker([(73, 5, -0.030), (77, -12, 0.044), (80, -31, 0.074), (84, -48, 0.088)], 0.062, 0.018, 6)
    whisker([(56, -8, -0.030), (65, -20, 0.048), (72, -34, 0.088), (77, -49, 0.112)], 0.056, 0.018, 6)
    whisker([(20, -29, -0.030), (36, -37, 0.036), (51, -47, 0.056), (63, -59, 0.070)], 0.060, 0.018, 6)
    whisker([(90, -2, -0.030), (93, -18, 0.022), (92, -34, 0.036), (89, -48, 0.048)], 0.070, 0.022, 5, "hairdark")
    # the moustache, combed out into the whiskers
    hair(k, lip([(-0.012, -0.214, -0.012), (0.07, -0.228, 0.012), (0.140, -0.258, 0.012), (0.210, -0.300, -0.010)], 5),
         0.095, 0.028, "hairdark", root=0.7, belly=0.5, tip=0.4, prof=3)
    hair(k, lip([(0.030, -0.198, -0.012), (0.100, -0.216, 0.028), (0.180, -0.245, 0.040), (0.290, -0.280, 0.040)], 7),
         0.092, 0.034, "hair", belly=0.45)
    hair(k, lip([(0.004, -0.200, -0.012), (0.050, -0.226, 0.036), (0.125, -0.264, 0.044), (0.225, -0.310, 0.040)], 7),
         0.092, 0.038, "hair", belly=0.45, ridge=0.3)
    return k
