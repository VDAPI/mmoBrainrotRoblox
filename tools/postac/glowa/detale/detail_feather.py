"""detail_feather: two feathers tucked behind the right ear (+X, as Data/FaceParts.DETAILS): a big pale one with a dark
end and a dark bar, bent back over the head, and a small one leaning further back; a leather thong binds their quills
under a gold cuff, its end hangs with a bead.

The binding lies on the scalp behind the top of the ear: over shaved sides (skin at x 0.50) it touches the skin, in thick
hair (x 0.58-0.62 there) it is half sunk and the cuff looks out. The quills' ends are under the skin, inside the thong.
Both feathers follow the head up and back; the big vane looks back and a little outward and stays upright enough for the
game's camera (behind and 35 degrees above), the small one looks outward and up: one is broad from every side."""

import math

import numpy as np
from detale.detail_circlet import tube
from scipy.interpolate import CubicSpline
from wlosy import Kit, V, smooth, unit, vertex_normals

FOOT, NECK = V(0.474, -0.180, 0.198), V(0.564, -0.235, 0.330)  # where the quills go in, where the cuff sits
AXIS = unit(NECK - FOOT)


class Shaft:
    """A smooth line through points, by its length (0..1)."""

    def __init__(self, pts):
        pts = np.asarray(pts, float)
        at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=-1))])
        fine = CubicSpline(at, pts)(np.linspace(0, at[-1], 200))
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=-1))])
        self.length, self.s, self.p = s[-1], s / s[-1], fine
        self.d = unit(np.gradient(fine, axis=0))

    def at(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        over = np.maximum(t - 1, 0)[:, None] * self.length  # past the end: straight on
        P = np.stack([np.interp(t, self.s, self.p[:, i]) for i in range(3)], -1)
        T = unit(np.stack([np.interp(t, self.s, self.d[:, i]) for i in range(3)], -1))
        return P + T * over, T


def blade(k, role, top, thick):
    """A thin two-sided sheet: `top` = rows x across x (point, up); its halves part by `thick` at the shaft, meet at
    the edge."""
    Q, U = top
    n, m = Q.shape[:2]
    th = thick * (1 - np.linspace(0, 1, m) ** 2 * 0.65)[None, :, None]
    for sg in (1, -1):
        v = (Q + U * th * sg / 2).reshape(-1, 3)
        # triangles, both faces split the same way: a twisted quad's two faces would cut through each other
        faces = [f for i in range(n - 1) for j in range(m - 1) for a in [i * m + j]
                 for f in ((a, a + 1, a + m + 1), (a, a + m + 1, a + m))]
        nor = vertex_normals(v, faces)
        if np.sum(nor * U.reshape(-1, 3)) * sg < 0:
            faces, nor = [f[::-1] for f in faces], -nor
        k.add(role, v, nor, np.full((len(v), 2), 0.5), faces)


def feather(k, pts, look, width, groups, dark, cuts, start, roll=0.0, ratio=0.72, stem=0.0125):
    """A feather along `pts`: its face looks toward `look`; `width` = the wide vane, the other one `ratio` of it.
    `groups` = barb groups a side, `dark` = the ones in the end's colour, `cuts` = {(side, group): depth} where the
    vane has split before that group, `start` = where the vane begins."""
    sh = Shaft(pts)
    ts = start + (1.0 - start) * np.linspace(0, 1, groups + 1) ** 0.94

    def frame(t):
        P, T = sh.at(t)
        U = unit(look - T * (T @ look)[:, None])
        S = np.cross(U, T)
        a = (roll * np.clip(t, 0, 1))[:, None]
        return P, T, U * np.cos(a) + S * np.sin(a), S * np.cos(a) - U * np.sin(a)

    span = np.array([0.0, 0.42, 0.80, 1.0])
    for side in (1, -1):
        W = width * (1 if side > 0 else ratio)
        for g in range(groups):
            x = np.array([g, g + 1]) / groups
            # full from a third up, a round end; the lowest groups are loose down
            w = W * (0.50 + 0.50 * smooth(x / 0.30)) * np.sqrt(np.clip(1 - np.clip((x - 0.50) / 0.51, 0, 1) ** 2.4, 0, 1))
            sweep = (0.62 + 0.35 * x) * w / sh.length
            low = cuts.get((side, g), 0.0) + (0.36 if g < 2 else 0.0)
            high = cuts.get((side, g + 1), 0.0) * 0.45 + (0.20 if g < 2 else 0.0)
            gap = (ts[g + 1] - ts[g])
            rows = []
            # where the barbs lie along the shaft: they bend toward the end, a split opens the vane; never folded over
            fan = smooth((span - 0.25) / 0.75) * gap
            lie = [ts[g] + span ** 1.25 * sweep[0] + low * fan, ts[g + 1] + span ** 1.25 * sweep[1] - high * fan]
            lie[0] = np.minimum(lie[0], lie[1] - gap * (1 - 0.72 * span))
            for e in (0, 1):
                # the lower corner is shorter: a soft saw along the edge
                reach = span * w[e] * np.where(span > 0.9, 0.93 if e == 0 else 1.05, 1)
                P, T, U, S = frame(lie[e])
                # shingled: a group's upper edge lies over the next one's lower edge; the vanes fall off the shaft
                h = (0.006 if e else -0.005) * np.sin(span * 2.2) - 0.24 * reach * span
                if g < 2:
                    h = h + 0.05 * span ** 2 * (1 if g else -0.6)
                rows.append((P + S * (side * reach)[:, None] + U * h[:, None], U))
            Q, U = np.stack([r[0] for r in rows]), np.stack([r[1] for r in rows])
            blade(k, "tip" if g in dark else "quill", (Q, U), 0.008)
    # the shaft: a rib standing out on both faces
    t = np.concatenate([[0], np.linspace(start * 0.6, 1.02, 11)])
    P, T, U, S = frame(t)
    tube(k, P, U, stem * (1 - 0.72 * t ** 1.3), "quill", 4)


def lathe(k, role, c, axis, prof, n=8):
    """A turned piece: (height, radius) along an axis."""
    a = unit(axis)
    s = unit(np.cross(a, V(0.3, 0.9, 0.2)))
    u = np.cross(a, s)
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = np.concatenate([c + a * h + (np.cos(th)[:, None] * s + np.sin(th)[:, None] * u) * r for h, r in prof])
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(prof) - 1) for i in range(n)]
    k.closed(role, v, np.full((len(v), 2), 0.5), faces)


def build():
    k = Kit(17)
    side = unit(np.cross(AXIS, V(0.7, -0.7, 0)))
    feather(k, [FOOT, NECK, V(0.612, -0.300, 0.520), V(0.630, -0.375, 0.710), V(0.612, -0.470, 0.875),
                V(0.565, -0.585, 0.995)],
            unit(V(0.50, -0.86, -0.05)), 0.160, 13, {7, 10, 11, 12}, {(1, 5): 1.5, (-1, 8): 1.7, (1, 9): 1.2}, 0.35, 0.10)
    o = side * 0.020
    if o[1] > 0:
        o = -o
    feather(k, [FOOT + o, NECK + o, V(0.640, -0.365, 0.410), V(0.705, -0.510, 0.460), V(0.750, -0.660, 0.465)],
            unit(V(0.60, -0.30, 0.72)), 0.105, 9, {7, 8}, {(-1, 4): 1.5, (1, 6): 1.2}, 0.46, 0.0, stem=0.010)
    # the thong round both quills, the cuff over it
    mid = o * 0.5
    for i in range(4):
        c = NECK + mid - AXIS * (0.050 + 0.024 * i)
        tilt = unit(AXIS + V(0.0, 0.16, 0.0) * (1 if i % 2 else -1))
        lathe(k, "leather", c, tilt, [(-0.015, 0.030), (0, 0.037), (0.015, 0.030)])
    r = 0.040
    lathe(k, "gold", NECK + mid - AXIS * 0.012, AXIS,
          [(-0.030, r * 0.6), (-0.030, r * 1.18), (-0.017, r * 1.18), (-0.012, r * 0.92), (0.014, r * 0.92),
           (0.019, r * 1.22), (0.033, r * 1.22), (0.030, r * 0.5)], 10)
    # the thong's end with the bead
    top = NECK + mid - AXIS * 0.050 + V(0.030, -0.012, 0)
    line = np.array([top, top + V(0.030, -0.012, -0.018), top + V(0.042, -0.018, -0.070), top + V(0.038, -0.018, -0.200)])
    tube(k, line, np.repeat(V(1, 0, 0)[None], 4, 0), 0.0085, "leather", 3)
    b = top + V(0.040, -0.018, -0.130)
    lathe(k, "gem", b, V(0, 0, 1), [(-0.026, 0.010), (-0.013, 0.027), (0.013, 0.027), (0.026, 0.010)])
    lathe(k, "gold", b + V(0, 0, 0.031), V(0, 0, 1), [(-0.008, 0.012), (0, 0.019), (0.008, 0.012)], 6)
    lathe(k, "gold", b - V(0, 0, 0.031), V(0, 0, 1), [(-0.008, 0.012), (0, 0.019), (0.008, 0.012)], 6)
    return k
