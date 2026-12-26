"""Kosc sloniowa (postac.kon_kosc, mountskin_ivory): a queen's palfrey in carved ivory and gold.
Signature: a net of gold cords over the bay hindquarters, a carved ivory rosette on its knots, an ivory silk band in swags for a hem and
long tassels under it that swing with the thighs; the horse's coat shows through. Above it the saddle's back: two ivory swans whose
necks bend into a heart, open between them. The tail wears a silk sleeve with white roses at its root.
Small things: a hunt carved on the saddle flaps (stag and hounds), an ivory horn on a gold cord, a purse, pearls on the bridle,
a white rose and a string of pearls in the mane.
Ivory: a cream ground, honey-brown only in the cuts. Wine velvet (the cosmetic's second colour) only on the seat.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_kosc.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

The horse in the game is bay whatever `base` says (coatTint only darkens): the set is drawn against brown."""

import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import K, P, ZL, base_styles, lay_light_rim, leather, run, steel  # noqa: E402
from kon_kupiec import Merchant, cloth, noise  # noqa: E402

IVORY, IVORY_L, IVORY_D, CUT = "#E4D2A8", "#F6EBD0", "#B8955F", "#4A2B12"
SILK, SILK_L, SILK_D = "#E6D6B0", "#F6EACF", "#B09566"
GOLD, GOLD_L, GOLD_D = "#B8862F", "#EBC772", "#6E4A17"
WINE, WINE_L, WALNUT = "#3E1019", "#64202B", "#4A2E1D"
VARIANT = "v3"

for _s, _p in (("ivory", (0.40, 0.0, 0.0, 0.0)), ("satin", (0.50, 0.0, 0.0, 0.0)), ("goldthread", (0.46, 0.45, 0.0, 0.0)),
               ("pearl", (0.24, 0.0, 0.0, 0.0)), ("petal", (0.72, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
PIC = {}


# ---------------------------------------------------------------------------------------------------------- drawing
def dense(path, k=6):
    """The middle line of a bent piece in small steps: which way a face looks is read from the nearest point of it."""
    path = np.asarray(path, float)
    i = np.arange(len(path))
    q = np.linspace(0, len(path) - 1, (len(path) - 1) * k + 1)
    return [L.vec(p) for p in np.stack([np.interp(q, i, path[:, j]) for j in range(3)], -1)]


def pic(name, w, h, fn, ppu=360):
    """A drawing `w` x `h` studs as a height map 0..1, kept: `fn(blob, line)` draws in studs, y up. `blob` = a limb of round section
    along (x, y, radius) points, `line` = a cut."""
    if name in PIC:
        return PIC[name]
    H = np.zeros((int(h * ppu), int(w * ppu)), np.float32)
    C = np.zeros_like(H)
    yy, xx = np.mgrid[0:H.shape[0], 0:H.shape[1]].astype(np.float32)
    xx, yy = (xx + 0.5) / ppu, h - (yy + 0.5) / ppu

    def seg(p, q):
        r = max(p[2], q[2]) + 0.01
        lo, hi = (min(p[0], q[0]) - r, min(p[1], q[1]) - r), (max(p[0], q[0]) + r, max(p[1], q[1]) + r)
        s = np.s_[max(0, int((h - hi[1]) * ppu)):max(0, int((h - lo[1]) * ppu) + 1), max(0, int(lo[0] * ppu)):max(0, int(hi[0] * ppu) + 1)]
        X, Y = xx[s], yy[s]
        d = np.array([q[0] - p[0], q[1] - p[1]])
        t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        rr = p[2] + (q[2] - p[2]) * t
        return s, np.hypot(X - p[0] - d[0] * t, Y - p[1] - d[1] * t) / np.maximum(rr, 1e-4), rr

    def blob(*pts, up=1.0):
        pts = list(pts) if len(pts) > 1 else [pts[0], pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            s, k, rr = seg(p, q)
            if k.size:
                H[s] = np.maximum(H[s], np.where(k < 1, up * (0.45 + 0.55 * np.sqrt(np.clip(1 - k ** 2, 0, 1))) * (0.72 + 0.28 * np.clip(rr / 0.05, 0, 1)), 0))

    def line(*pts, w=0.004):
        for p, q in zip(pts[:-1], pts[1:]):
            s, k, _ = seg((*p, w), (*q, w))
            if k.size:
                C[s] = np.maximum(C[s], np.clip(1.3 - k, 0, 1))
    fn(blob, line)
    PIC[name] = np.clip(K.blur(H, ppu * 0.003) - 0.75 * K.blur(C, ppu * 0.0015), 0, 1), w, h
    return PIC[name]


def read(T, x, y):
    """The drawing's height at x, y (studs from its lower left corner)."""
    a, w, h = T
    j, i = x / w * a.shape[1], (1 - y / h) * a.shape[0]
    on = (i >= 0) & (i < a.shape[0]) & (j >= 0) & (j < a.shape[1])
    return a[np.clip(i.astype(int), 0, a.shape[0] - 1), np.clip(j.astype(int), 0, a.shape[1] - 1)] * on


def hound(blob, line, x, y, s):
    def at(*q):
        return [(x + a * s, y + b * s, r * s) for a, b, r in q]
    blob(*at((0, 0, .034), (.07, -.005, .025), (.145, .012, .037), (.175, .035, .020), (.205, .062, .019), (.255, .052, .009)))
    blob(*at((.150, -.005, .017), (.215, -.020, .010), (.262, .002, .007)))
    blob(*at((.140, -.010, .016), (.200, -.052, .009), (.243, -.056, .007)), up=0.8)
    blob(*at((-.010, -.008, .026), (-.052, -.050, .012), (-.100, -.036, .008), (-.140, -.060, .007)))
    blob(*at((.005, -.010, .020), (-.028, -.062, .010), (-.078, -.072, .007)), up=0.8)
    blob(*at((-.028, .015, .009), (-.090, .055, .006), (-.125, .085, .004)))
    blob(*at((.200, .078, .010), (.178, .050, .008)))  # the ear
    line(*[(x + a * s, y + b * s) for a, b in ((.165, .058), (.190, .025))], w=0.005 * s)


def hunt(blob, line):
    """1.70 x 0.84 studs: a stag in full leap, his antlers the crown of the picture, two hounds at his heels, an oak at either end."""
    X, Y, k = 0.56, -0.13, 1.18

    def b(*q, **kw):
        blob(*[(x * k + X - 0.1, y * k + Y, r * k) for x, y, r in q], **kw)
    b((.49, .365, .060), (.52, .368, .064), (.60, .375, .055), (.70, .40, .068), (.755, .47, .042), (.800, .535, .030), (.835, .565, .026), (.895, .535, .013))
    b((.73, .375, .032), (.830, .365, .018), (.812, .285, .011), (.830, .255, .012))
    b((.70, .360, .030), (.775, .300, .016), (.738, .235, .011), (.752, .208, .011), up=0.8)
    b((.49, .350, .054), (.420, .275, .026), (.355, .268, .015), (.280, .200, .012))
    b((.47, .360, .046), (.375, .318, .020), (.318, .325, .012), (.235, .275, .010), up=0.8)
    b((.440, .410, .015), (.415, .440, .009))
    b((.815, .590, .009), (.775, .615, .011), (.765, .600, .006))
    for dx, up in ((0, 1.0), (.028, .8)):  # antlers swept back
        b((.830 + dx, .585, .011), (.800 + dx, .655, .011), (.735 + dx, .705, .010), (.665 + dx, .725, .007), up=up)
        for (x, y), (u, v) in (((.815, .620), (.868, .655)), ((.785, .668), (.812, .735)), ((.735, .705), (.742, .765)), ((.695, .718), (.680, .770))):
            b((x + dx, y, .009), (u + dx, v, .005), up=up)
    q = lambda x, y, z: (.40 + x * .62, .30 + y * .62, z * .60)  # noqa: E731  (a tree far off)
    blob(q(0, .0, .024), q(.01, .30, .018), q(.03, .52, .012), up=0.55)
    for cx, cy in ((-.05, .50), (.02, .62), (.10, .60), (.12, .47), (-.02, .70), (.04, .40)):
        for a in np.arange(5) * 1.257 + cx * 20:
            blob(q(cx, cy, .014), q(cx + .04 * math.cos(a), cy + .04 * math.sin(a), .017), up=0.5)
    blob((.70, .60, .016), (.76, .615, .024), (.815, .635, .014), (.835, .632, .005))  # a falcon over the hounds
    for a, c in (((.78, .70), (.70, .765)), ((.73, .69), (.63, .70))):
        blob((.765, .625, .016), (*a, .014), (*c, .004))
    blob((.70, .60, .012), (.655, .590, .013), up=0.8)
    hound(blob, line, .46, .17, 1.55)
    hound(blob, line, 1.00, .105, 1.35)
    r = np.random.default_rng(4)
    for x0, s, z in ((.06, 1, 1.0), (1.62, -1, 0.82)):  # the oaks
        t = lambda x, y, q: (x0 + s * z * x, y * z, q * z)  # noqa: E731
        blob(t(0, .02, .030), t(.02, .22, .024), t(.01, .40, .020), t(.05, .56, .014))
        blob(t(.012, .34, .016), t(.12, .48, .011), t(.17, .56, .008))
        for cx, cy in ((-.03, .56), (.04, .64), (.11, .69), (.20, .64), (.13, .56), (.25, .56), (.03, .50), (.19, .74), (.0, .73)):
            for a in r.uniform(0, 6.28, 1) + np.arange(5) * 1.257:
                blob(t(cx, cy, .013), t(cx + .036 * math.cos(a), cy + .036 * math.sin(a), .015), up=0.8)
    for x in np.arange(0.02, 1.70, 0.085):  # grass
        for a in (-0.5, 0.0, 0.5):
            blob((x, .0, .008), (x + a * .06, .06 - .02 * abs(a), .003), up=0.7)


def vine(blob, line, n=5, w=1.2, h=0.24):
    """A running scroll with a leaf in every bend and a five-petalled rose in its middle."""
    q = np.linspace(0, 1, 90)
    y = h / 2 + h * 0.26 * np.sin(q * n * 2 * math.pi)
    blob(*[(a * w, b, 0.010) for a, b in zip(q, y)])
    for i in range(2 * n):
        x, s = (i + 0.5) / (2 * n) * w, 1 if i % 2 == 0 else -1
        c = (x, h / 2 - s * h * 0.02)
        t = np.linspace(0, 4.6, 14)
        r = 0.050 * (1 - t / 5.4)
        blob(*[(c[0] + a * math.cos(s * k), c[1] - s * 0.01 + a * math.sin(s * k), 0.0085) for a, k in zip(r, t)])
        for k in (-0.6, 0.6):
            blob((x + 0.03 * k, h / 2 + s * h * 0.30, 0.012), (x + 0.075 * k, h / 2 + s * h * 0.42, 0.004))


# ---------------------------------------------------------------------------------------------------------- paint
def carve(cv, h, depth=1.0, gain=1.0):
    """Turns a height map into old carved ivory: cuts honey-brown, crowns polished pale, light from above on every slope."""
    s = max(1.0, cv.ppu * 0.012)
    low = K.blur(h.astype(np.float32), s * 2.2)
    cut = np.clip((low - h) * 2.6, 0, 1)
    up = np.clip(h - np.roll(h, -int(round(s)), 0), -1, 1)  # (row 0 is the top: the row under it)
    cv.mul(1 + 0.42 * np.clip(-up, -1, 1) * depth * -1)
    cv.img = L.mix(cv.img, IVORY_L, np.clip((h - low) * 1.7, 0, 0.75) * gain)
    cv.img = L.mix(cv.img, CUT, np.clip(cut * depth, 0, 0.88))
    cv.hgt = cv.hgt + 1.8 * depth * h


def lay_ivory(seed=1, grain=0.0, cracks=6):
    """The bone itself: warm patches, hair cracks along the tusk, the finest cross-hatched grain."""
    def f(cv):
        n, m, q = noise(cv, 0.20, seed), noise(cv, 0.05, seed + 1), noise(cv, 0.012, seed + 2)
        cv.img = L.mix(cv.img, IVORY_D, np.clip(0.55 * (n - 0.45) + 0.16 * m, 0, 0.30))
        cv.img = L.mix(cv.img, IVORY_L, np.clip(0.55 - 1.2 * n + 0.2 * q, 0, 0.45))
        cv.mul(0.96 + 0.07 * q)
        r = np.random.default_rng(seed + 9)
        for _ in range(cracks):
            u, w, a, b = r.uniform(-0.45, 0.45) * cv.W, r.uniform(0.002, 0.004), *sorted(r.uniform(0, 1, 2))
            k = np.exp(-((cv.su - u - 0.02 * n - 0.01 * m) / w) ** 2) * smooth(a, a + 0.05, cv.V) * smooth(b, b - 0.08, cv.V)
            cv.img = L.mix(cv.img, "#7A5530", k * 0.55)
    return f


def gilt_edge(cv, d, w=0.030):
    """A gilded moulding along `d` = 0."""
    n = noise(cv, 0.05, 33)
    k = 1 - smooth(w - 0.004, w + 0.002, d)
    cv.img = L.mix(cv.img, GOLD, k * np.clip(1.05 - 0.25 * n, 0, 1))
    cv.img = L.mix(cv.img, GOLD_L, np.exp(-((d - w * 0.42) / (w * 0.20)) ** 2) * 0.75)
    cv.mul(1 - 0.55 * np.exp(-((d - w - 0.008) / 0.009) ** 2))
    cv.hgt = cv.hgt + 1.0 * k


def rect_edge(cv):
    return np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)


def lay_flap(front):
    """The flap: a plate of ivory let into leather, the hunt carved into it, a gilded moulding round it."""
    def f(cv):
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge) - 0.075
        img = cv.img.copy()
        cv.img = L.mix(cv.img, "#E2CFA3", np.ones_like(d))
        cv.mul(0.96 + 0.07 * noise(cv, 0.12, 3) + 0.05 * noise(cv, 0.012, 4))
        x, y = cv.su * front, cv.sv
        T = pic("hunt", 1.70, 0.84, hunt)
        k = min(cv.W * 0.80 / T[1], (cv.H - 0.22) / T[2])
        h = read(T, x / k + T[1] / 2, (y - 0.115) / k)
        cv.img = L.mix(cv.img, IVORY_D, (h < 0.05) * (0.12 + 0.20 * noise(cv, 0.02, 8)) * smooth(0.03, 0.07, d))  # the sunk ground
        carve(cv, h, 1.0)
        gilt_edge(cv, np.where(d > 0, d, 9), 0.026)
        out = d <= 0
        cv.img = np.where(out[..., None], img, cv.img)
        cv.hgt = np.where(out, 0.4, cv.hgt)
        on = np.modf(cv.su / 0.05 + 50)[0]
        s = np.exp(-((d + 0.040) / 0.007) ** 2)
        cv.img = L.mix(cv.img, "#C7A56A", s * ((on > 0.25) & (on < 0.8)) * 0.8)
        # where the calf rubs, the carving is worn flat and shines
        g = np.exp(-((x / cv.W - 0.30) / 0.10) ** 2 - ((y / cv.H - 0.45) / 0.28) ** 2) * (d > 0.03)
        cv.img = L.mix(cv.img, IVORY_L, g * 0.35)
    return f


def lay_board(cv):
    """The saddle's back board under the swans: a scroll of roses."""
    lay_ivory(5)(cv)
    T = pic("vine", 1.2, 0.24, vine)
    k = 1.25
    h = read(T, np.modf(cv.su / k / T[1] + 10.5)[0] * T[1], (cv.sv - cv.H * 0.45) / k + T[2] / 2)
    cv.img = L.mix(cv.img, IVORY_D, (h < 0.05) * 0.20 * (np.abs(cv.sv - cv.H * 0.45) < T[2] * k / 2))
    carve(cv, h, 0.75)
    for v in (cv.H * 0.45 - T[2] * k / 2 - 0.02, cv.H * 0.45 + T[2] * k / 2 + 0.02):
        e = np.exp(-((cv.sv - v) / 0.010) ** 2)
        cv.img = L.mix(cv.img, GOLD, e * 0.9)
        cv.hgt = cv.hgt + e


def lay_quill(seed=1):
    """One carved wing feather, on both faces of its slab (V 0 = the root)."""
    def f(cv):
        lay_ivory(seed, cracks=2)(cv)
        x = (np.modf(cv.U * 2)[0] - 0.5) * 2  # -1..1 across either face
        w = cv.W * 0.25
        q = np.modf((cv.sv - np.abs(x) * w * 1.3) / 0.030 + 20)[0]
        h = 0.55 + 0.35 * np.sin(q * math.pi) * (np.abs(x) < 0.90)
        h = np.maximum(h, np.exp(-(x / 0.13) ** 2) * 1.0) * smooth(1.0, 0.82, np.abs(x))
        carve(cv, h.astype(np.float32), 0.85)
        cv.mul(0.80 + 0.22 * smooth(0.0, 0.35, cv.V))
    return f


def lay_plumage(cv):
    """The swans' bodies and necks: small laid feathers."""
    lay_ivory(12, cracks=3)(cv)
    y = cv.sv / 0.045
    i = np.floor(y)
    x = cv.su / 0.055 + 0.5 * (i % 2)
    a, b = np.abs(x - np.round(x)) * 2, y - i
    h = np.clip(1 - np.abs(b - 0.25 - 0.55 * (1 - a ** 2)) * 1.4, 0, 1) * 0.8
    carve(cv, h.astype(np.float32), 0.55)


def lay_neck(cv):
    """The neck (V 0 at the breast .. 1 the head): smooth, soft down cut only near the breast, a small dark eye either side."""
    lay_ivory(13, cracks=0)(cv)
    a = np.sin(cv.sv / 0.034 * math.pi + 1.5 * np.sin(cv.U * 6 * math.pi))
    k = smooth(0.62, 0.0, cv.V)
    cv.mul(1 - 0.26 * k * smooth(0.2, 1.0, a))
    cv.hgt = cv.hgt - 0.4 * k * smooth(0.2, 1.0, a)
    cv.img = L.mix(cv.img, IVORY_L, 0.45 * np.exp(-((cv.U - 0.25) / 0.10) ** 2))
    cv.img = L.mix(cv.img, "#A07A48", 0.35 * np.exp(-((cv.U - 0.75) / 0.14) ** 2))
    cv.img = L.mix(cv.img, "#2A1608", 1 - smooth(0.010, 0.014, np.hypot((cv.U - 0.25) * cv.W, (cv.V - 0.92) * cv.H)))


def lay_bill(cv):
    lay_ivory(14, cracks=0)(cv)
    k = smooth(0.50, 0.58, cv.V)
    cv.img = L.mix(cv.img, "#4A2C18", np.exp(-((cv.V - 0.52) / 0.05) ** 2) * 0.9)
    cv.img = L.mix(cv.img, GOLD, k)


def lay_rosette(gold=True, lobes=6):
    """A carved ivory rose, seen from above: two rounds of petals and a gilt heart. U round it, V from its rim in to the middle."""
    def f(cv):
        lay_ivory(21, cracks=0)(cv)
        v = cv.V  # (0 .. the rim's foot, then the face: lengths by the piece's own rows)
        r, a = np.clip(1.03 * (1 - v) / (1 - 0.18), 0, 1.2), cv.U * lobes
        q, p = np.abs(np.modf(a)[0] - 0.5) * 2, np.abs(np.modf(a + 0.5)[0] - 0.5) * 2
        out = np.clip(1 - np.abs((r - 0.72) / 0.28) ** 2.5 - 0.9 * p ** 3, 0, 1) ** 0.6
        inn = np.clip(1 - np.abs((r - 0.42) / 0.20) ** 2.5 - 0.9 * q ** 3, 0, 1) ** 0.6
        h = np.maximum(out * 0.75, inn)
        vein = np.exp(-(p / 0.10) ** 2) * (r > 0.6) + np.exp(-(q / 0.10) ** 2) * (r < 0.55) * (r > 0.3)
        h = np.clip(h - 0.25 * vein, 0, 1)
        rim = smooth(0.985, 1.0, r)
        carve(cv, h.astype(np.float32), 1.0)
        cv.img = L.mix(cv.img, CUT, (h < 0.12) * (1 - rim) * 0.6)
        if gold:
            cv.img = L.mix(cv.img, GOLD, 1 - smooth(0.23, 0.26, r))
            cv.img = L.mix(cv.img, GOLD_L, np.exp(-((r - 0.09) / 0.05) ** 2) * 0.8)
            cv.img = L.mix(cv.img, CUT, rim * 0.55)
    return f


def lay_goldcord(pitch=0.055):
    """Laid gold cord: slanting strands, brown between them."""
    def f(cv):
        t = np.modf(cv.sv / pitch + cv.U * 2 + 20)[0]
        s = np.sin(math.pi * t)
        cv.img = L.mix(cv.img, "#E9CF92", smooth(0.35, 0.95, s) * 0.75)
        cv.img = L.mix(cv.img, "#8A6428", np.exp(-(np.minimum(t, 1 - t) / 0.12) ** 2) * 0.70)
        cv.hgt = cv.hgt + s
    return f


def lay_silk(seed=1, damask=1.0):
    """Ivory silk: uneven sheen, a woven lattice of small roses half a tone deeper than the ground."""
    def f(cv):
        n, m = noise(cv, 0.26, seed), noise(cv, 0.012, seed + 1)
        cv.img = L.mix(cv.img, SILK_D, np.clip(0.55 * (n - 0.45), 0, 0.3))
        cv.img = L.mix(cv.img, SILK_L, np.clip(0.4 - 0.9 * n, 0, 0.4))
        a, b = (cv.su + cv.sv) / 0.26, (cv.su - cv.sv) / 0.26
        u, v = a - np.round(a), b - np.round(b)
        r, t = np.hypot(u, v), np.arctan2(v, u)
        rose = smooth(0.03, -0.03, r - 0.23 - 0.055 * np.cos(5 * t))
        lat = np.exp(-(np.abs(np.minimum(np.abs(np.abs(u) - 0.5), np.abs(np.abs(v) - 0.5))) / 0.035) ** 2)
        k = np.clip(np.maximum(rose * (1 - 0.8 * smooth(0.09, 0.05, r)), lat * 0.7), 0, 1) * damask
        cv.img = L.mix(cv.img, "#B59E74", k * 0.52)
        cv.mul(0.96 + 0.07 * m + 0.02 * np.sin(cv.sv / 0.010 * math.pi))
        cv.hgt = cv.hgt + 0.25 * k + 0.05 * m
    return f


def braid(cv, d, o, w, s):
    """A flat gold braid along `d` = o, its plait low in contrast."""
    k = 1 - smooth(w - 0.003, w + 0.003, np.abs(d - o))
    t = np.sin(s / 0.030 * math.pi) * np.sin((d - o) / w * math.pi)
    cv.mul(1 - 0.35 * np.exp(-((np.abs(d - o) - w - 0.006) / 0.008) ** 2))
    cv.img = L.mix(cv.img, GOLD, k * 0.96)
    cv.mul(1 + 0.20 * t * k)
    cv.img = L.mix(cv.img, GOLD_L, k * np.clip(t - 0.35, 0, 1) * 0.7)
    cv.hgt = cv.hgt + k * (0.8 + 0.3 * t)


def lay_flank(cv):
    """The cloth under the stirrup (V 0 = the hem): a gold braid, a carved-looking running scroll in gold thread, a second braid."""
    lay_silk(3)(cv)
    braid(cv, cv.sv, 0.050, 0.022, cv.su)
    braid(cv, cv.sv, 0.300, 0.013, cv.su)
    T = pic("vine", 1.2, 0.24, vine)
    h = read(T, np.modf(cv.su / T[1] / 0.92 + 10)[0] * T[1], (cv.sv - 0.175) / 0.92 + T[2] / 2)
    k = smooth(0.15, 0.4, h)
    cv.mul(1 - 0.35 * np.clip(K.blur(k.astype(np.float32), cv.ppu * 0.014) * 1.6, 0, 1) * (1 - k))
    cv.img = L.mix(cv.img, GOLD, k * 0.92)
    cv.img = L.mix(cv.img, GOLD_L, k * smooth(0.6, 0.9, h) * 0.5)
    cv.hgt = cv.hgt + k


def lay_band(cv):
    """The net's hem, one swag long (U along it on both faces, V up): silk between two gold braids, small roses in gold thread."""
    lay_silk(8, 0.0)(cv)
    d = np.minimum(cv.sv, cv.H - cv.sv)
    braid(cv, d, 0.020, 0.015, cv.su)
    x = (np.modf(cv.su / 0.185 + 10.5)[0] - 0.5) * 0.185
    y = cv.sv - cv.H / 2
    r = np.hypot(x, y) / (1 + 0.28 * np.cos(5 * np.arctan2(y, x)))
    k = 1 - smooth(0.026, 0.031, r)
    cv.img = L.mix(cv.img, "#C39A4C", k * 0.9)
    cv.img = L.mix(cv.img, SILK_L, 1 - smooth(0.008, 0.012, r))
    cv.hgt = cv.hgt + 0.6 * k


def lay_yoke(cv):
    """The small silk saddle-tail on the back that the net hangs from: braid round it, roses woven in."""
    lay_silk(9)(cv)
    d = np.minimum(np.minimum(cv.H - cv.sv + 9, cv.sv), cv.edge)
    braid(cv, d, 0.070, 0.024, cv.su + cv.sv)
    braid(cv, d, 0.135, 0.009, cv.su + cv.sv)


def lay_tassel(cv):
    """V 0 = the free ends: ivory silk threads, their tips gold; a gold-wound head and a little collar."""
    r = np.random.default_rng(5)
    c = r.uniform(0.70, 1.18, 40)[np.clip((cv.U * 40).astype(int), 0, 39)]
    k = smooth(0.70, 0.66, cv.V)
    cv.mul(1 + (c - 1) * k)
    cv.img = L.mix(cv.img, SILK_D, k * smooth(0.45, 0.68, cv.V) * 0.45)
    cv.img = L.mix(cv.img, GOLD, k * smooth(0.10, 0.04, cv.V + 0.05 * (c - 1)) * 0.6)
    t = np.sin(cv.sv / 0.016 * math.pi)
    cv.img = L.mix(cv.img, GOLD, (1 - k) * 0.96)
    cv.mul(1 + 0.22 * t * (1 - k))
    cv.img = L.mix(cv.img, GOLD_D, np.exp(-((cv.V - 0.69) / 0.018) ** 2) * 0.8)
    cv.hgt = cv.hgt + (c - 0.9) * k + 0.6 * (1 - k)


def lay_lace(cv):
    """The scalloped edge of the flank cloth: gold rim, a gold bud in every lobe. One lobe wide."""
    x, y = cv.su, cv.sv
    q = np.hypot(cv.U - 0.5, (1 - cv.V) * 0.62) * 2
    cv.mul(0.92 + 0.10 * noise(cv, 0.02, 3))
    cv.img = L.mix(cv.img, GOLD, smooth(0.80, 0.86, q))
    cv.img = L.mix(cv.img, GOLD_L, np.exp(-((q - 0.95) / 0.05) ** 2) * 0.6)
    r = np.hypot(x, y - cv.H * 0.55)
    cv.img = L.mix(cv.img, "#C39A4C", (1 - smooth(0.020, 0.025, r)) * 0.9)
    cv.hgt = cv.hgt + smooth(0.80, 0.86, q) + 0.5 * (r < 0.023)


def lay_petal(cv):
    """White rose petal (V 0 = its foot): green-gold shade in the foot, a turned edge."""
    n = noise(cv, 0.03, 4)
    cv.img = L.mix(cv.img, "#B39A62", smooth(0.55, 0.0, cv.V) * 0.75)
    cv.mul(0.92 + 0.10 * n)
    e = np.minimum(1 - cv.V, np.minimum(cv.U, 1 - cv.U) * 1.2)
    cv.img = L.mix(cv.img, "#F6F0E2", np.exp(-(e / 0.10) ** 2) * 0.8)
    cv.mul(1 - 0.18 * np.exp(-((e - 0.20) / 0.07) ** 2))


def lay_heart(cv):
    t = np.sin((cv.U * 3 + cv.V * 2.4) * 2 * math.pi)
    cv.mul(0.88 + 0.14 * t)
    cv.img = L.mix(cv.img, "#A88C54", np.clip(-t - 0.3, 0, 1) * 0.7)


def lay_leaf(cv):
    a = np.abs(cv.U - 0.5) * 2
    cv.mul(0.80 + 0.25 * a)
    cv.img = L.mix(cv.img, "#A9B07A", np.exp(-(a / 0.08) ** 2) * 0.7)
    cv.mul(1 - 0.2 * np.exp(-((np.modf((cv.V - a * 0.25) * 6 + 9)[0] - 0.5) / 0.12) ** 2))


def lay_beads(size=0.062, gold=0):
    """A string of pearls round a tube: a shade in every waist, one bead in `gold` gilt."""
    def f(cv):
        i = np.floor(cv.sv / size)
        t = np.modf(cv.sv / size)[0] - 0.5
        a = (cv.U - 0.25) * 2 * math.pi
        cv.mul(np.clip(1.06 - 1.9 * np.abs(t) ** 2.4 * 2, 0.70, 1.08) * (0.90 + 0.10 * np.sin(a)))
        cv.img = L.mix(cv.img, "#A88A5C", smooth(0.30, 0.5, np.abs(t)) * 0.5)
        if gold:
            cv.img = L.mix(cv.img, GOLD, (i % gold == 0) * 0.9)
        cv.img = L.mix(cv.img, "#FFFDF4", np.exp(-((t - 0.12) / 0.14) ** 2) * 0.35)
        cv.hgt = cv.hgt + 0.6 * np.sqrt(np.clip(1 - (t * 2) ** 2, 0, 1))
    return f


def lay_sleeve(cv):
    """The tail's sleeve: silk, a gold net sewn over it with a pearl on every knot, braids at both ends."""
    lay_silk(17, 0.0)(cv)
    n = max(3, round(cv.W / 0.34))
    a, b = cv.U * n + cv.sv / 0.40, cv.U * n - cv.sv / 0.40
    da, db = np.abs(a - np.round(a)) * 0.3, np.abs(b - np.round(b)) * 0.3
    k = np.maximum(np.exp(-(da / 0.014) ** 2), np.exp(-(db / 0.014) ** 2))
    cv.mul(1 - 0.30 * np.exp(-(np.minimum(da, db) / 0.036) ** 2) * (1 - k))
    cv.img = L.mix(cv.img, GOLD, np.clip(k * 1.2, 0, 1) * 0.92)
    r = np.hypot(da, db)
    cv.img = L.mix(cv.img, "#F2EADB", 1 - smooth(0.030, 0.036, r))
    cv.hgt = cv.hgt + k + 0.8 * (r < 0.034)
    braid(cv, np.minimum(cv.sv, cv.H - cv.sv), 0.045, 0.030, cv.su)


def lay_horn(cv):
    """V 0 = the mouthpiece .. 1 the bell: ivory, two carved rings of leaves, gold mounts."""
    lay_ivory(23, cracks=3)(cv)
    for v in (0.34, 0.80):
        y = (cv.V - v) * cv.H
        p = np.abs(np.modf(cv.U * 6)[0] - 0.5) * 2
        h = np.clip(1 - np.abs(y) / 0.055 - 0.6 * p, 0, 1) ** 0.5
        carve(cv, h.astype(np.float32), 1.0)
    for a, b in ((0.0, 0.10), (0.44, 0.50), (0.66, 0.71), (0.93, 1.0)):
        k = (cv.V >= a) & (cv.V <= b)
        cv.img = L.mix(cv.img, GOLD, k * 0.96)
        cv.img = L.mix(cv.img, GOLD_L, k * np.exp(-((cv.V - (a + b) / 2) / 0.012) ** 2) * 0.7)
        cv.hgt = cv.hgt + k


def lay_purse(cv):
    """An alms purse of wine velvet, a swan's feather in gold thread, gathered at its mouth."""
    n = noise(cv, 0.05, 3)
    cv.mul(0.85 + 0.25 * n + 0.18 * np.sin(cv.su / 0.035 * math.pi) * smooth(0.55, 0.9, cv.V))
    a, b = np.modf((cv.su + cv.sv) / 0.11 + 9)[0] - 0.5, np.modf((cv.su - cv.sv) / 0.11 + 9)[0] - 0.5
    k = np.maximum(np.exp(-(a / 0.09) ** 2), np.exp(-(b / 0.09) ** 2)) * smooth(0.75, 0.70, cv.V)
    cv.img = L.mix(cv.img, GOLD, k * 0.8)
    cv.hgt = cv.hgt + k
    braid(cv, cv.sv, cv.H * 0.78, 0.022, cv.su)


def lay_collar(cv):
    """The breast collar: silk between braids, a scroll in gold thread between the rosettes."""
    lay_silk(27, 0.0)(cv)
    d = np.minimum(cv.sv, cv.H - cv.sv)
    braid(cv, d, 0.066, 0.017, cv.su)
    T = pic("vine", 1.2, 0.24, vine)
    h = read(T, np.modf(cv.su / T[1] / 0.70 + 10)[0] * T[1], (cv.sv - cv.H / 2) / 0.70 + T[2] / 2)
    k = smooth(0.15, 0.4, h) * (d > 0.085)
    cv.img = L.mix(cv.img, GOLD, k * 0.9)
    cv.hgt = cv.hgt + k


def lay_bowedge(cv):
    """Walnut leather rolled over the bows' edge, a gold cord sewn along either side."""
    n = noise(cv, 0.07, 9)
    cv.mul(0.85 + 0.35 * n + 0.35 * np.exp(-((cv.V - 0.5) / 0.2) ** 2))
    for u in (0.3, 0.7):
        braid(cv, cv.U * cv.W, u * cv.W, 0.013, cv.sv)


def lay_giltwear(seed=1):
    def f(cv):
        n, m = noise(cv, 0.06, seed), noise(cv, 0.015, seed + 1)
        cv.img = L.mix(cv.img, GOLD_D, np.clip(0.8 * (n - 0.35) + 0.15 * m, 0, 0.45))
        cv.img = L.mix(cv.img, GOLD_L, np.exp(-(np.minimum(cv.sv, cv.H - cv.sv) / 0.012) ** 2) * 0.6)
    return f


def styles():
    st = base_styles(WINE, WINE_L)
    plain = dict(weave=0.0, fold_amount=0.0, mottle=0.0, slub=0.0)
    for sd in (-1, 1):
        st["flap%d" % sd] = cloth(WALNUT, [], **plain)
        st["flap%d" % sd]["layers"] = [lay_flap(-sd)]
    tan = "#6A4429"
    for k in ("strap", "leathers", "knee", "flap", "hanger"):
        st[k] = dict(st[k], col=WALNUT if k != "leathers" else tan)
    st["seat"] = dict(leather(WINE, 1, layers=[lay_velvet, *st["seat"]["layers"][2:]], stitch=False, rub=0.0))
    st["padded"] = leather(WINE, 2, layers=[lay_velvet, st["padded"]["layers"][-1]], stitch=False, rub=0.0)
    st["cantle"] = cloth(IVORY, [lay_board], **plain)
    st["pommel"] = cloth(IVORY, [lay_board], **plain)
    st["bowrim"] = cloth(WALNUT, [lay_bowedge], **plain)
    st["stirrup"] = cloth("#76561F", [lay_giltwear(5)], **plain)
    st["tread"] = steel(21, dents=0, wear=0, col="#4A3E30", layers=st["tread"]["layers"][-1:] if "layers" in st["tread"] else [])
    st["nail"] = cloth("#A97C2C", [lay_giltwear(6)], **plain)
    st["rug"] = cloth(SILK, [lay_flank, ZL.lay_wear(0.08, 0.08)], **dict(plain, fold_amount=0.55))
    st["ivory"] = cloth(IVORY, [lay_ivory(2)], **plain)
    for i in range(3):
        st["quill%d" % i] = cloth(IVORY, [lay_quill(31 + i * 5)], **plain)
    st["plumage"] = cloth(IVORY, [lay_plumage], **plain)
    st["swanneck"] = cloth(IVORY, [lay_neck], **plain)
    st["bill"] = cloth(IVORY, [lay_bill], **plain)
    st["rosette"] = cloth(IVORY, [lay_rosette()], **plain)
    st["rosette5"] = cloth(IVORY, [lay_rosette(lobes=8)], **plain)
    st["cord"] = cloth("#C9A050", [lay_goldcord(0.085)], **plain)
    st["band"] = cloth(SILK, [lay_band], **plain)
    st["yoke"] = cloth(SILK, [lay_yoke], **plain)
    st["tassel"] = cloth(SILK, [lay_tassel], **plain)
    st["lace"] = cloth(SILK, [lay_lace], **plain)
    st["petal"] = cloth("#E9DFC8", [lay_petal], **plain)
    st["heart"] = cloth("#E3D4AE", [lay_heart], **plain)
    st["leaf"] = cloth("#56633A", [lay_leaf], **plain)
    st["pearls"] = cloth("#EADFCB", [lay_beads()], **plain)
    st["pearl"] = cloth("#EFE6D4", [lambda cv: cv.mul(0.80 + 0.28 * smooth(0.0, 0.8, cv.V))], **plain)
    st["sleeve"] = cloth(SILK, [lay_sleeve], **plain)
    st["horn"] = cloth(IVORY, [lay_horn], **plain)
    st["mouth"] = cloth("#2A1A10", [lambda cv: setattr(cv, "img", L.mix(cv.img, GOLD, smooth(0.42, 0.34, cv.V)))], **plain)
    st["purse"] = cloth(WINE, [lay_purse], **plain)
    st["collar"] = cloth(SILK, [lay_collar], **plain)
    st["lining"] = cloth("#3A1D12", [], **plain)
    st["petalv"] = cloth(IVORY, [lay_quill(61)], **plain)
    return st


def lay_velvet(cv):
    n, m = noise(cv, 0.14, 6), noise(cv, 0.014, 7)
    cv.img = L.mix(cv.img, WINE_L, np.clip(0.75 * n + 0.15 * m - 0.15, 0, 0.6))
    cv.img = L.mix(cv.img, "#2A0A12", np.clip(0.4 - n, 0, 0.5))


# ---------------------------------------------------------------------------------------------------------- the set
class Palfrey(Merchant):
    CANTLE, POMMEL, BOW_SLOT = (3.80, 0.24, 7), (3.94, 0.41, 10), "ivory"
    # the net's hem from above, front to tail (+X side), and its height
    HEM = np.array([(0.90, 0.66), (1.03, 0.82), (1.13, 1.03), (1.15, 1.29), (1.08, 1.57), (0.97, 1.80), (0.86, 1.91), (0.73, 1.97)])  # (nearer the middle its roses go into the swinging tail)
    HEM_Y = (2.40, 2.24, 2.10, 2.02, 1.98, 1.99, 2.05, 2.14)
    COLS, LEVELS = 8, 3  # half meshes along the hem, and up
    TOP = 0.26  # where the net comes out from under the yoke, of the way from the spine to the hem
    count = 0

    def nm(self, s):
        self.count += 1
        return f"{s}_{self.count}"

    # ------------------------------------------------------------------------------------------------ small parts
    def slab(self, pts, nrm, th, slot, style, bind, part, share=None, dens=1.0, caps=True, soft=False):
        """A carved slat with two faces: `pts` rows (root to tip) x columns, `nrm` its face's normals, `th` its thickness."""
        P0 = np.asarray(pts, float)
        N = unit(np.broadcast_to(np.asarray(nrm, float), P0.shape))
        ring = np.concatenate([P0, (P0 - N * th)[:, ::-1]], 1)
        mid = ring.mean(1)
        p = self.st.grid(self.nm("slab"), ring, slot, style, bind, part, closed=True, uv="norm", share=share or style, dens=dens,
                         caps=(None, mid[-1]) if caps else (None, None))
        p.tube_path = dense(mid)
        p.soft = soft
        p.turned = np.ones(ring.shape[0] * ring.shape[1], bool)
        return p

    def rosette(self, p, n, r, bind, part, style="rosette", m=12, tall=1.0):
        """A carved rose: a scalloped rim, a dished face, a raised heart."""
        n = unit(n)
        a = unit(np.cross(V(0, 1, 0) if abs(n[1]) < 0.9 else V(0, 0, 1), n))
        b = np.cross(n, a)
        t = np.linspace(0, 2 * math.pi, m + 1)[:-1]
        lobe = np.where(np.arange(m) % 2, 0.84, 1.0) if m >= 12 else np.ones(m)
        rows = [[p + n * h * r * tall + (a * math.cos(q) + b * math.sin(q)) * r * (k if k < 0.3 else k * e) for q, e in zip(t, lobe)]
                for h, k in ((-0.12, 1.0), (0.16, 0.97), (0.34, 0.17))]
        g = self.st.grid(self.nm("rosette"), np.array(rows), "ivory", style, bind, part, closed=True, uv="norm", inside=p - n * 3 * r,
                         share="ros" + style, dens=2.6, caps=(None, p + n * 0.42 * r * tall))
        g.turned = np.ones(len(rows) * m, bool)

    def drop(self, p, r, bind, part, m=5):
        """A pear-shaped pearl that hangs from `p`."""
        rows = [[p + V(math.cos(a) * r * k, -r * y, math.sin(a) * r * k) for a in np.linspace(0, 2 * math.pi, m + 1)[:-1]] for y, k in ((2.75, 0.72), (1.85, 1.0), (0.2, 0.30))]
        g = self.st.grid(self.nm("drop"), np.array(rows), "pearl", "pearl", bind, part, closed=True, uv="norm", share="drop", inside=p - V(0, 1.7 * r, 0),
                         caps=(p - V(0, 3.05 * r, 0), None), dens=1.5)
        g.soft = True
        g.turned = np.ones(3 * m, bool)

    def bead(self, p, n, r, bind, part, slot="pearl", style="pearl"):
        """A round pearl (or gold knot) sewn on: the half of it that shows."""
        n = unit(n)
        a = unit(np.cross(V(0, 1, 0), n))
        b = np.cross(n, a)
        rows = [[p + n * h * r + (a * math.cos(q) + b * math.sin(q)) * r * k for q in np.linspace(0, 2 * math.pi, 7)[:-1]] for h, k in ((-0.25, 1.0), (0.55, 0.80))]
        g = self.st.grid(self.nm("bead"), np.array(rows), slot, style, bind, part, closed=True, uv="norm", share="bead" + style, inside=p - n * 2 * r,
                         caps=(None, p + n * 0.95 * r), dens=1.5)
        g.soft = True
        g.turned = np.ones(12, bool)

    def cord(self, path, r, bind, part, sides=3, style="cord", slot="goldthread", dens=1.2):
        """A round cord along `path`; its rings are carried along without a twist (`Set.tube` pinched some of them shut)."""
        path = np.asarray(path, float)
        t = unit(np.gradient(path, axis=0))
        u = unit(np.cross(t[0], V(0.31, 0.12, 0.94) if abs(t[0][2]) < 0.8 else V(0, 1, 0)))
        rows = []
        for p, d in zip(path, t):
            u = unit(u - d * (u @ d))
            w = np.cross(d, u)
            rows.append([p + (u * math.cos(q) + w * math.sin(q)) * r for q in np.linspace(0, 2 * math.pi, sides + 1)[:-1]])
        g = self.st.grid(self.nm("cord"), np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=style, dens=dens)
        g.soft, g.tube_path = True, dense(path)
        g.turned = np.ones(len(path) * sides, bool)
        return g

    def tassel(self, p, d, n, ln, r, bind, part, m=5):
        """A silk tassel under a gold head, a cord's end over it."""
        d = unit(d)
        a = unit(np.cross(d, n))
        b = np.cross(d, a)
        rows = [[p + d * ln * u + (a * math.cos(q) + b * math.sin(q)) * r * k for q in np.linspace(0, 2 * math.pi, m + 1)[:-1]]
                for u, k in (((1.0, 1.02), (0.50, 0.86), (0.29, 0.44), (0.18, 0.72), (0.0, 0.25)) if m > 4 else ((1.0, 1.1), (0.30, 0.55), (0.18, 0.80), (0.0, 0.25)))]
        g = self.st.grid(self.nm("tassel"), np.array(rows), "satin", "tassel", bind, part, closed=True, uv="norm", inside=p + d * ln * 0.5,
                         share="tassel", caps=(p + d * ln * 0.94, None), dens=1.5)
        g.turned = np.ones(len(rows) * m, bool)

    def rose(self, p, n, r, bind, part, up=V(0, 1, 0), leaves=2):
        """A white rose: five open petals, five folded ones, the closed heart."""
        n = unit(n)
        a = unit(np.cross(up, n))
        b = np.cross(n, a)

        def petal(ang, r0, r1, h0, h1, h2, half, style="petal"):
            u = a * math.cos(ang) + b * math.sin(ang)
            w = np.cross(n, u)
            rows = [[p + u * q * r + n * h * r + w * k * wd * r + n * (abs(k) * 0.10) * r for k in (-1, 0, 1)]
                    for q, h, wd in ((r0, h0, half * 0.45), ((r0 + r1) / 2, h1, half), (r1, h2, half * 0.55))]
            g = self.st.grid(self.nm("petal"), np.array(rows), "petal", style, bind, part, uv="norm", share=style, inside=p - n * 5 * r, dens=1.6)
            g.soft, g.two_sided = True, True
            g.turned = np.ones(9, bool)
        for i in range(leaves):
            petal(0.5 + i * 2.6, 0.45, 1.75, 0.0, 0.06, -0.10, 0.40, "leaf")
        for i in range(5):
            petal(i * 1.2566, 0.15, 1.05, 0.05, 0.22, 0.16, 0.66)
        for i in range(4):
            petal(i * 1.571 + 0.6, 0.10, 0.62, 0.15, 0.42, 0.52, 0.48)
        rows = [[p + n * h * r + (a * math.cos(q) + b * math.sin(q)) * r * k for q in np.linspace(0, 2 * math.pi, 7)[:-1]] for h, k in ((0.10, 0.34), (0.50, 0.28))]
        g = self.st.grid(self.nm("heart"), np.array(rows), "petal", "heart", bind, part, closed=True, uv="norm", share="heart", inside=p, dens=1.6,
                         caps=(None, p + n * 0.60 * r))
        g.turned = np.ones(12, bool)

    # ------------------------------------------------------------------------------------------------ the net
    def haunch(self, n=33, nr=15):
        """The surface the net hangs on (+X side): rows from the spine down to the hem, columns front to tail. It lies on the croup and
        falls free from the widest part of the thigh; lifted afterwards till no pose of the walk, trot or gallop puts the thigh through it."""
        from scipy.interpolate import CubicSpline
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        m = self.st.m
        bv = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, self.coat).tolist())
        q, t = np.linspace(0, 1, len(self.HEM)), np.linspace(0, 1, 400)
        fine = CubicSpline(q, self.HEM)(t)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        S = np.linspace(0, s[-1], n)
        H = np.stack([np.interp(S, s, fine[:, k]) for k in range(2)], 1)
        c = S / S[-1]
        hemy = np.interp(np.interp(S, s, t), q, self.HEM_Y)
        A = np.interp(c, (0, 0.12, 0.62, 1), (0.60, 0.66, 1.24, 1.42))
        ys = np.arange(3.72, 1.80, -0.03)
        E, top = np.zeros((len(ys), n)), np.zeros(n)
        D = unit(H - np.stack([0 * A, A], 1))
        for i in range(n):
            d = V(D[i, 0], 0, D[i, 1])
            top[i] = bv.ray_cast(L.Vector((0.02, 6, A[i])), L.Vector((0, -1, 0)), 6)[0][1]
            for j, y in enumerate(ys):
                hit = bv.ray_cast(L.Vector((d * 3 + V(0, y, A[i])).tolist()), L.Vector((-d).tolist()), 3.0) if y <= top[i] else (None,)
                E[j, i] = 3.0 - hit[3] if hit[0] else 0
        E = np.maximum.accumulate(E, 0)
        E = np.maximum(E, gaussian_filter1d(maximum_filter1d(E, 3, axis=1), 1.4, axis=1))
        E = np.maximum(E, gaussian_filter1d(E, 2.0, axis=0) * (E > 0))
        U = np.zeros((nr, n, 3))
        for i in range(n):
            on = E[:, i] > 0
            y, e = np.concatenate([[top[i] + 0.02], ys[on]]), np.concatenate([[0.0], np.maximum.accumulate(E[on, i] + 0.03)])
            keep = y >= hemy[i] - 0.02
            y, e = y[keep], e[keep]
            y[-1] = hemy[i]
            ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(e)))])
            v = np.linspace(0, ln[-1], nr)
            yy, ee = np.interp(v, ln, y), np.interp(v, ln, e)
            U[:, i] = np.stack([D[i, 0] * ee, yy, A[i] + D[i, 1] * ee], -1)
        lift = np.zeros(U.shape[:2])
        N = L.grid_normals(U, V(1, 0.4, 0.5))
        bind, body = self.hind_bind(1), m.faces[(m.vgroup != "tail")[m.faces].all(1)].tolist()
        from scipy.ndimage import gaussian_filter
        poses = [f for _, f in self.frames]
        trees = [L.BVHTree.FromPolygons([L.Vector(k) for k in (m.pos if f is None else L.pose_points(m, f, m.pos, m.W)).tolist()], body) for f in poses]
        for r in range(7):
            Q = (U + N * lift[..., None]).reshape(-1, 3)
            W = bind(Q)
            need = np.zeros(len(Q))
            for f, tr in zip(poses, trees):
                G0 = Q if f is None else L.pose_points(m, f, Q, W)
                for i, g in enumerate(G0):
                    g = L.Vector(g.tolist())
                    at, _, _, d = tr.find_nearest(g, 0.6)
                    if at is not None:
                        need[i] = max(need[i], 0.045 - (-d if L.parity_inside(tr, g) else d))
            need = need.reshape(lift.shape)
            i = np.unravel_index(need.argmax(), need.shape)
            print("siatka", r, "gdzie", i, U[i].round(2), "najglebiej", round(float(need.max()) - 0.045, 3))
            if need.max() < 0.02:
                break
            lift = lift + np.maximum(need, gaussian_filter(need, 1.2)) * 0.9
            lift = np.minimum(np.maximum(lift, gaussian_filter(lift, 1.0)), 0.30)
        # (the lift folds the last columns a little: the way out is read from the even surface under it, or the hem's two faces cross)
        Q = U + N * lift[..., None]
        k = smooth(0.45, 0.85, np.linspace(0, 1, nr))[:, None, None]
        self.U = Q * (1 - k) + gaussian_filter1d(Q, 2.2, axis=1, mode="nearest") * k + N * (0.035 + 0.17 * smooth(0.5, 0.75, c)[None, :, None]) * k  # (no cusp in the hem where it turns in under the tail)
        self.Ns = unit(gaussian_filter(L.grid_normals(self.U, V(1, 0.4, 0.5)), (2, 2, 0)) + 1.5 * gaussian_filter(N, (1, 1, 0)))
        fold = np.einsum("ijk,ijk->ij", np.cross(np.diff(self.U, axis=1)[:-1], np.diff(self.U, axis=0)[:, :-1]), self.Ns[:-1, :-1])
        print("siatka zagiecia", np.argwhere(fold * np.sign(np.median(fold)) <= 0).tolist())
        print("siatka lift", round(float(lift.max()), 2))
        self.S = S

    def on(self, v, c, off=0.0):
        """A point of that surface and its normal: v 0 the spine .. 1 the hem (more = below it), c 0 front .. 1 tail; the +X side."""
        R, C = self.U.shape[:2]
        x, y = np.clip(c, 0, 1) * (C - 1), np.clip(v, 0, 1) * (R - 1)
        i, j = min(int(y), R - 2), min(int(x), C - 2)
        a, b = y - i, x - j
        f = lambda A: (A[i, j] * (1 - b) + A[i, j + 1] * b) * (1 - a) + (A[i + 1, j] * (1 - b) + A[i + 1, j + 1] * b) * a  # noqa: E731
        p, n = f(self.U), unit(f(self.Ns))
        if v > 1:
            p = p + (self.U[-1, j] - self.U[-2, j]) * (v - 1) * (R - 1)
        return p + n * off, n

    def hind_bind(self, sd):
        """The top goes with the croup's skin; below, the front half with the spine and the rear half with the thigh, so the net goes to
        and fro with the leg."""
        b = self.st.m.em_bones
        side = "Right" if sd > 0 else "Left"
        hip, shin, sp, sp1 = (b.index("tripo::" + n) for n in (f"1_{side}_Limb_0", f"1_{side}_Limb_1", "Spine_0", "Spine_1"))
        own = np.sign(self.st.m.pos[:, 0]) == sd
        skin = L.surface_bind(self.st, self.croup_skin & (own | (np.abs(self.st.m.pos[:, 0]) < 0.12)), 16)

        def f(pos):
            k = smooth(3.15, 2.45, pos[:, 1])
            w = np.zeros((len(pos), len(b)))
            leg = 0.18 + 0.82 * smooth(0.35, 1.45, pos[:, 2])
            low = 0.42 * smooth(2.55, 1.95, pos[:, 1]) * smooth(1.10, 1.65, pos[:, 2])  # (the hem's rear end lies on the back of the gaskin)
            w[:, hip], w[:, shin] = leg * (1 - low), leg * low
            w[:, sp1] = (1 - leg) * smooth(0.9, 0.3, pos[:, 2])
            w[:, sp] = 1 - w.sum(1)
            return skin(pos) * (1 - k)[:, None] + w * k[:, None]
        f.keep = self.croup_skin
        return f

    def swing(self, p, sd, more=0.30):
        """A tassel: its head goes with the net, its end `more` further with the thigh."""
        base = self.hind_bind(sd)(np.asarray(p, float)[None])
        hip = self.st.m.em_bones.index("tripo::1_%s_Limb_0" % ("Right" if sd > 0 else "Left"))
        end = base * (1 - more)
        end[:, hip] += more

        def f(pos):
            k = np.clip((p[1] - pos[:, 1]) / 0.5, 0, 1)[:, None]
            return base * (1 - k) + end * k
        return f

    def net(self):
        self.haunch()
        C, R, T = self.COLS, self.LEVELS, self.TOP
        lev = lambda i: T + (0.90 - T) * i / R  # noqa: E731
        b1 = VARIANT == "v1b"
        for sd in (-1, 1):
            m, bind = V(sd, 1, 1), self.hind_bind(sd)

            def at(v, c, off, m=m):
                p, n = self.on(v, c, off)
                return p * m, n * m
            nodes = [(i, j) for i in range(R + 1) for j in range(C + 1) if (i + j) % 2 == R % 2]
            if not b1:
                for i, j in nodes:
                    for e in (-1, 1):
                        if i < R and 0 <= j + e <= C:
                            q = np.linspace(0, 1, 3)
                            self.cord([at(lev(i + k), (j + e * k) / C, (0.022 if i + k > 0.6 else 0.006) + 0.010 * (1 - 4 * (k - .5) ** 2))[0] for k in q], 0.037, bind, "Siatka")
                for i, j in nodes:
                    if i == 0 or i == R:
                        continue
                    p, n = at(lev(i), j / C, 0.045)
                    if i == 2 or (i == 1 and j % 4 == 0 and 0 < j < C):
                        self.rosette(p, n, (0, 0.135, 0.190 if j < C - 1 else 0.165)[i], self.fixed(p, bind), "Rozety")
                    else:
                        self.bead(p, n, 0.066, self.fixed(p, bind), "Rozety")
                # its upper edge behind the yoke, from side to side over the root of the tail
                self.cord([at(v, c, 0.030)[0] for v, c in ((T, 0.50), (T, 0.625), (T, 0.75), (T, 0.875), (T, 1.0), (0.0, 1.0))], 0.037, bind, "Siatka")
                for c in (0.0, 1.0):  # its two free edges
                    self.cord([at(v, c, 0.024)[0] for v in np.linspace(T, 0.93, 6)], 0.034, bind, "Siatka")
            else:  # v1b: a fan of carved slats, two rows, laid like a swan's wing
                for row, (v0, v1, k, w) in enumerate(((0.55, 1.10, 9, 0.150), (0.22, 0.72, 8, 0.120))):
                    for j in range(k):
                        c = (j + 0.5) / k
                        q = np.linspace(0, 1, 5)
                        pn = [at(v0 + (v1 - v0) * a, c, 0.05 + 0.035 * row + 0.012 * (j % 2)) for a in q]
                        x = unit(np.cross(pn[2][1], pn[4][0] - pn[0][0]))
                        half = w * np.array([0.35, 0.80, 1.0, 0.85, 0.15])
                        self.slab([[p - x * h, p + n * 0.02, p + x * h] for (p, n), h in zip(pn, half)], np.array([n for _, n in pn])[:, None], 0.03,
                                  "ivory", "petalv", bind, "Rozety", dens=1.4)
            # the hem: a silk band in swags from knot to knot, a tassel under every knot
            ks = [j for j in range(C + 1) if j % 2 == 0]
            for a in ks[:-1]:
                q = np.linspace(0, 1, 6)
                rows = []
                for k in q:
                    dip = 0.085 * 4 * k * (1 - k)
                    c = (a + 2 * k) / C
                    lo, n = at(1.0 + dip, c, 0.030)
                    hi, _ = at(0.850 + dip, c, 0.030)
                    rows.append((lo, hi, n))
                for face, s in ((1, 0.0), (-1, 0.022)):  # (two faces, so that a low camera sees no hole)
                    if face < 0 and b1:
                        continue
                    g = np.array([[r[w] - r[2] * s for r in rows] for w in (0, 1)])
                    mid = g.reshape(-1, 3).mean(0) - rows[2][2] * face * 4
                    p = self.st.grid(self.nm("band"), g, "satin", "band", bind, "Siatka", uv="norm", inside=mid, share="band", dens=1.3 if face > 0 else 1.0)
                    p.tube_path = dense(g.mean(0) - np.array([r[2] for r in rows]) * face * 0.06)  # (round the last bend one middle is not enough)
                    p.turned = np.ones(12, bool)
                if a >= 4 and not b1:  # a lining the colour of the shaded coat: in the gallop the sky showed between the thighs here
                    g = np.array([[at(v, (a + 2 * k) / C, 0.010)[0] for k in np.linspace(0, 1, 4)] for v in (0.93, 0.70)])
                    p = self.st.grid(self.nm("lining"), g, "satin", "lining", bind, "Siatka", uv="norm", inside=g.reshape(-1, 3).mean(0) - at(0.8, (a + 1) / C, 0)[1] * 4,
                                     share="lining", dens=0.3)
                    p.turned = np.ones(8, bool)
            r = np.random.default_rng(7 + sd)
            for j in range(C + 1):
                big = j % 2 == 0
                c = np.clip(j / C, 0.015, 0.985)
                p, n = at(1.005 if big else 1.085, c, 0.035)
                if big:
                    self.bead(*at(0.930, c, 0.050), 0.060, self.fixed(p, bind), "Rozety", "nail", "nail")
                d = V(0, -1, 0) + n * (0.10 + 0.30 * float(smooth(0.60, 0.85, c))) + r.uniform(-0.05, 0.05, 3)
                self.tassel(p, d, n, (0.62 if big else 0.40) * r.uniform(0.94, 1.06), 0.095 if big else 0.068, self.swing(p, sd), "Chwosty", m=5 if big else 4)
        self.yoke_cloth()

    def fixed(self, p, bind):
        w = bind(np.asarray(p, float)[None])
        return lambda pos: np.repeat(w, len(pos), 0)

    def yoke_cloth(self):
        """The narrow silk that the net hangs from, along the spine: scalloped sides, a great carved rose in its middle."""
        vs = np.linspace(0.02, 0.66, 9)
        ts = np.linspace(-1, 1, 9)
        half = 0.40 - 0.10 * vs + 0.035 * np.cos(np.arange(9) * math.pi)
        P0, N = self.cr(vs[:, None], ts[None] * half[:, None], 0.050 - 0.022 * smooth(0.45, 0.66, vs)[:, None])
        self.st.plate("yoke", P0, "satin", "yoke", self.b_croup, "Siatka", N, thick=0.045, sides="tlr", uv="norm", dens=1.2)
        p, n = self.cr(0.42, 0.0, 0.075)
        self.rosette(p, n, 0.29, self.rigid(p, self.croup_skin), "Rozety", "rosette5", m=16, tall=0.55)
        for sd in (-1, 1):
            for v in (0.20, 0.62):
                p, n = self.cr(v, 0.20 * sd, 0.075)
                self.rosette(p, n, 0.085, self.rigid(p, self.croup_skin), "Rozety", m=8)

    # ------------------------------------------------------------------------------------------------ the swans
    def swans(self):
        """Two ivory swans stand on the saddle's back board, breast to breast; their necks bend into a heart, open in the middle. Low:
        the capes lie over them."""
        b = self.b_saddle
        lean, TILT = math.tan(math.radians(self.CANTLE[2])), 0.70  # above the board the necks (hardly the wings) bow forward, towards the rider and the light

        def C(x, y, o=0.0):
            c = math.sqrt(max(1 - (x / 0.72) ** 2, 0.02))
            y = 3.90 + (y - 3.90) * 0.76  # (higher or further back, they come out through the shortest cloak in the gallop)
            return V(x, y, 0.025 + 0.26 * c + (y - 3.62) * lean - TILT * (1 - 0.8 * smooth(0.27, 0.42, x)) * max(y - 4.13, 0) + o)
        N = lambda x: unit(V(x * 0.55, TILT * 0.6 * (1 - 0.8 * smooth(0.27, 0.42, x)) - lean, 1.0))  # noqa: E731
        for sd in (-1, 1):
            def pt(x, y, o=0.0, sd=sd):
                return C(x, y, o) * [sd, 1, 1]

            def nr(x, sd=sd):
                return N(x) * [sd, 1, 1]
            # wing: five long slats, rising and spreading outward, the lowest over the shoulder of the board
            for i, (tx, ty, w, bend) in enumerate(((0.39, 4.60, 0.076, 0.05), (0.51, 4.54, 0.078, 0.05), (0.61, 4.42, 0.079, 0.04), (0.675, 4.26, 0.076, 0.03),
                                                   (0.685, 4.07, 0.068, 0.02))):
                rx, ry = 0.30 + 0.022 * i, 4.00 - 0.034 * i
                q = np.array([0, 0.45, 0.84, 1.0])
                d = unit(np.array([tx - rx, ty - ry]))
                x = np.array([d[1], -d[0]])
                rows = []
                for k, h in zip(q, (0.55, 0.98, 0.90, 0.12)):
                    c = np.array([rx, ry]) * (1 - k) + np.array([tx, ty]) * k - x * bend * 4 * k * (1 - k)
                    o = 0.015 + 0.012 * i + 0.025 * k ** 2
                    rows.append([pt(*(c - x * w * h), o - 0.012), pt(*c, o + 0.012), pt(*(c + x * w * h), o - 0.012)])
                self.slab(np.array(rows)[:, ::sd], nr(tx * 0.7), 0.040, "ivory", "quill%d" % (i % 3), b, "Labedzie", dens=1.6)
            # body: a low boat along the board
            path = [(0.050, 3.960, 0.060), (0.13, 3.935, 0.115), (0.26, 3.915, 0.135), (0.41, 3.910, 0.112), (0.60, 3.955, 0.025)]
            rows = [[pt(x + 0 * a, y + r * math.sin(a), 0.030 + 0.55 * r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for x, y, r in path]
            g = self.st.grid(self.nm("swan"), np.array(rows), "ivory", "plumage", b, "Labedzie", closed=True, uv="norm", share="swan", dens=1.4, caps=(pt(0.045, 3.955, 0.03), None))
            g.tube_path = dense([pt(x, y, 0.03) for x, y, _ in path])
            g.soft = True
            # neck: half a heart, the head bowed at its top
            q = np.array([(0.085, 3.975), (0.165, 4.055), (0.250, 4.165), (0.288, 4.285), (0.262, 4.400), (0.185, 4.468), (0.112, 4.462), (0.070, 4.400)])
            rad = np.array([0.082, 0.066, 0.053, 0.047, 0.044, 0.044, 0.052, 0.042])
            c = np.array([pt(x, y, 0.045) for x, y in q])
            t = unit(np.gradient(c, axis=0))
            f = nr(0.15)
            w = unit(np.cross(t, f))
            rows = np.array([[c[i] + (w[i] * math.cos(a) + f * math.sin(a)) * rad[i] for a in np.linspace(0, 2 * math.pi, 7)[:-1]] for i in range(len(c))])
            g = self.st.grid(self.nm("neck"), rows, "ivory", "swanneck", b, "Labedzie", closed=True, uv="norm", share="swanneck", dens=1.6)
            g.tube_path = dense(c)
            g.soft = True
            # bill
            c = np.array([pt(0.074, 4.408, 0.045), pt(0.052, 4.360, 0.045), pt(0.030, 4.290, 0.045)])
            rows = np.array([[c[i] + (w[-1] * math.cos(a) + f * math.sin(a)) * k for a in np.linspace(0, 2 * math.pi, 6)[:-1]] for i, k in enumerate((0.043, 0.030, 0.012))])
            g = self.st.grid(self.nm("bill"), rows, "ivory", "bill", b, "Labedzie", closed=True, uv="norm", share="bill", dens=2.0, caps=(None, c[-1] - V(0, 0.012, 0)))
            g.tube_path = dense(c)

    # ------------------------------------------------------------------------------------------------ the flank cloth
    def bag(self, sd, bind):
        """On the cloth over the old stirrup: a carved rose with three tassels under it."""
        x = float(self.out(-1.215))
        p = V(x + 0.03, 2.50, -1.215) * [sd, 1, 1]
        keep = self.fixed(p, bind)
        self.rosette(p, V(sd, 0, 0), 0.165, keep, "Ozdoby", "rosette5", m=16)
        for dz, ln in ((-0.10, 0.30), (0.0, 0.40), (0.10, 0.30)):
            self.tassel(p + V(0.012 * sd, -0.12 + 0.3 * abs(dz), dz), V(0.05 * sd, -1, dz * 0.8), V(sd, 0, 0), ln, 0.055, keep, "Ozdoby", m=4)

    def tassels(self, name, path, nrm, bind, part, step, ln=0.17, seed=0, out=None):
        """The hem of the flank cloth: round lobes of silk edged with gold."""
        path, nrm = np.asarray(path), np.asarray(nrm)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        k = max(2, int(round(s[-1] / 0.235)))
        w = s[-1] / k
        at = lambda x, A: np.array([np.interp(x, s, A[:, j]) for j in range(3)])  # noqa: E731
        for i in range(k):
            x = (i + 0.5) * w
            n = unit(at(x, nrm))
            t = unit(at(x + w * 0.45, path) - at(x - w * 0.45, path))
            d = np.cross(t, n)
            d = d * np.sign(-d[1])
            rows = [[at(x + w * 0.52 * u, path) * [1, 1, 1] + n * 0.008 + d * h * (1 - (0.0 if v else 0.0)) for u in us]
                    for v, (h, us) in enumerate(((0.150, (-0.34, 0, 0.34)), (0.095, (-0.86, 0, 0.86)), (-0.03, (-1, 0, 1))))]
            b = self.fixed(at(x, path), bind)
            p = self.st.grid(f"{name}{i}", np.array(rows), "satin", "lace", b, part, uv="norm", inside=at(x, path) - n * 3, share="lace", dens=2.0)
            p.turned, p.soft = np.ones(9, bool), True

    # ------------------------------------------------------------------------------------------------ the front
    def front(self):
        """A breast collar of silk with carved roses, two strings of pearls and tassels under it; a brow band with pearl drops, a carved rose on
        the forehead, a small ivory comb between the ears."""
        st = self.st
        a = np.linspace(-64, 64, 14)
        line = lambda q: 2.98 + 0.78 * (np.abs(q) / 80) ** 1.5  # noqa: E731
        rows, nn = zip(*[self.ch(line(a) + d, a, o) for d, o in ((-0.105, 0.055), (0, 0.085), (0.105, 0.055))])
        st.plate("collar", np.array(rows), "satin", "collar", self.b_chest, "Napiersnik", np.array(nn), thick=0.05, dens=1.3)
        for q, r in ((-48, 0.095), (-25, 0.115), (0, 0.175), (25, 0.115), (48, 0.095)):
            p, n = self.ch(line(q), q, 0.095)
            self.rosette(p, n, r, self.rigid(p, self.chest_skin), "Napiersnik", "rosette5" if q == 0 else "rosette", m=16 if q == 0 else 12)
        for q0, q1 in ((-46, -25), (-25, 0), (0, 25), (25, 46)):  # pearls in swags
            k = np.linspace(0, 1, 5)
            q = q0 + (q1 - q0) * k
            pts = [self.ch(line(x) - 0.09 - 0.17 * 4 * u * (1 - u), x, 0.075)[0] for x, u in zip(q, k)]
            self.cord(pts, 0.032, self.b_chest, "Napiersnik", sides=4, style="pearls", slot="pearl", dens=1.5)
        for q, ln in ((-25, 0.36), (0, 0.46), (25, 0.36)):
            p, n = self.ch(line(q) - 0.10 - (0.06 if q == 0 else 0), q, 0.10)
            self.tassel(p, V(0, -1, 0) + n * 0.08, n, ln, 0.066, self.rigid(p, self.chest_skin), "Ozdoby")
        b = self.b_head
        ts = np.linspace(-0.86, 0.86, 11)
        rows, nn = zip(*[self.fc(s, ts, o) for s, o in ((0.81, 0.045), (0.87, 0.055), (0.93, 0.045))])
        st.plate("brow", np.array(rows), "satin", "collar", b, "Naczolek", np.array(nn), thick=0.035, dens=1.2)
        for t in np.linspace(-0.62, 0.62, 7):  # pear-shaped pearls that hang on the forehead
            if abs(t) < 0.05:
                continue
            p, n = self.fc(0.815, t, 0.075)
            self.drop(p, 0.034, b, "Naczolek")
        p, n = self.fc(0.80, 0.0, 0.065)
        self.rosette(p, n, 0.115, b, "Naczolek")
        p, n = self.fc(0.735, 0.0, 0.085)
        self.drop(p, 0.048, b, "Naczolek")
        for t in (-0.84, 0.84):
            p, n = self.fc(0.87, t, 0.055)
            self.rosette(p, n, 0.085, b, "Naczolek", m=10)
        # the comb: five little slats behind the brow band
        p, _ = self.fc(0.97, 0.0, 0.03)
        for i, x in enumerate((-2, 2, -1, 1, 0)):
            g = x * 0.40
            d, w = V(math.sin(g), math.cos(g), 0.32), V(math.cos(g), -math.sin(g), 0)
            ln = 0.27 - 0.03 * abs(x)
            o = p + V(x * 0.026, 0, 0.010 * abs(x))
            self.slab([[o + d * ln * k - w * h, o + d * ln * k + V(0, 0, -0.012), o + d * ln * k + w * h] for k, h in ((0, 0.024), (0.62, 0.050), (1.0, 0.012))],
                      V(0, 0.3, -1), 0.026, "ivory", "quill%d" % (i % 3), b, "Naczolek", dens=1.3)

    # ------------------------------------------------------------------------------------------------ small things
    def on_mane(self):
        m = self.st.m
        mane = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, self.mane | self.neck_skin).tolist())
        a, b = V(0, 3.62, -1.18), V(0, 5.02, -2.18)

        def on(s, ang, off):
            o = a + (b - a) * s
            d = self.neck_up * math.cos(ang) + V(1, 0, 0) * math.sin(ang)
            hit = mane.ray_cast(L.Vector((o + d * 2).tolist()), L.Vector((-d).tolist()), 2)
            q = np.array(hit[0]) if hit[0] else o + d * 0.4
            return q + d * off, d
        return on

    def mane_dress(self):
        """A string of pearls wound through the mane on both sides, a white rose tied into it."""
        on, hold = self.on_mane(), self.neck_skin | self.mane
        near = L.surface_bind(self.st, hold, 8)
        for sd in (-1, 1):
            k = np.linspace(0, 1, 9)
            pts, nn = zip(*[on(0.47 + 0.47 * u, math.radians(38 + 13 * math.sin(u * 3 * math.pi)) * sd, 0.045) for u in k])
            pts = np.array(pts)
            pts[1:-1] = pts[1:-1] * 0.5 + (pts[2:] + pts[:-2]) * 0.25 + np.array(nn)[1:-1] * 0.02
            self.cord(pts, 0.030, near, "Ozdoby", sides=4, style="pearls", slot="pearl", dens=1.5)
            p, d = on(0.72, math.radians(50) * sd, 0.05)
            self.rose(p, d, 0.140, self.rigid(p, hold), "Roze", up=unit(V(0, 1, 0.6)))

    def tail_sleeve(self):
        """The tail in a silk sleeve under a gold net, white roses at its root, two long tassels at its foot."""
        st, m = self.st, self.st.m
        tail = m.vgroup == "tail"
        tb = L.surface_bind(st, tail, 14)
        ys = np.linspace(2.98, 2.12, 5)
        rows, mids = [], []
        for y in ys:
            q = m.pos[tail & (np.abs(m.pos[:, 1] - y) < 0.20) & (m.pos[:, 1] < 3.0)]
            lo, hi = q.min(0), q.max(0)
            mids.append(((lo + hi) / 2, (hi - lo) / 2))
        for i, y in enumerate(ys):
            c, r = mids[i]
            k = (0.95, 1.04, 1.02, 1.02, 0.93)[i]
            rows.append([V(c[0] + math.cos(t) * (r[0] + 0.035) * k, y - 0.10 * math.sin(t) * 0.5, c[2] + math.sin(t) * (r[2] + 0.035) * k)
                         for t in np.linspace(0, 2 * math.pi, 11)[:-1]])
        rows, mids = rows[::-1], mids[::-1]
        g = st.grid("sleeve_tail", np.array(rows), "satin", "sleeve", tb, "Ogon", closed=True, uv="norm", dens=1.3)
        g.tube_path = [L.vec(V(c[0], y, c[2])) for (c, _), y in zip(mids, ys[::-1])]
        g.turned = np.ones(5 * 10, bool)
        top = np.array(rows[-1])
        back = top[np.argmax(top[:, 2])]
        for x, y, r in ((0.0, 0.03, 0.165), (-0.19, 0.0, 0.125), (0.19, 0.0, 0.125)):
            p = V(x, back[1] + y - 0.02, back[2] + 0.03 - 0.9 * abs(x) ** 1.4)
            self.rose(p, V(x * 1.6, 0.42, 1), r, L.point_bind(st, p, tail, 12), "Roze", leaves=2 if x else 0)
        low = np.array(rows[0])
        for t, ln in ((1, 0.46), (2.5, 0.56), (4, 0.46)):
            p = (low[int(t)] + low[int(t + 0.5)]) / 2 + V(0, 0.04, 0.03)
            self.tassel(p, V((t - 2.5) * -0.10, -1, 0.10), V(0, 0, 1), ln, 0.066, L.point_bind(st, p, tail, 12), "Ogon")

    def horn(self):
        """On the right, behind the saddle: a small ivory hunting horn on a gold cord."""
        p, n = self.cr(0.21, 0.72, 0.135)
        bb = self.rigid(p, self.croup_skin)
        f = unit(V(0, 0, 1) - n * n[2])
        u = np.cross(n, f)
        u = u * np.sign(u[1])
        a = np.linspace(0, 1, 9)
        c = np.array([p + f * (-0.27 + 0.56 * k) + u * (0.10 - 0.62 * k * (1 - k) + 0.10 * k) for k in a])
        r = np.interp(a, (0, 0.08, 0.12, 0.6, 0.92, 1), (0.030, 0.036, 0.026, 0.055, 0.082, 0.098))
        g = self.st.grid(self.nm("horn"), np.array([[c[i] + (np.cross(unit(np.gradient(c, axis=0))[i], n) * math.cos(t) + n * math.sin(t)) * r[i]
                                                     for t in np.linspace(0, 2 * math.pi, 8)[:-1]] for i in range(9)]), "ivory", "horn", bb, "Sprzet", closed=True,
                         uv="norm", dens=1.7, caps=(c[0] - f * 0.02, None))
        g.tube_path = dense(c)
        t = unit(c[-1] - c[-2])
        e, o = np.cross(t, n), np.linspace(0, 2 * math.pi, 9)[:-1]
        mouth = [[c[-1] + t * h + (e * math.cos(a) + n * math.sin(a)) * k for a in o] for h, k in ((-0.005, 0.100), (0.012, 0.088), (-0.05, 0.060))]
        self.st.grid(self.nm("mouth"), np.array(mouth), "ivory", "mouth", bb, "Sprzet", closed=True, uv="norm", inside=c[-1] - t * 0.6, caps=(None, c[-1] - t * 0.07))
        q = p + u * 0.36 - f * 0.05 - n * 0.05
        self.cord([c[2] + n * 0.02, (c[2] + q) / 2 + n * 0.02, q, (c[6] + q) / 2 + n * 0.03, c[6] + n * 0.02], 0.022, bb, "Sprzet", sides=4)
        self.tassel(c[4] - u * 0.03 + n * 0.05, -u + n * 0.1, n, 0.30, 0.048, bb, "Sprzet", m=4)

    def purse(self):
        """On the left: an alms purse of wine velvet."""
        p, n = self.cr(0.20, -0.74, 0.085)
        bb = self.rigid(p, self.croup_skin)
        u = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(u, n)
        rows = [[p + u * y + x * k * w + n * (0.075 * (1 - k * k) * g) for k in (-1, -0.5, 0, 0.5, 1)]
                for y, w, g in ((-0.22, 0.10, 0.5), (-0.13, 0.170, 1.2), (0.0, 0.165, 1.2), (0.09, 0.115, 0.8), (0.15, 0.14, 0.6))]
        self.st.plate("purse", np.array(rows), "petal", "purse", bb, "Sprzet", n, thick=0.07, uv="norm", dens=1.4)
        for k in (-0.10, 0.0, 0.10):
            self.tassel(p + u * (-0.21 + 0.3 * abs(k)) + x * k + n * 0.03, -u + x * k, n, 0.20, 0.040, bb, "Sprzet", m=4)

    def signature(self):
        import lux_board as B
        self.frames = B.poses(self, tempfile.mkdtemp())
        self.net()
        self.swans()
        self.front()
        self.mane_dress()
        self.tail_sleeve()
        self.horn()
        self.purse()

    def build(self):
        self.signature()
        self.saddle()
        for p in self.st.pieces:
            if p.name in ("seat", "cantle_in", "pommel_in"):
                p.slot = "felt"  # velvet: no shine
        return self.st


CLOSE = [("siatka ze zlotych sznurow i rozety", 172, 26, (0, 2.9, 1.2), 3.4),
         ("labedzie na tylnym leku", 180, 22, (0, 4.15, 0.4), 1.9),
         ("polowanie na tybince", 88, 8, (0.8, 3.15, -0.45), 2.2),
         ("rog z kosci sloniowej", 112, 14, (0.8, 3.2, 0.65), 1.7),
         ("roze i rekaw na ogonie", 165, 16, (0, 2.6, 2.2), 2.0),
         ("aksamitna sakiewka", 246, 14, (-0.8, 3.1, 0.6), 1.7),
         ("naczolek i perly", 28, 8, (0, 4.95, -2.6), 2.0),
         ("roza w grzywie", 70, 16, (0.2, 4.5, -1.7), 2.0),
         ("napiersnik", 14, 8, (0, 3.0, -2.0), 2.4),
         ("strzemie i czaprak", 66, 12, (0.9, 2.65, -1.1), 2.6)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Sprzet", "Rozety", "Chwosty"), close=CLOSE)

if __name__ == "__main__":
    import lux_board as B
    B.NOT_WORN = (*B.NOT_WORN, "Rozety", "Chwosty", "Labedzie", "Roze", "Ozdoby", "Sprzet", "Ogon")
    _aim = B.W.aim

    def aim(cam, target, yaw, pitch, **kw):
        """The wardrobe icon (512 px) shows this set from behind: its signature is there."""
        if B.bpy.context.scene.render.resolution_x == 512:
            target, yaw, pitch, kw = (0, 2.80, -0.25), 132, 24, dict(ortho=6.8)
        return _aim(cam, target, yaw, pitch, **kw)
    B.W.aim = aim
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    run(Palfrey, styles, "gear_mountskin_ivory", "Kosc sloniowa", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../art/mounts/gear/gear_mountskin_ivory.glb"), "v3", **CFG)
