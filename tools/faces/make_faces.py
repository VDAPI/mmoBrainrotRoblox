"""Owner 2026-12-08 ("wygląd postaci jest lepiej, ale nadal nie to"): the eight faces of the creator drawn for the face
kit's mask instead of the classic Roblox faces (cartoon faces in a serious world, each with its own layout that the
moustaches, the monocle and the brows had to be moved to). Drawn on the kit's own frame, so every feature sits where
the kit was modelled: eyes at face_kit.EYE_Z / EYE_X, the mouth at MOUTH_Z, the brows (their own decal, Data/FaceKit
.BROWS, in the hair colour) over them. One style for all: almond eyes with a lash line, a lid crease and a soft socket,
a nose drawn by its shadow, a mouth line with the lower lip's shadow; the moods differ by the lids, the tilt and a few
lines. Semi-transparent shading, so it sits on every skin colour. No blood, wounds or scars.

    python3 tools/faces/make_faces.py [--sheet PATH]
        -> art/face/face_<id>.png (1024 x 1024, the face mask's frame: 2 x face_kit.FACE_HALF studs square)
           art/face/iris_<id>.png (white irises on transparent: tinted with the eye colour under the face image,
           whose irises are see-through) and art/face/faces_sheet.png (all eight on three skin colours, for a look)
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_kit as fk  # noqa: E402
from make_face_art import FACE, SS, curve, stroke  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "art", "face")

INK = (34, 22, 15)
SCLERA = (239, 233, 222)
IRIS = (92, 60, 36)  # the default eye colour (brown) where the iris is drawn in
PUPIL = (16, 11, 8)
LIP = (120, 52, 46)
SHADOW = (60, 32, 22)
FRECKLE = (120, 70, 40)

W, H = FACE.w * SS, FACE.h * SS


def blank():
    return Image.new("L", (W, H), 0)


class Layers:
    """Paint coverage masks in colours, bottom to top; the iris kept apart (it may be tinted in the game)."""

    def __init__(self):
        self.img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.iris_hole = blank()  # where the iris shows through the face image
        self.iris = blank()
        self.iris_tex = Image.new("RGB", (W, H), (255, 255, 255))  # streaks and a rim, tinted in the game

    def cut(self, mask):
        """Makes the painted image see-through where `mask` is set (the iris shows from under the face image)."""
        a = self.img.getchannel("A")
        self.img.putalpha(ImageChops.multiply(a, mask.point(lambda v: 255 - v)))

    def paint(self, mask, rgb, alpha=1.0, blur=0.0):
        if blur > 0:
            mask = mask.filter(ImageFilter.GaussianBlur(FACE.r(blur)))
        if alpha < 1:
            mask = mask.point(lambda v: int(v * alpha))
        layer = Image.new("RGBA", (W, H), (*rgb, 0))
        layer.putalpha(mask)
        self.img = Image.alpha_composite(self.img, layer)


def draw(fn):
    m = blank()
    fn(ImageDraw.Draw(m))
    return m


def ellipse(cx, cz, rx, rz):
    def f(d):
        x0, y0 = FACE.px(cx + rx, cz + rz)
        x1, y1 = FACE.px(cx - rx, cz - rz)
        d.ellipse((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), fill=255)

    return draw(f)


def poly(pts):
    return draw(lambda d: d.polygon([FACE.px(x, z) for x, z in pts], fill=255))


def line(pts, widths):
    return draw(lambda d: stroke(d, FACE, pts, widths))


def mirror(pts):
    return [(-x, z) for x, z in pts]


def both(mask_fn):
    """A mask drawn for the viewer's-left side (x > 0) and its mirror."""
    return ImageChops.lighter(mask_fn(1), mask_fn(-1))


# ---------------------------------------------------------------------------------------------------------------
# features


def bump(t, peak):
    """0 at both ends, 1 at `peak`."""
    p = max(0.05, min(0.95, peak))
    u = t ** (math.log(0.5) / math.log(p)) if t > 0 else 0.0
    return math.sin(math.pi * u)


def eye_curves(e, side):
    """Upper and lower lid of one eye (points from the inner corner to the outer one)."""
    cx = fk.EYE_X * side + e.get("dx", 0.0) * side
    cz = fk.EYE_Z + e.get("dz", 0.0)
    w = e["w"]
    tilt = e.get("tilt", 0.0)

    def x_at(t):
        return cx + side * (-w / 2 + w * t)

    def upper(t):
        base = cz - 0.004 + tilt * (t - 0.35)
        return (x_at(t), base + e["top"] * bump(t, e.get("peak", 0.42)) - e.get("hood", 0.0) * bump(t, 0.6))

    def lower(t):
        base = cz - 0.004 + tilt * (t - 0.35)
        return (x_at(t), base - e["bot"] * bump(t, e.get("lpeak", 0.55)))

    return curve(upper, 28), curve(lower, 28), (cx, cz)


def draw_eye(L, e, side):
    up, lo, (cx, cz) = eye_curves(e, side)
    sclera = poly(up + lo[::-1])
    # the socket: a soft shade over the eye up to the brow
    sock = ellipse(cx + side * 0.01, cz + 0.045, e["w"] * 0.62, 0.07)
    L.paint(sock, SHADOW, e.get("socket", 0.13), blur=0.03)
    # the white, a shade under the upper lid
    L.paint(sclera, SCLERA, 0.97)
    lid_shade = line([(x, z - 0.012) for x, z in up], [0.018] * len(up))
    L.paint(ImageChops.multiply(lid_shade, sclera), SHADOW, 0.35, blur=0.006)
    # the iris (a hole in the face image, the iris image under it), the pupil and the light
    ir = e.get("iris", 0.04)
    ix = cx + side * e.get("look", 0.0)
    iz = cz + e.get("idz", 0.004)
    iris = ImageChops.multiply(ellipse(ix, iz, ir, ir), sclera)
    L.iris = ImageChops.lighter(L.iris, iris)
    L.iris_hole = ImageChops.lighter(L.iris_hole, iris)
    L.cut(iris)
    tex = ImageDraw.Draw(L.iris_tex)
    cxp, cyp = FACE.px(ix, iz)
    rp = FACE.r(ir)
    tex.ellipse((cxp - rp, cyp - rp, cxp + rp, cyp + rp), fill=(150, 150, 150))
    tex.ellipse((cxp - rp * 0.86, cyp - rp * 0.86, cxp + rp * 0.86, cyp + rp * 0.86), fill=(255, 255, 255))
    rnd = random.Random(int(ix * 1000) + 3)
    for k in range(40):
        a = 2 * math.pi * k / 40 + rnd.uniform(-0.05, 0.05)
        r0, r1 = rp * 0.42, rp * rnd.uniform(0.7, 0.86)
        g = rnd.randint(195, 235)
        tex.line((cxp + math.cos(a) * r0, cyp + math.sin(a) * r0, cxp + math.cos(a) * r1, cyp + math.sin(a) * r1),
                 fill=(g, g, g), width=max(1, int(rp * 0.05)))
    ring = ImageChops.subtract(iris, ImageChops.multiply(ellipse(ix, iz, ir * 0.78, ir * 0.78), sclera))
    L.paint(ring, SHADOW, 0.35, blur=0.003)
    L.paint(ImageChops.multiply(ellipse(ix, iz, ir * 0.42, ir * 0.42), sclera), PUPIL, 0.95)
    L.paint(ImageChops.multiply(line([(x, z - 0.01) for x, z in up], [0.012] * len(up)), iris), PUPIL, 0.35,
            blur=0.004)
    # the light from one side for both eyes (the viewer's upper left)
    L.paint(ImageChops.multiply(ellipse(ix + ir * 0.32, iz + ir * 0.38, ir * 0.2, ir * 0.2), sclera),
            (255, 255, 255), 0.9)
    # the lash line: thin at the inner corner, strongest towards the outer one, a short flick past it
    lw = e.get("lash", 0.011)
    widths = [lw * (0.35 + 0.85 * math.sin(math.pi * min(1.0, 0.15 + 0.85 * i / (len(up) - 1)) * 0.62))
              for i in range(len(up))]
    ox, oz = up[-1]
    flick = e.get("flick", 0.012)
    pts = up + [(ox + side * flick, oz - flick * 0.25)]
    widths = widths + [lw * 0.25]
    L.paint(line(pts, widths), INK, 0.95)
    # the lower lid: a faint line, a little shade
    L.paint(line(lo[6:], [0.004] * len(lo[6:])), INK, e.get("lower", 0.3))
    # the lid crease
    crease = e.get("crease", 0.03)
    cr = [(x, z + crease * bump(i / (len(up) - 1), 0.5) + 0.006) for i, (x, z) in enumerate(up)][3:-2]
    L.paint(line(cr, [0.0035] * len(cr)), INK, e.get("crease_a", 0.28))
    # bags under the eye (weary)
    if e.get("bags"):
        bg = [(x, z - 0.025 - 0.012 * bump(i / (len(lo) - 1), 0.5)) for i, (x, z) in enumerate(lo)][5:-4]
        L.paint(line(bg, [0.004] * len(bg)), INK, e["bags"])
        L.paint(ellipse(cx + side * 0.01, cz - 0.05, e["w"] * 0.45, 0.022), SHADOW, e["bags"] * 0.45, blur=0.012)
    # crow's feet
    if e.get("crows"):
        for k in (-1, 0, 1):
            a = (ox + side * 0.02, oz - 0.012 + k * 0.016)
            b = (ox + side * 0.055, oz - 0.012 + k * 0.026)
            L.paint(line([a, b], [0.0028, 0.0012]), INK, e["crows"])


def draw_nose(L, n):
    tip = n.get("z", -0.05)
    # the bridge: a soft shade down one side
    L.paint(line([(-0.045, 0.06), (-0.052, -0.01), (-0.04, tip + 0.01)], [0.012, 0.016, 0.012]), SHADOW,
            n.get("bridge", 0.09), blur=0.02)
    # the base: wings and the tip's underside
    wing = n.get("wide", 0.045) * 1.15
    base = [(-wing, tip + 0.012), (-wing * 0.7, tip - 0.004), (-wing * 0.25, tip - 0.01), (0, tip - 0.006),
            (wing * 0.25, tip - 0.01), (wing * 0.7, tip - 0.004), (wing, tip + 0.012)]
    L.paint(line(base, [0.0035, 0.005, 0.004, 0.003, 0.004, 0.005, 0.0035]), INK, n.get("line", 0.42))
    for s in (-1, 1):
        L.paint(ellipse(s * wing * 0.48, tip - 0.002, 0.011, 0.006), INK, 0.35, blur=0.002)
    L.paint(ellipse(0, tip - 0.03, 0.05, 0.016), SHADOW, 0.12, blur=0.012)
    if n.get("crook"):
        L.paint(line([(0.012, 0.05), (0.02, 0.02), (0.008, -0.005)], [0.003, 0.0035, 0.003]), INK, n["crook"])


def draw_mouth(L, m):
    z0 = fk.MOUTH_Z + m.get("dz", 0.0)
    hw = m.get("w", 0.075) * 1.2
    smile = m.get("smile", 0.0)  # + corners up
    lean = m.get("lean", 0.0)  # + the viewer's left corner higher

    def at(t):
        x = -hw + 2 * hw * t
        u = x / hw
        return (x, z0 + smile * u * u + lean * u - m.get("part", 0.0) * (1 - u * u))

    pts = curve(at, 24)
    widths = [m.get("thick", 0.0055) * 1.25 * (0.45 + 0.55 * math.sin(math.pi * i / 23)) for i in range(24)]
    L.paint(line(pts, widths), INK, m.get("ink", 0.85))
    # the lower lip: colour and its shadow under it
    lip = ellipse(0, z0 - 0.022, hw * 0.62, 0.014)
    L.paint(lip, LIP, m.get("lip", 0.16), blur=0.008)
    L.paint(ellipse(0, z0 - 0.045, hw * 0.5, 0.01), SHADOW, 0.14, blur=0.01)
    # the upper lip's edge, faint
    up = [(x, z + 0.014 + 0.004 * math.cos(math.pi * (x / hw))) for x, z in pts[4:-4]]
    L.paint(line(up, [0.0025] * len(up)), INK, 0.12)
    # corners
    for s in (-1, 1):
        cx, cz = pts[0] if s < 0 else pts[-1]
        L.paint(line([(cx, cz), (cx + s * 0.01, cz + 0.006 + smile * 0.3)], [0.003, 0.0015]), INK,
                m.get("corner", 0.4))


def frown_lines(L, a):
    for s in (-1, 1):
        L.paint(line([(s * 0.03, 0.15), (s * 0.026, 0.205)], [0.003, 0.0018]), INK, a)


def smile_lines(L, a, reach=0.0):
    for s in (-1, 1):
        pts = [(s * 0.075, -0.035), (s * (0.1 + reach), -0.1), (s * (0.098 + reach), -0.165)]
        L.paint(line(pts, [0.0035, 0.0045, 0.002]), INK, a)


def cheekbones(L, a):
    for s in (-1, 1):
        L.paint(line([(s * 0.34, -0.05), (s * 0.27, -0.09), (s * 0.2, -0.115)], [0.006, 0.0045, 0.002]), SHADOW, a,
                blur=0.01)


def blush(L, a):
    for s in (-1, 1):
        L.paint(ellipse(s * 0.25, -0.05, 0.07, 0.04), (190, 80, 70), a, blur=0.03)


def freckles(L, a, seed=7):
    rnd = random.Random(seed)
    m = blank()
    d = ImageDraw.Draw(m)
    for _ in range(80):
        s = rnd.choice((-1, 1))
        x = s * (0.04 + abs(rnd.gauss(0.13, 0.07)))
        z = -0.02 + rnd.gauss(0.0, 0.035)
        if abs(x) > 0.34 or abs(z + 0.02) > 0.08:
            continue
        r = FACE.r(rnd.uniform(0.004, 0.008))
        px, py = FACE.px(x, z)
        d.ellipse((px - r, py - r, px + r, py + r), fill=rnd.randint(150, 255))
    for _ in range(14):
        x = rnd.uniform(-0.05, 0.05)
        z = rnd.uniform(-0.02, 0.05)
        r = FACE.r(rnd.uniform(0.003, 0.006))
        px, py = FACE.px(x, z)
        d.ellipse((px - r, py - r, px + r, py + r), fill=rnd.randint(150, 255))
    L.paint(m, FRECKLE, a, blur=0.0015)


def stubble(L, a, seed=11):
    """A beard's shadow: the upper lip, round the mouth and under a line from the mouth's corners up to the sideburns."""
    rnd = random.Random(seed)

    def inside(x, z):
        ax = abs(x)
        if ax > 0.47 or z < -0.55:
            return False
        if ax < 0.085 and abs(z - fk.MOUTH_Z) < 0.02:
            return False  # the lips
        if ax < 0.11 and -0.15 < z < -0.072:
            return True  # the upper lip
        cheek = -0.17 + 0.24 * (max(0.0, ax - 0.12) / 0.35) ** 1.25
        return z < cheek

    m = blank()
    d = ImageDraw.Draw(m)
    n = 0
    while n < 3400:
        x = rnd.uniform(-0.47, 0.47)
        z = rnd.uniform(-0.55, 0.06)
        if not inside(x, z):
            continue
        n += 1
        r = FACE.r(rnd.uniform(0.0012, 0.0024))
        px, py = FACE.px(x, z)
        d.ellipse((px - r, py - r, px + r, py + r), fill=rnd.randint(110, 255))
    fade = fade_mask(inside)
    L.paint(ImageChops.multiply(m, fade), SHADOW, a, blur=0.0006)
    tone = blank()
    td = ImageDraw.Draw(tone)
    step = 0.01
    z = -0.55
    while z < 0.06:
        x = -0.47
        while x < 0.47:
            if inside(x, z):
                px, py = FACE.px(x, z)
                rr = FACE.r(step * 0.75)
                td.ellipse((px - rr, py - rr, px + rr, py + rr), fill=255)
            x += step
        z += step
    L.paint(ImageChops.multiply(tone, fade), SHADOW, a * 0.28, blur=0.02)


def fade_mask(inside, soft=0.06, step=0.004):
    """1 deep inside the region, fading to 0 over `soft` studs towards its edge and towards the mask's sides."""
    import numpy as np

    n = int(round(2 * fk.FACE_HALF / step))
    xs = np.linspace(fk.FACE_HALF, -fk.FACE_HALF, n)  # the image's u runs from the viewer's right (x = +HALF)
    zs = np.linspace(fk.FACE_HALF, -fk.FACE_HALF, n)
    grid = np.array([[1.0 if inside(x, z) else 0.0 for x in xs] for z in zs], dtype=np.float32)
    img = Image.fromarray((grid * 255).astype(np.uint8), "L").resize((W, H), Image.BILINEAR)
    img = img.filter(ImageFilter.GaussianBlur(FACE.r(soft) * 0.5))
    # towards the sides the head turns away: thin out from |x| 0.36 to 0.47
    side = np.clip((0.47 - np.abs(np.linspace(fk.FACE_HALF, -fk.FACE_HALF, W))) / 0.11, 0, 1).astype(np.float32)
    side_img = Image.fromarray((np.tile(side, (H, 1)) * 255).astype(np.uint8), "L")
    return ImageChops.multiply(img, side_img)


# ---------------------------------------------------------------------------------------------------------------
# the eight faces (Data/ClassLooks.FACES ids; their names in Localization stay)

BASE_EYE = dict(w=0.19, top=0.049, bot=0.034, tilt=0.007, iris=0.046, idz=0.008, lash=0.0112, flick=0.007)

FACES = {
    # calm: soft open eyes, a resting half smile
    "face_calm": dict(eye=dict(BASE_EYE), mouth=dict(smile=0.008, w=0.07)),
    # stern: lowered lids, straight eyes, a firm mouth, a crease between the brows
    "face_stern": dict(
        eye=dict(BASE_EYE, top=0.046, hood=0.014, tilt=-0.004, lash=0.0135, crease_a=0.34),
        mouth=dict(smile=-0.006, w=0.072, thick=0.0062),
        extra=lambda L: (frown_lines(L, 0.28), smile_lines(L, 0.09)),
    ),
    # young: rounder, wider eyes, a small mouth, a touch of colour on the cheeks
    "face_young": dict(
        eye=dict(BASE_EYE, w=0.185, top=0.064, bot=0.04, iris=0.049, lash=0.0108, crease=0.03),
        mouth=dict(smile=0.006, w=0.058, lip=0.2),
        nose=dict(wide=0.038, line=0.36),
        extra=lambda L: blush(L, 0.1),
    ),
    # weary: heavy lids, bags under the eyes, the corners of the mouth down
    "face_weary": dict(
        eye=dict(BASE_EYE, top=0.042, hood=0.012, tilt=-0.014, bags=0.3, crease_a=0.32, socket=0.18),
        mouth=dict(smile=-0.011, w=0.072),
        extra=lambda L: smile_lines(L, 0.12, 0.01),
    ),
    # scarred (now battle-worn, no scar drawn): narrowed eyes, crow's feet, a once-broken nose, a crooked set mouth
    "face_scarred": dict(
        eye=dict(BASE_EYE, top=0.045, tilt=-0.002, crows=0.3, lash=0.013, hood=0.007),
        mouth=dict(smile=-0.002, lean=0.008, w=0.074, thick=0.006),
        nose=dict(crook=0.32, wide=0.05),
        extra=lambda L: (smile_lines(L, 0.14, 0.005), frown_lines(L, 0.16)),
    ),
    # bearded: a shadow of stubble on the jaw and the upper lip (the beards of the face kit go over it)
    "face_bearded": dict(
        eye=dict(BASE_EYE, top=0.052, lash=0.0122),
        mouth=dict(smile=0.002, w=0.072),
        extra=lambda L: stubble(L, 0.5),
    ),
    # freckled: bright open eyes, freckles over the nose and the cheeks, a smile
    "face_freckled": dict(
        eye=dict(BASE_EYE, top=0.058, iris=0.047),
        mouth=dict(smile=0.014, w=0.072),
        extra=lambda L: (freckles(L, 0.55), blush(L, 0.06)),
    ),
    # sharp: narrow eyes slanting up to the temples, a thin mouth, cheekbones
    "face_sharp": dict(
        eye=dict(BASE_EYE, w=0.2, top=0.043, bot=0.026, tilt=0.034, peak=0.55, lash=0.013, flick=0.018,
                 iris=0.04),
        mouth=dict(smile=0.002, w=0.066, thick=0.0045, lip=0.12),
        nose=dict(wide=0.04),
        extra=lambda L: cheekbones(L, 0.22),
    ),
}


def build(spec):
    L = Layers()
    for side in (1, -1):
        draw_eye(L, spec["eye"], side)
    draw_nose(L, spec.get("nose", {}))
    draw_mouth(L, spec.get("mouth", {}))
    if spec.get("extra"):
        spec["extra"](L)
    return L


def finish(img):
    return img.resize((FACE.w, FACE.h), Image.LANCZOS)


def save_all():
    os.makedirs(OUT, exist_ok=True)
    made = {}
    for fid, spec in FACES.items():
        L = build(spec)
        face = L.img.copy()
        open_face = finish(face)
        iris = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        iris.paste(L.iris_tex, (0, 0))
        iris.putalpha(L.iris)
        iris_img = finish(iris)
        open_face.save(os.path.join(OUT, f"{fid}.png"))
        iris_img.save(os.path.join(OUT, f"iris_{fid.removeprefix('face_')}.png"))
        made[fid] = (open_face, iris_img)
    return made


def sheet(made, path, skins=("#EAC09B", "#C68E6C", "#7A4E35")):
    """All faces on three skins with the default brown iris and the first brows, for a look."""
    tile = 256
    brows_path = os.path.join(OUT, "brows_1.png")
    brows = Image.open(brows_path).convert("RGBA") if os.path.exists(brows_path) else None
    out = Image.new("RGB", (tile * len(made), tile * len(skins)), "white")
    for j, skin in enumerate(skins):
        for i, (fid, (face, iris)) in enumerate(made.items()):
            base = Image.new("RGBA", face.size, skin)
            tint = Image.new("RGBA", iris.size, (*IRIS, 0))
            tint.putalpha(iris.getchannel("A"))
            img = Image.alpha_composite(base, tint)
            img = Image.alpha_composite(img, face)
            if brows:
                # the brow strip's frame inside the face frame (face_kit.BROW_RECT), in a dark hair colour
                x0, x1, z0, z1 = fk.BROW_RECT
                px0, py0 = FACE.px(x1, z1)
                px1, py1 = FACE.px(x0, z0)
                bw, bh = int((px1 - px0) / SS), int((py1 - py0) / SS)
                b = brows.resize((bw, bh), Image.LANCZOS)
                col = Image.new("RGBA", b.size, (40, 26, 18, 0))
                col.putalpha(b.getchannel("A"))
                layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
                layer.paste(col, (int(px0 / SS), int(py0 / SS)))
                img = Image.alpha_composite(img, layer)
            out.paste(img.convert("RGB").resize((tile, tile), Image.LANCZOS), (i * tile, j * tile))
    out.save(path)


if __name__ == "__main__":
    made = save_all()
    path = os.path.join(OUT, "faces_sheet.png")
    if "--sheet" in sys.argv:
        path = sys.argv[sys.argv.index("--sheet") + 1]
    sheet(made, path)
    print("faces", len(made), "->", OUT)
