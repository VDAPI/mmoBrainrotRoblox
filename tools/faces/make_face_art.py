"""Owner 2026-12-08: the images of the face kit's masks (Data/FaceKit), white on transparent, tinted in the game:

* art/face/brows_<n>.png: the brows (Data/FaceKit.BROWS, tinted with the hair colour) on the brow strip
  (face_kit.BROW_RECT: 0.8 x 0.22 studs over the brow line, moved per face by Data/BodyLooks.faceLayout);
* art/face/paint_<id>.png: the face paints (Data/BodyLooks.paints, tinted with the paint colour) on the face mask
  (2 x face_kit.FACE_HALF studs square, the same frame as the classic face images: eyes near v 0.42, mouth near 0.65).

u runs left to right as the viewer sees the face, v top to bottom. No blood, wounds or scars; no real symbols.

    python3 tools/faces/make_face_art.py            ->  art/face/*.png
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_kit as fk  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "art", "face")
SS = 2  # supersampling

# ---------------------------------------------------------------------------------------------------------------
# frames


class Frame:
    """An image over a rectangle of the head's front (Blender x, z in studs): x0 at the viewer's right."""

    def __init__(self, x0, x1, z0, z1, width):
        self.x0, self.x1, self.z0, self.z1 = x0, x1, z0, z1
        self.w = width
        self.h = int(round(width * (z1 - z0) / (x1 - x0)))
        self.px_per_stud = width / (x1 - x0)

    def canvas(self):
        return Image.new("L", (self.w * SS, self.h * SS), 0)

    def px(self, x, z):
        """Studs (Blender x: + = the viewer's left, z up) to supersampled pixels."""
        u = (self.x1 - x) / (self.x1 - self.x0)
        v = (self.z1 - z) / (self.z1 - self.z0)
        return (u * self.w * SS, v * self.h * SS)

    def r(self, studs):
        return studs * self.px_per_stud * SS

    def save(self, name, alpha, blur=1.0):
        alpha = alpha.resize((self.w, self.h), Image.LANCZOS)
        if blur > 0:
            alpha = alpha.filter(ImageFilter.GaussianBlur(blur))
        img = Image.new("RGBA", (self.w, self.h), (255, 255, 255, 0))
        img.putalpha(alpha)
        os.makedirs(OUT, exist_ok=True)
        img.save(os.path.join(OUT, f"{name}.png"))
        return img


BROWS = Frame(*fk.BROW_RECT, width=1024)
FACE = Frame(-fk.FACE_HALF, fk.FACE_HALF, -fk.FACE_HALF, fk.FACE_HALF, width=1024)

# the brow line inside the strip (its centre: Data/BodyLooks.faceLayout moves the strip)
BROW_Z = (fk.BROW_RECT[2] + fk.BROW_RECT[3]) / 2
BROW_X = fk.EYE_X + 0.005


def stroke(d, frame, pts, widths, fill=255):
    """A tapered stroke through `pts` (studs) with a half width per point (studs): a quad strip with round joints."""
    for (a, wa), (b, wb) in zip(zip(pts, widths), zip(pts[1:], widths[1:])):
        ax, az = a
        bx, bz = b
        dx, dz = bx - ax, bz - az
        n = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / n, dx / n
        quad = [
            frame.px(ax + nx * wa, az + nz * wa),
            frame.px(bx + nx * wb, bz + nz * wb),
            frame.px(bx - nx * wb, bz - nz * wb),
            frame.px(ax - nx * wa, az - nz * wa),
        ]
        d.polygon(quad, fill=fill)
    for (x, z), w in zip(pts, widths):
        cx, cy = frame.px(x, z)
        r = frame.r(w)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)


def curve(f, n=24):
    return [f(i / (n - 1)) for i in range(n)]


# ---------------------------------------------------------------------------------------------------------------
# brows: one brow from its inner end (t = 0, by the nose) to its outer end (t = 1), mirrored to both eyes


def brow_shape(width, arch, lift, tilt, inner, outer, peak=0.55):
    """(points, half widths) of the brow over the viewer's-left eye (x > 0), in studs."""

    def at(t):
        x = BROW_X - width / 2 + width * t  # inner end towards the middle (smaller x)
        bump = math.sin(math.pi * min(1.0, t / (2 * peak))) if t < peak else math.cos(
            math.pi / 2 * (t - peak) / (1 - peak))
        z = BROW_Z + lift + arch * bump + tilt * (t - 0.5)
        return (x, z)

    pts = curve(at)
    widths = [inner + (outer - inner) * (i / (len(pts) - 1)) ** 1.3 for i in range(len(pts))]
    # the inner end a touch rounder, the outer end tapers to a point
    widths[-1] *= 0.35
    widths[-2] *= 0.7
    return pts, widths


def mirror(pts):
    return [(-x, z) for x, z in pts]


def hairs(d, frame, pts, widths, rng, count, length, spread, fill=255):
    """Short hair strokes along a brow, slanted outward and up: a ragged, hairy edge."""
    for _ in range(count):
        t = rng.random()
        i = min(len(pts) - 2, int(t * (len(pts) - 1)))
        (ax, az), (bx, bz) = pts[i], pts[i + 1]
        f = t * (len(pts) - 1) - i
        x, z = ax + (bx - ax) * f, az + (bz - az) * f
        w = widths[i] * spread
        x += rng.uniform(-0.3, 0.3) * w
        z += rng.uniform(-1, 1) * w
        side = 1 if x > 0 else -1
        ang = math.radians(rng.uniform(15, 40))
        ln = length * rng.uniform(0.6, 1.2)
        ex, ez = x + side * math.cos(ang) * ln, z + math.sin(ang) * ln * rng.choice((1, 1, -0.6))
        d.line([frame.px(x, z), frame.px(ex, ez)], fill=fill, width=max(1, int(frame.r(0.0045))))


BROW_STYLES = {
    # Proste: straight, even
    "brows_1": dict(width=0.2, arch=0.006, lift=0.0, tilt=-0.004, inner=0.017, outer=0.012, hairs=70),
    # Gęste: thick, low arch
    "brows_2": dict(width=0.215, arch=0.01, lift=-0.004, tilt=-0.006, inner=0.027, outer=0.018, hairs=140),
    # Łukowate: a clear arch
    "brows_3": dict(width=0.2, arch=0.032, lift=-0.006, tilt=-0.012, inner=0.015, outer=0.01, hairs=60, peak=0.5),
    # Cienkie: thin and neat
    "brows_4": dict(width=0.19, arch=0.016, lift=0.002, tilt=-0.006, inner=0.009, outer=0.006, hairs=0),
    # Uniesione: raised high and arched
    "brows_5": dict(width=0.195, arch=0.026, lift=0.03, tilt=-0.008, inner=0.015, outer=0.011, hairs=50, peak=0.45),
    # Krzaczaste: bushy, ragged
    "brows_6": dict(width=0.225, arch=0.012, lift=-0.002, tilt=-0.004, inner=0.03, outer=0.022, hairs=420),
}


def brows(name, style):
    rng = random.Random(name)
    a = BROWS.canvas()
    d = ImageDraw.Draw(a)
    shape = {k: v for k, v in style.items() if k != "hairs"}
    pts, widths = brow_shape(**shape)
    for side_pts in (pts, mirror(pts)):
        stroke(d, BROWS, side_pts, widths)
        if style["hairs"]:
            hairs(d, BROWS, side_pts, widths, rng, style["hairs"], length=0.022 + widths[0] * 0.6,
                  spread=0.9 if style["hairs"] < 300 else 1.25)
    BROWS.save(name, a, blur=1.1)


# ---------------------------------------------------------------------------------------------------------------
# paints on the face mask (Data/BodyLooks.paints): around the classic faces' eyes (fk.EYE_X, fk.EYE_Z) and mouth


def brushy(img, rng, amount=0.18, scale=6):
    """A dry-brush edge: break up the alpha a little with blurred noise."""
    w, h = img.size
    noise = Image.new("L", (w // scale, h // scale))
    noise.putdata([int(255 * (1 - amount * rng.random())) for _ in range(noise.width * noise.height)])
    noise = noise.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(scale / 2))
    return ImageChops.multiply(img, noise)


def paint_freckles():
    rng = random.Random(11)
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    for side in (-1, 1):
        cx = side * (fk.EYE_X + 0.03)
        for _ in range(26):
            x = cx + rng.uniform(-0.1, 0.1)
            z = fk.EYE_Z - 0.12 + rng.uniform(-0.04, 0.045)
            r = FACE.r(rng.uniform(0.007, 0.012))
            px, py = FACE.px(x, z)
            d.ellipse((px - r, py - r, px + r, py + r), fill=rng.randint(150, 225))
    for _ in range(10):  # over the bridge of the nose
        x = rng.uniform(-0.06, 0.06)
        z = fk.EYE_Z - 0.07 + rng.uniform(-0.015, 0.015)
        r = FACE.r(rng.uniform(0.006, 0.009))
        px, py = FACE.px(x, z)
        d.ellipse((px - r, py - r, px + r, py + r), fill=rng.randint(140, 200))
    FACE.save("paint_freckles", a, 1.4)


def paint_stripes():
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    for side in (-1, 1):
        for i, z in enumerate((fk.EYE_Z - 0.095, fk.EYE_Z - 0.15)):
            inner = side * 0.09
            outer = side * (0.43 - i * 0.03)
            pts = curve(lambda t, inner=inner, outer=outer, z=z: (inner + (outer - inner) * t, z + 0.012 * t), 10)
            widths = [0.016 - 0.01 * t / 9 for t in range(10)]
            stroke(d, FACE, pts, widths, fill=240)
    rng = random.Random(3)
    FACE.save("paint_stripes", brushy(a, rng), 1.2)


def paint_rune():
    """A made-up rune on the forehead (no real symbol): a lozenge on a stave with two low ticks."""
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    cx, cz = 0.0, 0.36
    w = 0.012
    lozenge = [(cx, cz + 0.055), (cx + 0.04, cz), (cx, cz - 0.055), (cx - 0.04, cz), (cx, cz + 0.055)]
    stroke(d, FACE, lozenge, [w] * len(lozenge), fill=240)
    stroke(d, FACE, [(cx, cz + 0.09), (cx, cz - 0.09)], [w, w], fill=240)
    for side in (-1, 1):
        stroke(d, FACE, [(cx + side * 0.065, cz - 0.03), (cx + side * 0.03, cz - 0.065)], [w * 0.9, w * 0.8],
               fill=225)
    FACE.save("paint_rune", a, 1.0)


def paint_tribal():
    """One side: a line from the brow past the eye down the cheek with three ticks; three short lines on the chin."""
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    x0 = -(fk.EYE_X + 0.075)  # the viewer's right side
    path = [(x0 + 0.01, fk.EYE_Z + 0.12), (x0 - 0.005, fk.EYE_Z + 0.04), (x0 + 0.004, fk.EYE_Z - 0.04),
            (x0 - 0.01, fk.EYE_Z - 0.12), (x0 - 0.05, fk.EYE_Z - 0.19)]
    pts = []
    for i in range(len(path) - 1):
        (ax, az), (bx, bz) = path[i], path[i + 1]
        for k in range(6):
            t = k / 6
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    pts.append(path[-1])
    widths = [0.014 - 0.006 * i / (len(pts) - 1) for i in range(len(pts))]
    stroke(d, FACE, pts, widths, fill=235)
    for i, z in enumerate((fk.EYE_Z - 0.05, fk.EYE_Z - 0.09, fk.EYE_Z - 0.13)):
        xs = x0 - 0.006 * i
        stroke(d, FACE, [(xs - 0.01, z), (xs - 0.075, z + 0.02)], [0.011, 0.006], fill=220)
    for dx in (-0.045, 0, 0.045):
        stroke(d, FACE, [(dx, fk.MOUTH_Z - 0.1), (dx, fk.MOUTH_Z - 0.16)], [0.011, 0.009], fill=225)
    FACE.save("paint_tribal", a, 1.2)


def paint_ash():
    """A soft smudge of ash across the eyes, uneven at the edges."""
    rng = random.Random(5)
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    for i in range(70):
        x = -0.36 + i / 69 * 0.72
        z = fk.EYE_Z + rng.uniform(-0.012, 0.012)
        hh = FACE.r(rng.uniform(0.04, 0.055))
        px, py = FACE.px(x, z)
        rw = FACE.r(0.03)
        d.ellipse((px - rw, py - hh, px + rw, py + hh), fill=rng.randint(165, 210))
    FACE.save("paint_ash", a, 14)


def paint_band():
    """A band of paint straight across the eyes, its edges brushed."""
    rng = random.Random(8)
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    top, bottom = fk.EYE_Z + 0.085, fk.EYE_Z - 0.075
    steps = 90
    for i in range(steps):
        x = -FACE.x1 + 0.01 + (2 * FACE.x1 - 0.02) * i / (steps - 1)
        t = top + rng.uniform(-0.008, 0.006)
        b = bottom + rng.uniform(-0.006, 0.008)
        x0, y0 = FACE.px(x + 0.008, t)
        x1, y1 = FACE.px(x - 0.008, b)
        d.rectangle((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), fill=238)
    FACE.save("paint_band", brushy(a, rng, 0.22), 1.6)


def paint_cheeks():
    """Two short slanted strokes on each cheek."""
    rng = random.Random(13)
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    for side in (-1, 1):
        for z in (fk.EYE_Z - 0.115, fk.EYE_Z - 0.175):
            inner = side * (fk.EYE_X - 0.06)
            outer = side * (fk.EYE_X + 0.13)
            pts = curve(lambda t, inner=inner, outer=outer, z=z: (inner + (outer - inner) * t, z - 0.015 * t), 10)
            widths = [0.006 + 0.012 * math.sin(math.pi * (0.15 + 0.7 * k / 9)) for k in range(10)]
            stroke(d, FACE, pts, widths, fill=240)
    FACE.save("paint_cheeks", brushy(a, rng), 1.2)


def paint_chin():
    """Three stripes down the chin from under the mouth."""
    rng = random.Random(17)
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    for dx in (-0.12, 0.0, 0.12):
        top = fk.MOUTH_Z - 0.075
        pts = curve(lambda t, dx=dx, top=top: (dx * (1 + 0.15 * t), top - 0.27 * t), 12)
        widths = [0.022 - 0.008 * k / 11 for k in range(12)]
        stroke(d, FACE, pts, widths, fill=238)
    FACE.save("paint_chin", brushy(a, rng), 1.2)


def paint_half():
    """One half of the face (the viewer's right), the edge down the middle brushed."""
    rng = random.Random(21)
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    pts = []
    n = 60
    for i in range(n + 1):
        z = FACE.z1 - 0.02 - (FACE.z1 - FACE.z0 - 0.04) * i / n
        pts.append(FACE.px(0.004 + rng.uniform(-0.01, 0.01), z))
    poly = pts + [FACE.px(FACE.x0 + 0.01, FACE.z0 + 0.02), FACE.px(FACE.x0 + 0.01, FACE.z1 - 0.02)]
    d.polygon(poly, fill=230)
    FACE.save("paint_half", brushy(a, rng, 0.15), 2.0)


PAINTS = (paint_freckles, paint_stripes, paint_rune, paint_tribal, paint_ash, paint_band, paint_cheeks, paint_chin,
          paint_half)


# ---------------------------------------------------------------------------------------------------------------
# a stand-in classic face for the Blender previews (not uploaded): two oval eyes and a smile


def preview_face(path):
    a = FACE.canvas()
    d = ImageDraw.Draw(a)
    for side in (-1, 1):
        cx, cy = FACE.px(side * fk.EYE_X, fk.EYE_Z)
        rx, ry = FACE.r(0.03), FACE.r(0.055)
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    pts = curve(lambda t: ((t - 0.5) * 2 * fk.MOUTH_W * 0.8, fk.MOUTH_Z + 0.035 * (2 * (t - 0.5)) ** 2), 16)
    stroke(d, FACE, pts, [0.012] * len(pts))
    alpha = a.resize((FACE.w, FACE.h), Image.LANCZOS)
    img = Image.new("RGBA", (FACE.w, FACE.h), (15, 12, 10, 0))
    img.putalpha(alpha)
    img.save(path)


if __name__ == "__main__":
    for name, style in BROW_STYLES.items():
        brows(name, style)
    for paint in PAINTS:
        paint()
    if "--preview-face" in sys.argv:
        preview_face(sys.argv[sys.argv.index("--preview-face") + 1])
    print(f"art/face: {len(BROW_STYLES)} brows, {len(PAINTS)} paints")
