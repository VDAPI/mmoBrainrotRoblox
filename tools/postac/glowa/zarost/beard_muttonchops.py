"""beard_muttonchops (paid): bushy side whiskers. They grow from the hairline before the ears, widen over the jaw where
they flare out past it, and run along the cheeks into a full moustache; the chin and the lower lip are bare."""
import wlosy as w
from zarost.beard_moustache import cheek, hair, lip, shell


def build(seed=13):
    k = w.Kit(seed)
    # the skin of dark hair: from the sideburn over the cheek to the corner of the mouth
    shell(k, [(76, 6), (63, -10), (47, -19), (32, -23), (17, -25)], [(92, -4), (93, -34), (72, -54), (42, -47), (21, -37)],
          thick=0.020, nu=7, nv=4)
    # the outer whiskers, the lowest first: down and back past the jaw
    for pts, wd, th, role, prof in (
        ([(24, -36, -0.040), (34, -42, 0.026), (46, -49, 0.042), (60, -57, 0.050)], 0.140, 0.040, "hairdark", 3),
        ([(88, -2, -0.040), (91, -18, 0.022), (93, -34, 0.040), (94, -47, 0.050)], 0.130, 0.036, "hairdark", 3),
        ([(78, 8, -0.040), (82, -10, 0.036), (86, -28, 0.060), (90, -46, 0.095)], 0.170, 0.046, "hair", 5),
        ([(22, -30, -0.042), (33, -36, 0.036), (47, -45, 0.056), (60, -55, 0.085)], 0.165, 0.048, "hair", 5),
        ([(66, 0, -0.042), (71, -14, 0.034), (77, -30, 0.068), (83, -49, 0.120)], 0.175, 0.048, "hair", 5),
        ([(29, -24, -0.045), (43, -30, 0.046), (59, -41, 0.076), (72, -54, 0.120)], 0.185, 0.052, "hair", 5),
        ([(48, -16, -0.045), (59, -23, 0.044), (70, -35, 0.088), (79, -51, 0.150)], 0.165, 0.050, "hairlight", 5),
    ):
        hair(k, cheek(pts, 7 if prof == 5 else 6), wd, th, role, belly=0.6, root=0.22, prof=prof)
    # the moustache, combed out into the whiskers
    hair(k, lip([(-0.012, -0.214, -0.012), (0.07, -0.228, 0.012), (0.140, -0.258, 0.012), (0.210, -0.300, -0.010)], 6),
         0.095, 0.028, "hairdark", root=0.7, belly=0.5, tip=0.4, prof=3)
    hair(k, lip([(0.030, -0.198, -0.012), (0.100, -0.216, 0.030), (0.180, -0.245, 0.042), (0.290, -0.272, 0.060)], 7),
         0.092, 0.038, "hair", belly=0.45)
    hair(k, lip([(0.004, -0.200, -0.012), (0.050, -0.226, 0.036), (0.125, -0.264, 0.046), (0.225, -0.310, 0.050)], 8),
         0.092, 0.042, "hair", belly=0.45, ridge=0.3)
    return k
