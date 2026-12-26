"""Head B's painter: RGBA overlays (numpy + PIL). In Roblox a MeshPart's texture lies over the part's Color where it
is opaque, so the skin, the eye and the hair colours stay the player's choice: everything here is semi-transparent
paint over them (a warm dark for shade, a soft red for blood under the skin, lashes, lips).

    face_texture(sculpt, look) -> 1024 RGBA (planar front, rzezba.FACE_HALF; the bottom left corner is the ears')
    eye_texture(look) -> 256 RGBA: white, rim, streaks, pupil, catchlight; the iris itself see-through (the eye colour)
"""

import math

import numpy as np
from PIL import Image, ImageFilter

import rzezba as rz

SIZE = 1024
SHADE = (74, 38, 30)  # warm shadow, works on fair and dark skins alike
BLUSH = (196, 84, 70)
LIP = (150, 62, 58)
INK = (30, 19, 15)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Paint:
    def __init__(self, size=SIZE, half=rz.FACE_HALF):
        self.n = size
        u = (np.arange(size) + 0.5) / size
        self.X = np.broadcast_to((0.5 - u)[None, :] * 2 * half, (size, size))
        self.Z = np.broadcast_to((0.5 - u)[:, None] * 2 * half, (size, size))
        self.px = 2 * half / size
        self.rgb = np.zeros((size, size, 3))  # premultiplied
        self.a = np.zeros((size, size))

    def lay(self, mask, rgb, k=1.0):
        m = np.clip(mask * k, 0, 1)
        self.rgb = self.rgb * (1 - m[..., None]) + np.array(rgb)[None, None] / 255 * m[..., None]
        self.a = self.a * (1 - m) + m

    def blob(self, x, z, rx, rz_, hard=0.0):
        d = np.sqrt(((self.X - x) / rx) ** 2 + ((self.Z - z) / rz_) ** 2)
        return 1 - ss(hard, 1.0, d)

    def stroke(self, pts, widths, soft=1.3):
        """Anti-aliased polyline with a width per point (studs)."""
        pts = np.asarray(pts, float)
        w = np.asarray(widths, float) if np.ndim(widths) else np.full(len(pts), float(widths))
        out = np.zeros_like(self.a)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            pad = max(w[i], w[i + 1]) + 4 * self.px * soft
            lo, hi = np.minimum(a, b) - pad, np.maximum(a, b) + pad
            h = self.n * self.px / 2
            c0, c1 = int((h - hi[0]) / self.px), int((h - lo[0]) / self.px) + 1
            r0, r1 = int((h - hi[1]) / self.px), int((h - lo[1]) / self.px) + 1
            sl = (slice(max(r0, 0), max(r1, 0)), slice(max(c0, 0), max(c1, 0)))
            x, z = self.X[sl], self.Z[sl]
            ab = b - a
            t = np.clip(((x - a[0]) * ab[0] + (z - a[1]) * ab[1]) / max(ab @ ab, 1e-12), 0, 1)
            d = np.hypot(x - a[0] - t * ab[0], z - a[1] - t * ab[1]) - (w[i] + (w[i + 1] - w[i]) * t) / 2
            out[sl] = np.maximum(out[sl], 1 - ss(-self.px * soft, self.px * soft, d))
        return out

    def blur(self, m, r):
        im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
        return np.asarray(im.filter(ImageFilter.GaussianBlur(r / self.px)), float) / 255

    def image(self, bleed=INK):
        a = np.maximum(self.a, 1e-6)[..., None]
        rgb = np.where(self.a[..., None] > 1e-3, self.rgb / a, np.array(SHADE) / 255)
        return Image.fromarray((np.dstack([rgb, self.a]) * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA")


def face_texture(s, look=None, size=SIZE):
    """look: blush, lips (colour), lip_k, lash, liner, bags, folds, crow, forehead, freckles, stubble, scar, warm;
    nose_ink (the nose's shade), bow (0..1: full lips with a cupid's bow), lashes (how many single upper lashes an eye),
    lid (a warm shade on the lid), form_k (how strong the painted hollows are, 0.5 = none under the cheeks),
    fold_line (the drawn line in the fold beside the mouth; 0 = only its soft hollow) contour (shade under the cheekbone), line_k (the line between the lips)"""
    k = {"blush": 0.16, "lips": LIP, "lip_k": 0.42, "lash": 1.0, "liner": 0.0, "bags": 0.0, "folds": 0.0, "crow": 0.0,
         "forehead": 0.0, "freckles": 0.0, "stubble": 0.0, "scar": None, "scar2": None, "smile": 0.004, "seed": 1,
         # the women's (twarze.FACES_K); the defaults change nothing
         "nose_ink": 1.0, "bow": 0.0, "lashes": 0, "lid": 0.0, "contour": 0.0, "line_k": 1.0,
         "form_k": 1.0, "fold_line": 1.0}
    k.update(look or {})
    p = Paint(size)
    X, Z = p.X, p.Z
    A = np.abs(X)
    f = s.s
    ex, ez = s.eye_centre(1)
    nz = rz.NOSE_Z - f.nose_len
    mz = rz.MOUTH_Z + f.mouth_dz
    # form shade painted in (the outfits' look: dark in the hollows, warm on what stands out)
    p.lay(p.blob(0, -0.60, 0.62, 0.17), SHADE, 0.40)  # under the jaw, the neck
    p.lay(ss(0.36, 0.53, A) * ss(-0.55, -0.1, Z) * ss(0.60, 0.2, Z), SHADE, 0.14 * k["form_k"])  # the head's sides
    for sd in (1, -1):
        p.lay(p.blob(sd * (ex - 0.015), ez + 0.045, 0.165, 0.105), SHADE, 0.20 * k["form_k"])  # sockets
        p.lay(p.blob(sd * 0.080, ez + 0.02, 0.045, 0.085), SHADE, 0.12 * k["form_k"])  # beside the bridge
        p.lay(p.blob(sd * 0.325, -0.245 , 0.13, 0.12), SHADE, (0.10 - 0.8 * min(f.cheek_full, 0)) * (2 * k["form_k"] - 1))
        p.lay(p.blob(sd * 0.290, -0.120, 0.135, 0.085), BLUSH, k["blush"])
        p.lay(p.blob(sd * (0.060 + f.nose_w) * f.nose_k, nz - 0.012, 0.030, 0.034), SHADE, 0.30 * k["nose_ink"])
        p.lay(p.blob(sd * (0.026 + 0.5 * f.nose_w), nz - 0.034, 0.017 * f.nose_k, 0.010 * f.nose_k, 0.2), INK, 0.62 * k["nose_ink"])  # nostrils
    if k["contour"] > 0:
        for sd in (1, -1):
            c = np.array([(0.400, -0.125), (0.330, -0.175), (0.255, -0.222), (0.205, -0.245)]) * [sd, 1]
            p.lay(p.blur(p.stroke(c, [0.050, 0.060, 0.045, 0.010]), 0.020), SHADE, 0.34 * k["contour"])
            p.lay(p.blob(sd * 0.265, -0.088, 0.085, 0.028), (255, 226, 200), 0.10 * k["contour"])
    p.lay(p.blob(0, nz + 0.010, 0.060, 0.045), BLUSH, k["blush"] * 1.1)
    p.lay(p.blob(0, nz - 0.055, 0.070, 0.028), SHADE, 0.32 * k["nose_ink"])  # under the nose
    p.lay(p.blob(0, mz - 0.080, 0.085, 0.026), SHADE, 0.34)  # under the lip
    p.lay(p.blob(0, -0.47 - f.chin_z, 0.10, 0.05), BLUSH, k["blush"] * 0.5)
    if k["stubble"] > 0:
        rng = np.random.default_rng(3)
        area = ss(-0.10, -0.24, Z + 0.10 * ss(0.1, 0.3, A) - 0.26 * ss(0.30, 0.44, A)) * ss(-0.62, -0.50, Z)
        area *= 1 - p.blob(0, mz, 0.12, 0.050, 0.5)
        area *= ss(0.50, 0.42, A)  # the sides: the planar texture stretches there
        noise = rng.random(X.shape)
        p.lay(p.blur(area, 0.012), (58, 48, 46), 0.30 * k["stubble"])
        p.lay(area * (noise > 0.90), (40, 30, 28), 0.42 * k["stubble"])
    # lips
    w = 0.105 + f.mouth_w
    t = np.linspace(-1, 1, 25)
    corner = k["smile"]
    line = np.stack([t * w, mz - 0.002 + corner * (np.abs(t) ** 2.2) * 3 - 0.003 * np.cos(t * math.pi * 2)], -1)
    u = np.clip(X / w, -1, 1)
    mid = mz + corner * (np.abs(u) ** 2.2) * 3
    env = np.clip(1 - np.abs(u) ** 1.7, 0, 1)
    top = mid + (0.036 + 0.9 * f.lips) * env * (1 - 0.22 * np.exp(-(X / 0.022) ** 2))
    bot = mid - (0.046 + 1.2 * f.lips) * env ** 0.85
    inside = (np.abs(X) < w)
    if k["bow"] > 0:  # two soft peaks beside the middle, a round lower lip, corners that run out thin
        q = np.abs(u)
        peaks = np.interp(q, np.linspace(0, 1, 11), (0.80, 0.90, 1.0, 0.97, 0.87, 0.74, 0.59, 0.43, 0.27, 0.12, 0.0))
        low = np.clip(1 - q ** 2.1, 0, 1) ** 1.15
        top = top * (1 - k["bow"]) + (mid + (0.036 + 0.9 * f.lips) * peaks) * k["bow"]
        bot = bot * (1 - k["bow"]) + (mid - (0.046 + 1.2 * f.lips) * low) * k["bow"]
    upm = ss(-0.004, 0.004, top - Z) * ss(-0.002, 0.002, Z - mid) * inside
    lom = ss(-0.006, 0.006, Z - bot) * ss(-0.002, 0.002, mid - Z) * inside
    p.lay(p.blur(upm, 0.003), tuple(int(c * 0.86) for c in k["lips"]), k["lip_k"] * 1.15)
    p.lay(p.blur(lom, 0.004), k["lips"], k["lip_k"])
    p.lay(p.blob(0.012, mz - 0.026, 0.045, 0.010), (255, 226, 214), 0.20 * k["lip_k"] / 0.42)
    p.lay(p.stroke(line, 0.0035 + 0.0065 * np.sqrt(np.clip(1 - t ** 2, 0, 1))), (62, 24, 24), 0.88 * k["line_k"])
    # eyes: the lash line, the crease, the lower lid
    for sd in (1, -1):
        tt = np.linspace(-0.02, 1.0, 26)
        x, up, lo = s.lids(np.clip(tt, 0, 1), sd)
        x = x + sd * (tt - np.clip(tt, 0, 1)) * f.eye_w
        lashw = (0.007 + 0.013 * ss(0.05, 0.75, tt)) * (0.75 + 0.35 * k["lash"])
        up2 = np.stack([x, up + 0.003], -1)
        p.lay(p.blur(p.stroke(up2 + [0, 0.018], 0.040), 0.010), SHADE, 0.36)
        p.lay(p.stroke(up2, lashw), INK, 0.96)
        if k["lash"] > 0.3:  # the outer corner's flick
            o = up2[-1]
            fl = 0.026 * k["lash"]
            p.lay(p.stroke([up2[-4], o + [sd * 0.004, 0.002], o + [sd * fl, fl * 0.62]],
                           [lashw[-1], lashw[-1] * 0.9, 0.001]), INK, 0.95)
        if k["lid"] > 0:
            p.lay(p.blur(p.stroke(up2[4:] + [0, 0.016], 0.030), 0.008), (112, 58, 44), 0.55 * k["lid"])
        for q in range(k["lashes"]):  # single lashes on the outer half, longer and leaning out towards the corner
            q = 0.62 + 0.36 * q / max(k["lashes"] - 1, 1)
            o = np.array([np.interp(q, tt, up2[:, 0]), np.interp(q, tt, up2[:, 1]) + 0.005])
            le, lean = 0.012 + 0.040 * (q - 0.55), 0.55 + 1.6 * (q - 0.62)
            e = o + [sd * le * math.sin(lean), le * math.cos(lean)]
            p.lay(p.stroke([o, (o + e) / 2 + [sd * 0.002, -0.002], e], [0.0085, 0.0070, 0.0012]), INK, 0.94)
        cr = np.stack([x[2:], up[2:] + 0.030 + 0.006 * np.sin(np.linspace(0, math.pi, 24))], -1)
        p.lay(p.stroke(cr, 0.002 + 0.0045 * np.sin(np.linspace(0.1, math.pi, 24))), SHADE, 0.62)
        lo2 = np.stack([x, lo - 0.002], -1)
        p.lay(p.stroke(lo2[8:], 0.0045), SHADE, 0.75)
        p.lay(p.blob(x[1] + sd * 0.002, up[1], 0.012, 0.010), BLUSH, 0.45)
        if k["liner"] > 0:
            p.lay(p.blur(p.stroke(lo2, 0.012), 0.004), INK, 0.7 * k["liner"])
            p.lay(p.blur(p.stroke(up2 + [0, 0.014], 0.034), 0.008), INK, 0.55 * k["liner"])
        if k["bags"] > 0:
            b = np.stack([x[3:-2], lo[3:-2] - 0.030 - 0.010 * np.sin(np.linspace(0, math.pi, 21))], -1)
            p.lay(p.blob(sd * ex, ez - 0.075, 0.11, 0.036), (92, 52, 66), 0.30 * k["bags"])
            p.lay(p.stroke(b, 0.004), SHADE, 0.55 * k["bags"])
        if k["crow"] > 0:
            ox, oz = sd * (ex + f.eye_w / 2 + 0.022), ez + 0.005
            for q, (dz0, dz1) in enumerate(((0.022, 0.040), (0.0, -0.002), (-0.020, -0.042))):
                p.lay(p.stroke([(ox, oz + dz0), (ox + sd * 0.045, oz + dz1)], [0.0050, 0.001]), SHADE, 0.34 * k["crow"])
        if k["folds"] > 0:
            q = np.linspace(0, 1, 12)
            fx = sd * (0.076 + f.nose_w + 0.074 * np.sin(q * 1.9) ** 0.9)
            fz = nz + 0.010 - (0.155) * q
            p.lay(p.blur(p.stroke(np.stack([fx + sd * 0.006, fz], -1), 0.020), 0.007), SHADE, 0.34 * k["folds"])
            p.lay(p.stroke(np.stack([fx, fz], -1), 0.001 + 0.005 * np.sin(q * math.pi)), SHADE, 0.72 * k["folds"] * k["fold_line"])
    if k["forehead"] > 0:
        for i, z in enumerate((0.300, 0.362)):
            q = np.linspace(-1, 1, 16)
            p.lay(p.blur(p.stroke(np.stack([q * (0.20 - 0.04 * i), z + 0.012 * np.cos(q * 1.6)], -1),
                                  0.002 + 0.010 * np.cos(q * math.pi / 2)), 0.004), SHADE, 0.40 * k["forehead"])
        for sd in (1, -1):
            p.lay(p.stroke([(sd * 0.026, 0.150), (sd * 0.032, 0.205)], [0.002, 0.005]), SHADE, 0.25 * k["forehead"])
    if k["freckles"] > 0:
        rng = np.random.default_rng(k["seed"])
        for _ in range(105):
            x = rng.choice((-1, 1)) * abs(rng.normal(0.165, 0.085))
            z = -0.085 + rng.normal(0, 0.036) - 0.10 * (abs(x) - 0.15) ** 2
            if abs(x) > 0.36 or (abs(x) < 0.05 and (z > -0.06 or rng.random() < 0.5)):  # the far cheek's paint stretches round the side
                continue
            r = rng.uniform(0.0035, 0.0085)
            p.lay(p.blob(x, z, r, r * rng.uniform(0.75, 1.0), 0.45), (128, 66, 38), k["freckles"] * rng.uniform(0.26, 0.62))
    for pts in (k["scar"], k["scar2"]):  # an old, pale scar: no wound
        if pts is not None:
            p.lay(p.blur(p.stroke(pts, 0.028), 0.005), SHADE, 0.24)
            p.lay(p.stroke(pts, [0.003] + [0.0150] * (len(pts) - 2) + [0.003]), (238, 208, 190), 0.62)
    # the ears' corner: nothing of the face's sides may bleed there, a warm hollow
    corner_m = (X > 0.385) & (Z < -0.385)
    p.a = np.where(corner_m, 0, p.a)
    p.rgb = np.where(corner_m[..., None], 0, p.rgb)
    cu, cv = rz.FACE_HALF * (1 - 2 * rz.EAR_U), -rz.FACE_HALF * (1 - 2 * rz.EAR_V)
    ear = p.blob(cu, cv + 0.006, 0.050, 0.070)
    p.lay(np.where(corner_m, ear, 0), BLUSH, 0.40)
    p.lay(np.where(corner_m, p.blob(cu, cv + 0.010, 0.025, 0.042), 0), SHADE, 0.55)
    return p.image()


def eye_texture(size=256):
    n = size * 2
    u = (np.arange(n) + 0.5) / n
    x = (0.5 - u)[None, :] * 2 * rz.EYE_UV
    z = (0.5 - u)[:, None] * 2 * rz.EYE_UV
    x, z = np.broadcast_to(x, (n, n)), np.broadcast_to(z, (n, n))
    r, a = np.hypot(x, z), np.arctan2(z, x)
    rgb, al = np.zeros((n, n, 3)), np.zeros((n, n))

    def lay(m, c, k=1.0):
        nonlocal rgb, al
        m = np.clip(m * k, 0, 1)
        rgb = rgb * (1 - m[..., None]) + np.array(c)[None, None] / 255 * m[..., None]
        al = al * (1 - m) + m

    white = ss(0.97, 1.03, r)
    lay(white, (236, 230, 220))
    lay(white * ss(1.0, 2.4, np.abs(x)), (196, 150, 136), 0.45)  # the corners warm
    lay(white * ss(0.15, 1.25, z), (92, 70, 74), 0.62)  # the lid's shadow on the white
    iris = 1 - ss(0.97, 1.03, r)
    st = 0.5 + 0.5 * np.sin(a * 23 + 2.2 * np.sin(a * 7)) * np.sin(a * 41 + 1.0)
    lay(iris * ss(0.36, 0.60, r) * ss(1.0, 0.7, r) * st, (255, 240, 205), 0.15)
    lay(iris * ss(0.45, 1.1, -z + 0.25) * ss(0.35, 0.6, r), (255, 226, 178), 0.20)  # light caught below
    lay(iris * ss(0.72, 1.0, r), (18, 12, 12), 0.80)
    lay(iris * ss(-0.1, 1.0, z), (16, 10, 12), 0.50)
    lay(1 - ss(0.40, 0.47, r), (10, 8, 9))
    lay(1 - ss(0.17, 0.24, np.hypot(x + 0.33, z - 0.36)), (255, 253, 248), 0.98)
    lay(1 - ss(0.05, 0.13, np.hypot(x - 0.34, z + 0.40)), (255, 250, 240), 0.60)
    c = np.where(al[..., None] > 1e-3, rgb / np.maximum(al, 1e-6)[..., None], 0.2)
    im = Image.fromarray((np.dstack([c, al]) * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA")
    return im.resize((size, size), Image.LANCZOS)
