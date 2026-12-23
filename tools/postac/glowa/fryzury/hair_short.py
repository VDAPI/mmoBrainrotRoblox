"""hair_short: short sides, a full top swept to the character's left with a lifted front."""
import math

import numpy as np

import wlosy as w
from wlosy import V


def build(seed=3):
    k = w.Kit(seed)
    k.cap(w.LINE_SHORT, top=0.040, band=0.24, nt=32, ns=9)
    # the sides and the back: short locks lying down and back
    for el, n, L in ((38, 15, 0.30), (14, 17, 0.27), (-10, 13, 0.24)):
        for i in range(n):
            az = 62 + (360 - 124) * (i + 0.5 * (el == 14)) / (n - 0.5) + k.rand(-4, 4)
            if el < 0 and (az < 118 or az > 242):
                continue
            s = 1 if az < 180 else -1
            back = math.sin(math.radians(min(az, 360 - az)))
            root = w.on_head(az, el + k.rand(-4, 4))
            k.lock(k.comb(root, V(-0.15 * s, -0.75 * back, -1), L * k.rand(0.85, 1.15), n=6, lift=(0.045, 0.030), hold=0.6),
                   k.rand(0.13, 0.18), 0.030, role="hairdark" if el < 0 or k.rand(0, 1) < 0.25 else "hair")
    # the top: rows from the parting (+X side) over to -X, the front ones lifted
    for r, y in enumerate(np.linspace(-0.36, 0.34, 8)):
        for c, x in enumerate((0.27, 0.06, -0.14)):
            front = max(0.0, (y - 0.05) / 0.3)
            root = V(x + k.rand(-0.03, 0.03), y + k.rand(-0.03, 0.03), 0.58)
            d = V(-1, 0.10 - 0.55 * (y < 0) + 0.45 * front, 0.0)
            path = k.comb(root, d, k.rand(0.36, 0.46), n=7,
                          lift=lambda t, f=front: 0.035 + (0.045 + 0.055 * f) * math.sin(min(t * 1.25, 1) * math.pi), hold=0.5)
            k.lock(path, k.rand(0.16, 0.22), 0.045, role="hairlight" if (r + c) % 5 == 2 else "hair")
    return k
