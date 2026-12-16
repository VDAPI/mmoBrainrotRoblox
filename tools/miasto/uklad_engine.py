"""Top-down city layout renderer for the R05 city layout study (docs/zespol/miasto/UKLAD.md).

Pure PIL + numpy. A version is a dict of layers in map studs (x east, z south, north up); render(spec, path)
draws terrain (heights, hillshade, contours), water, forests, roads, walls, buildings to scale, the player's
route and view cones, and a legend. Run tools/miasto/uklad_r5.py to draw the three versions.
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1600
EXT = 600  # map covers -EXT..EXT studs
S = SIZE / (2 * EXT)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONTI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"

CURRENT_WALL_AREA = 329220  # Data/Town/city.luau wall polygon (shoelace), 2026-12-16


def font(size, bold=False, italic=False):
    path = FONTI if italic else (FONTB if bold else FONT)
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype(FONT, size)


def P(x, z):
    return ((x + EXT) * S, (z + EXT) * S)


def PP(pts):
    return [P(x, z) for x, z in pts]


def poly_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, z1 = pts[i]
        x2, z2 = pts[(i + 1) % len(pts)]
        a += x1 * z2 - x2 * z1
    return abs(a) / 2


def rect_pts(x, z, w, d, ang=0.0):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    out = []
    for dx, dz in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)):
        out.append((x + dx * c - dz * s, z + dx * s + dz * c))
    return out


# ---------------------------------------------------------------- heights

def grid():
    xs = (np.arange(SIZE) + 0.5) / S - EXT
    X, Z = np.meshgrid(xs, xs)
    return X, Z


def mask_poly(pts, blur):
    im = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(im).polygon(PP(pts), fill=255)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(blur * S))
    return np.asarray(im, dtype=np.float32) / 255.0


def mask_line(pts, width, blur):
    im = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(im)
    d.line(PP(pts), fill=255, width=max(1, int(width * S)), joint="curve")
    r = width * S / 2
    for p in PP(pts):
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(blur * S))
    return np.asarray(im, dtype=np.float32) / 255.0


def noise(X, Z, seed, amp, scale):
    rng = random.Random(seed)
    h = np.zeros_like(X)
    for i in range(6):
        a = rng.uniform(0, math.tau)
        f = (1.0 + i * 0.7) / scale
        ph = rng.uniform(0, math.tau)
        h += np.sin((X * math.cos(a) + Z * math.sin(a)) * f + ph) / (1 + i * 0.6)
    return h * amp / 2.2


def heights(spec):
    X, Z = grid()
    t = spec["terrain"]
    h = np.full_like(X, t.get("base", 2.0))
    if "base_fn" in t:
        h = t["base_fn"](X, Z).astype(np.float32)
    h += noise(X, Z, t.get("seed", 1), t.get("noise", 1.0), 60)
    for op in t["ops"]:
        kind = op[0]
        if kind == "level":  # ("level", pts, y, blur)
            m = mask_poly(op[1], op[3])
            h = h * (1 - m) + op[2] * m
        elif kind == "add":  # ("add", pts, dy, blur)
            h += op[2] * mask_poly(op[1], op[3])
        elif kind == "hill":  # ("hill", x, z, r, dy)
            h += op[4] * np.exp(-((X - op[1]) ** 2 + (Z - op[2]) ** 2) / (2 * (op[3] / 2) ** 2))
        elif kind == "ridge":  # ("ridge", pts, width, dy, blur)
            h += op[3] * mask_line(op[1], op[2], op[4])
        elif kind == "mountain":  # ("mountain", pts, dy, blur, roughness)
            m = mask_poly(op[1], op[3])
            h += m * (op[2] + noise(X, Z, 9, op[4], 30) * m)
        elif kind == "fn":  # ("fn", f(X, Z, h) -> h)
            h = op[1](X, Z, h)
    # water beds last
    for r in spec.get("rivers", []):
        m = mask_line(r["pts"], r["w"] + 10, 6)
        h = h * (1 - m) + (r.get("bed", -4)) * m
    for lk in spec.get("lakes", []):
        m = mask_poly(lk["pts"], 6)
        h = h * (1 - m) + lk.get("bed", -4) * m
    for op in t.get("post", []):
        if op[0] == "level":
            m = mask_poly(op[1], op[3])
            h = h * (1 - m) + op[2] * m
    return h


def shade_terrain(h):
    gy, gx = np.gradient(h * S * 1.0)
    # light from the north-west
    lx, ly, lz = -0.6, -0.6, 0.55
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    nx, ny = -gx * nz, -gy * nz
    lum = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
    lum = 0.55 + 0.6 * lum
    stops = [
        (-6, (120, 112, 92)),
        (-1, (132, 128, 100)),
        (1, (96, 128, 78)),
        (10, (110, 138, 84)),
        (24, (128, 148, 92)),
        (40, (146, 150, 108)),
        (60, (138, 132, 120)),
        (100, (128, 128, 130)),
        (150, (170, 168, 165)),
        (190, (220, 228, 238)),
    ]
    rgb = np.zeros(h.shape + (3,), dtype=np.float32)
    hs = np.array([s[0] for s in stops], dtype=np.float32)
    for c in range(3):
        rgb[..., c] = np.interp(h, hs, np.array([s[1][c] for s in stops], dtype=np.float32))
    rgb *= lum[..., None]
    # contours every 4 studs, bold every 20
    c4 = np.floor(h / 4)
    e4 = (c4 != np.roll(c4, 1, 0)) | (c4 != np.roll(c4, 1, 1))
    c20 = np.floor(h / 20)
    e20 = (c20 != np.roll(c20, 1, 0)) | (c20 != np.roll(c20, 1, 1))
    rgb[e4] *= 0.82
    rgb[e20] *= 0.6
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- drawing helpers

def text(d, xy, s, size=15, fill=(255, 255, 255), stroke=(20, 20, 24), bold=True, anchor="mm", italic=False, sw=3):
    d.text(xy, s, font=font(size, bold, italic), fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


def dashed(d, pts, fill, width, dash=10, gap=7):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        L = math.hypot(x2 - x1, y2 - y1)
        if L == 0:
            continue
        n = int(L // (dash + gap)) + 1
        for i in range(n):
            a = i * (dash + gap) / L
            b = min(1, (i * (dash + gap) + dash) / L)
            d.line((x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b), fill=fill, width=width)


def polyline_len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def point_at(pts, t):
    L = polyline_len(pts) * t
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if L <= seg and seg > 0:
            f = L / seg
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), math.atan2(b[1] - a[1], b[0] - a[0])
        L -= seg
    a, b = pts[-2], pts[-1]
    return b, math.atan2(b[1] - a[1], b[0] - a[0])


def arrowhead(d, tip, ang, size, fill, outline=None):
    pts = [
        tip,
        (tip[0] - size * math.cos(ang - 0.45), tip[1] - size * math.sin(ang - 0.45)),
        (tip[0] - size * 0.6 * math.cos(ang), tip[1] - size * 0.6 * math.sin(ang)),
        (tip[0] - size * math.cos(ang + 0.45), tip[1] - size * math.sin(ang + 0.45)),
    ]
    d.polygon(pts, fill=fill, outline=outline)


def tree(d, x, y, r, rng, dark=False):
    base = (36, 68, 47) if not dark else (28, 54, 38)
    j = rng.randint(-8, 8)
    col = (base[0] + j, base[1] + j, base[2] + j)
    d.ellipse((x - r + 1.5, y - r + 2.5, x + r + 1.5, y + r + 2.5), fill=(20, 30, 24))
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    d.ellipse((x - r * 0.5, y - r * 0.6, x + r * 0.1, y - r * 0.05), fill=(col[0] + 18, col[1] + 22, col[2] + 16))


def in_poly(x, z, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, zi = pts[i]
        xj, zj = pts[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


# ---------------------------------------------------------------- main render

ROAD = {
    "main": ((126, 120, 112), (70, 64, 58), 18),
    "lane": ((150, 132, 104), (88, 74, 58), 10),
    "path": ((176, 156, 120), None, 5),
    "trakt": ((150, 132, 104), (88, 74, 58), 16),
}
KIND_FILL = {
    "ok": ((242, 193, 78), (60, 40, 10)),  # accepted model (owner 100 / krytyk >= 4)
    "new": ((232, 106, 74), (60, 16, 10)),  # new model to make
    "gen": ((150, 70, 52), (50, 24, 18)),  # generator building, kept or redrawn
    "yard": ((214, 196, 150), (90, 70, 40)),  # class training yard / square
}


def render(spec, out_path):
    rng = random.Random(spec.get("seed", 5))
    h = heights(spec)
    img = shade_terrain(h)
    d = ImageDraw.Draw(img, "RGBA")

    # fields outside the wall
    for f in spec.get("fields", []):
        col = f[1]
        d.polygon(PP(f[0]), fill=col + (110,))
        pts = PP(f[0])
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)), 6):
            d.line((min(xs), yy, max(xs), yy), fill=(0, 0, 0, 0))

    # cliffs (hatched drops) and rock faces
    for c in spec.get("cliffs", []):
        pts = PP(c)
        d.line(pts, fill=(58, 52, 50, 255), width=5, joint="curve")
        for i in range(0, int(polyline_len(pts)), 9):
            (px, py), a = point_at(pts, i / max(1, polyline_len(pts)))
            nx, ny = -math.sin(a), math.cos(a)
            d.line((px, py, px + nx * 9, py + ny * 9), fill=(58, 52, 50, 200), width=2)

    # water
    for r in spec.get("rivers", []):
        pts = PP(r["pts"])
        w = int(r["w"] * S)
        d.line(pts, fill=(167, 158, 134, 255), width=w + int(8 * S), joint="curve")
        d.line(pts, fill=(23, 88, 95, 255), width=w, joint="curve")
        d.line(pts, fill=(34, 104, 112, 255), width=max(1, w // 6), joint="curve")
    for lk in spec.get("lakes", []):
        d.polygon(PP(lk["pts"]), fill=(23, 88, 95, 255), outline=(167, 158, 134, 255), width=int(5 * S))
    for isl in spec.get("islands", []):
        d.polygon(PP(isl), fill=(118, 116, 108), outline=(58, 52, 50), width=4)
    for wf in spec.get("waterfalls", []):
        x, y = P(*wf[0])
        for i in range(5):
            d.line((x - 8 + i * 4, y - 14, x - 8 + i * 4, y + 10), fill=(220, 240, 255, 230), width=2)
        text(d, (x, y + 22), wf[1], 13, fill=(200, 235, 255))

    # plazas
    for pz in spec.get("plazas", []):
        col = pz.get("col", (185, 174, 150))
        d.polygon(PP(pz["pts"]), fill=col + (255,), outline=(110, 100, 86, 255), width=2)

    for f in spec.get("fountains", []):
        px, py = P(f[0], f[1])
        r = f[2] * S
        d.ellipse((px - r, py - r, px + r, py + r), fill=(167, 164, 157), outline=(70, 66, 60), width=2)
        r *= 0.65
        d.ellipse((px - r, py - r, px + r, py + r), fill=(40, 120, 130))

    # roads (casing then fill)
    roads = spec.get("roads", [])
    for kind in ("trakt", "main", "lane"):
        for r in roads:
            if r["kind"] != kind:
                continue
            fill, case, w = ROAD[kind]
            if case:
                d.line(PP(r["pts"]), fill=case + (255,), width=int(w * S) + 4, joint="curve")
    for kind in ("trakt", "main", "lane"):
        for r in roads:
            if r["kind"] != kind:
                continue
            fill, case, w = ROAD[kind]
            d.line(PP(r["pts"]), fill=fill + (255,), width=int(w * S), joint="curve")
            for p in PP(r["pts"]):
                rr = w * S / 2
                d.ellipse((p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr), fill=fill + (255,))
    for r in roads:
        if r["kind"] == "path":
            dashed(d, PP(r["pts"]), (196, 176, 136, 255), int(ROAD["path"][2] * S) + 1, 7, 5)

    # stairs
    for st in spec.get("stairs", []):
        pts = PP(rect_pts(*st))
        d.polygon(pts, fill=(190, 182, 166, 255), outline=(90, 84, 76, 255))
        x, z, w, dd = st[0], st[1], st[2], st[3]
        ang = st[4] if len(st) > 4 else 0
        n = int(max(w, dd) / 3)
        for i in range(1, n):
            if dd >= w:
                a = rect_pts(x, z - dd / 2 + dd * i / n, w, 0.01, ang)
            else:
                a = rect_pts(x - w / 2 + w * i / n, z, 0.01, dd, ang)
            d.line(PP(a[:2]) if dd >= w else PP([a[0], a[3]]), fill=(110, 104, 96, 255), width=1)

    # bridges
    for b in spec.get("bridges", []):
        x, z, ln, w, ang, name = b
        pts = PP(rect_pts(x, z, ln, w, ang))
        d.polygon(pts, fill=(160, 150, 132, 255), outline=(50, 44, 38, 255), width=2)
        if name:
            px, py = P(x, z)
            text(d, (px, py - w * S / 2 - 12), name, 12, fill=(230, 225, 210))

    # retaining walls
    for rw in spec.get("retaining", []):
        d.line(PP(rw), fill=(70, 68, 66, 255), width=4, joint="curve")
        d.line(PP(rw), fill=(150, 146, 138, 255), width=2, joint="curve")

    # tunnels
    for tn in spec.get("tunnels", []):
        pts = PP(tn["pts"])
        dashed(d, pts, (30, 26, 24, 255), int(14 * S) + 2, 8, 4)
        dashed(d, pts, (255, 179, 92, 255), 2, 4, 8)
        for p in (pts[0], pts[-1]):
            d.ellipse((p[0] - 8, p[1] - 8, p[0] + 8, p[1] + 8), fill=(20, 18, 16, 255), outline=(255, 179, 92, 255), width=2)
        mid, _ = point_at(pts, 0.5)
        text(d, (mid[0], mid[1] - 16), tn["name"], 13, fill=(255, 210, 150))

    # houses (auto fill along streets)
    occ = Image.new("L", (SIZE, SIZE), 0)
    od = ImageDraw.Draw(occ)
    for r in roads:
        w = ROAD[r["kind"]][2] + 3
        od.line(PP(r["pts"]), fill=255, width=int(w * S), joint="curve")
    for pz in spec.get("plazas", []):
        od.polygon(PP(pz["pts"]), fill=255)
    for r in spec.get("rivers", []):
        od.line(PP(r["pts"]), fill=255, width=int((r["w"] + 14) * S))
    for lk in spec.get("lakes", []):
        od.polygon(PP(lk["pts"]), fill=255, outline=255, width=int(10 * S))
    for b in spec["buildings"]:
        m = b.get("margin", 6)
        od.polygon(PP(rect_pts(b["x"], b["z"], b["w"] + m * 2, b["d"] + m * 2, b.get("ang", 0))), fill=255)
    for zone in spec.get("keepout", []):
        od.polygon(PP(zone), fill=255)
    for c in spec.get("cliffs", []) + spec.get("retaining", []):
        od.line(PP(c), fill=255, width=int(8 * S))
    for st in spec.get("stairs", []):
        od.polygon(PP(rect_pts(*st)), fill=255)
    od.line(PP(spec["wall"] + [spec["wall"][0]]), fill=255, width=int(22 * S))

    districts = spec.get("districts", [])
    houses = []
    for r in roads:
        if r["kind"] not in ("main", "lane") or r.get("nohouses"):
            continue
        pts = r["pts"]
        hw = ROAD[r["kind"]][2] / 2
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1:
                continue
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -uz, ux
            ang = math.degrees(math.atan2(uz, ux))
            for side in (-1, 1):
                for row in (0, 1):
                    t = rng.uniform(0, 6)
                    while t < L - 6:
                        w = rng.choice((12, 13, 14, 15, 16, 18))
                        dd = rng.choice((11, 12, 13, 14))
                        off = hw + 3 + dd / 2 + row * (dd + 5)
                        cx = a[0] + ux * (t + w / 2) + nx * off * side
                        cz = a[1] + uz * (t + w / 2) + nz * off * side
                        t += w + rng.choice((0, 0, 1, 2, 4))
                        ok = any(in_poly(cx, cz, dz) for dz in districts)
                        if not ok:
                            continue
                        rp = rect_pts(cx, cz, w + 2, dd + 2, ang)
                        bad = False
                        for (qx, qz) in rp + [(cx, cz)]:
                            px, py = P(qx, qz)
                            if not (0 <= px < SIZE and 0 <= py < SIZE) or occ.getpixel((int(px), int(py))) > 0:
                                bad = True
                                break
                        if bad:
                            continue
                        od.polygon(PP(rect_pts(cx, cz, w + 3, dd + 3, ang)), fill=255)
                        houses.append(rect_pts(cx, cz, w, dd, ang))
    for hp in houses:
        pts = PP(hp)
        sh = [(p[0] + 2, p[1] + 2) for p in pts]
        d.polygon(sh, fill=(20, 20, 20, 140))
        roof = rng.choice(((142, 58, 42), (96, 70, 60), (75, 80, 92), (120, 66, 50)))
        d.polygon(pts, fill=roof + (255,), outline=(40, 28, 24, 255))

    # forests and parks (trees avoid occupied ground)
    for fz in spec.get("forests", []):
        pts, dens = fz[0], fz[1]
        dark = fz[2] if len(fz) > 2 else False
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        n = int(poly_area(pts) * dens / 400)
        for _ in range(n):
            x = rng.uniform(min(xs), max(xs))
            z = rng.uniform(min(zs), max(zs))
            if not in_poly(x, z, pts):
                continue
            px, py = P(x, z)
            if not (0 <= px < SIZE and 0 <= py < SIZE) or occ.getpixel((int(px), int(py))) > 0:
                continue
            tree(d, px, py, rng.uniform(4, 8) * (1.2 if dark else 1.0), rng, dark)
    for t in spec.get("trees", []):
        px, py = P(t[0], t[1])
        tree(d, px, py, t[2] * S, rng)

    # wall
    wall = spec["wall"]
    wp = PP(spec["wall_line"]) if spec.get("wall_line") else PP(wall + [wall[0]])
    gaps = spec.get("wall_gaps", [])
    d.line(wp, fill=(40, 38, 38, 255), width=int(9 * S) + 3, joint="curve")
    d.line(wp, fill=(142, 140, 136, 255), width=int(9 * S) - 1, joint="curve")
    for g in gaps:  # natural walls (cliff) where no masonry is needed
        dashed(d, PP(g), (58, 52, 50, 255), int(9 * S) + 4, 6, 3)
    for i, (x, z) in enumerate(spec.get("wall_line") or wall):
        px, py = P(x, z)
        r = 9 * S
        d.ellipse((px - r, py - r, px + r, py + r), fill=(110, 108, 104, 255), outline=(30, 28, 28, 255), width=2)

    # gates
    for g in spec["gates"]:
        px, py = P(g["x"], g["z"])
        ang = math.radians(g["ang"])
        pts = PP(rect_pts(g["x"], g["z"], 34, 22, g["ang"]))
        d.polygon(pts, fill=(60, 56, 54, 255), outline=(255, 179, 92, 255), width=2)
        ox, oy = math.cos(ang), math.sin(ang)
        tx, ty = px + ox * g.get("lab", 70), py + oy * g.get("lab", 70)
        text(d, (tx, ty), g["name"], 15, fill=(255, 214, 150))
        if g.get("to"):
            text(d, (tx, ty + 17), g["to"], 12, fill=(235, 230, 215), bold=False)

    # buildings
    for b in spec["buildings"]:
        fill, line = KIND_FILL[b["kind"]]
        pts = PP(rect_pts(b["x"], b["z"], b["w"], b["d"], b.get("ang", 0)))
        sh = [(p[0] + 4, p[1] + 4) for p in pts]
        d.polygon(sh, fill=(10, 10, 14, 120))
        alpha = 235 if b["kind"] != "yard" else 200
        d.polygon(pts, fill=fill + (alpha,), outline=line + (255,), width=2)
        if b["kind"] == "new":
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)) + 1, int(max(ys)) + 1
            lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            for k in range(-(y1 - y0), x1 - x0, 7):
                ld.line((k, y1 - y0, k + (y1 - y0), 0), fill=(120, 36, 22, 200), width=2)
            m = Image.new("L", lay.size, 0)
            ImageDraw.Draw(m).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=255)
            img.paste(lay, (x0, y0), Image.composite(lay.getchannel("A"), Image.new("L", lay.size, 0), m))
            d.polygon(pts, outline=line + (255,), width=2)
        if b.get("front"):
            fx, fz = b["front"]
            hw = b["w"] / 2 if fx else b["d"] / 2
            tip = P(b["x"] + fx * (b["w"] / 2 + 7), b["z"] + fz * (b["d"] / 2 + 7))
            arrowhead(d, tip, math.atan2(fz, fx), 11, (255, 255, 255, 230), (30, 30, 30, 255))
        if b.get("dot"):  # landmark star
            px, py = P(b["x"], b["z"])
            r = 6
            star = []
            for k in range(10):
                rr = r if k % 2 == 0 else r * 0.45
                a = -math.pi / 2 + k * math.pi / 5
                star.append((px + rr * math.cos(a), py + rr * math.sin(a)))
            d.polygon(star, fill=(255, 179, 92, 255), outline=(40, 20, 0, 255))
    for b in spec["buildings"]:
        if not b.get("label"):
            continue
        px, py = P(b["x"], b["z"])
        lx, ly = b.get("lab", (0, 0))
        col = (255, 236, 190) if b["kind"] == "ok" else ((255, 196, 180) if b["kind"] == "new" else (255, 255, 255))
        lines = b["label"].split("\n")
        for i, s in enumerate(lines):
            text(d, (px + lx * S, py + ly * S + i * 16 - (len(lines) - 1) * 8), s, 14, fill=col)

    # area labels (districts, heights)
    for lab in spec.get("labels", []):
        x, z, s = lab[0], lab[1], lab[2]
        size = lab[3] if len(lab) > 3 else 20
        col = lab[4] if len(lab) > 4 else (250, 246, 230)
        text(d, P(x, z), s, size, fill=col, italic=size >= 18, sw=3 if size < 18 else 4)
    for hl in spec.get("hlabels", []):  # height tags
        px, py = P(hl[0], hl[1])
        s = f"y {hl[2]}"
        f = font(12, True)
        tw = d.textlength(s, font=f)
        d.rounded_rectangle((px - tw / 2 - 4, py - 9, px + tw / 2 + 4, py + 9), 4, fill=(20, 26, 40, 210), outline=(180, 190, 210, 255))
        d.text((px, py), s, font=f, fill=(220, 230, 245), anchor="mm")

    # view cones
    for i, v in enumerate(spec.get("views", [])):
        x, z, ang, fov, rng_, name = v
        px, py = P(x, z)
        a0 = math.radians(ang - fov / 2)
        a1 = math.radians(ang + fov / 2)
        R = rng_ * S
        pts = [(px, py)]
        for k in range(13):
            a = a0 + (a1 - a0) * k / 12
            pts.append((px + R * math.cos(a), py + R * math.sin(a)))
        d.polygon(pts, fill=(255, 220, 140, 40), outline=(255, 220, 140, 200))
        d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=(30, 34, 54, 255), outline=(255, 220, 140, 255), width=2)
        d.text((px, py), f"W{i + 1}", font=font(10, True), fill=(255, 230, 170), anchor="mm")

    # player route
    route = spec.get("route")
    if route:
        for br in route.get("branches", []):
            bp = PP(br)
            dashed(d, bp, (20, 16, 40, 230), 7, 12, 6)
            dashed(d, bp, (120, 210, 255, 255), 3, 12, 6)
            arrowhead(d, bp[-1], math.atan2(bp[-1][1] - bp[-2][1], bp[-1][0] - bp[-2][0]), 12, (120, 210, 255, 255), (20, 16, 40, 255))
        pts = PP(route["pts"])
        d.line(pts, fill=(20, 16, 40, 230), width=9, joint="curve")
        d.line(pts, fill=(120, 210, 255, 255), width=5, joint="curve")
        L = polyline_len(pts)
        k = 60
        while k < L:
            (ax, ay), a = point_at(pts, k / L)
            arrowhead(d, (ax + 7 * math.cos(a), ay + 7 * math.sin(a)), a, 14, (120, 210, 255, 255), (20, 16, 40, 255))
            k += 110
        arrowhead(d, pts[-1], math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]), 22, (120, 210, 255, 255), (20, 16, 40, 255))
        for n, (x, z) in enumerate(route["stops"]):
            px, py = P(x, z)
            d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=(120, 210, 255, 255), outline=(20, 16, 40, 255), width=2)
            d.text((px, py), str(n + 1), font=font(12, True), fill=(10, 14, 30), anchor="mm")
    sp = spec.get("spawn")
    if sp:
        px, py = P(*sp)
        d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=(90, 255, 140, 255), outline=(10, 40, 20, 255), width=3)
        text(d, (px + 4, py + 22), "SPAWN", 13, fill=(140, 255, 170))

    # ---- panels
    # title
    d.rectangle((0, 0, SIZE, 74), fill=(16, 20, 34, 225))
    text(d, (24, 24), spec["title"], 30, fill=(255, 214, 150), anchor="lm", sw=0)
    text(d, (24, 56), spec["subtitle"], 15, fill=(215, 222, 238), anchor="lm", bold=False, sw=0)
    area = poly_area(spec["wall"])
    s = f"w murach {area / 1000:.0f} tys. st²  =  {area / CURRENT_WALL_AREA:.1f}× obecnego miasta"
    text(d, (SIZE - 24, 24), s, 16, fill=(255, 236, 190), anchor="rm", sw=0)
    bb = spec["wall"]
    s2 = f"obrys {max(p[0] for p in bb) - min(p[0] for p in bb):.0f} × {max(p[1] for p in bb) - min(p[1] for p in bb):.0f} st. (dziś 618 × 620)"
    text(d, (SIZE - 24, 54), s2, 14, fill=(215, 222, 238), anchor="rm", bold=False, sw=0)

    # route steps (bottom-left)
    if route:
        steps = route["steps"]
        hgt = 34 + 19 * len(steps)
        x0, y0 = 14, SIZE - hgt - 14
        d.rounded_rectangle((x0, y0, x0 + 520, y0 + hgt), 10, fill=(16, 20, 34, 225), outline=(120, 210, 255, 255), width=2)
        text(d, (x0 + 14, y0 + 17), "Droga gracza od spawnu", 16, fill=(140, 220, 255), anchor="lm", sw=0)
        for i, s in enumerate(steps):
            d.text((x0 + 16, y0 + 38 + i * 19), f"{i + 1}. {s}", font=font(13), fill=(230, 234, 244), anchor="lm")

    # legend + views (bottom-right)
    leg = [
        ("ok", "model przyjęty (w skali z box)"),
        ("new", "nowy model do zrobienia"),
        ("gen", "budynek z generatora / domy"),
        ("yard", "plac / plac szkoleniowy"),
    ]
    views = spec.get("views", [])
    hgt = 30 + 20 * len(leg) + 20 * 4 + 22 + 19 * len(views)
    x0, y0 = SIZE - 540, SIZE - hgt - 14
    d.rounded_rectangle((x0, y0, SIZE - 14, y0 + hgt), 10, fill=(16, 20, 34, 225), outline=(255, 214, 150, 255), width=2)
    y = y0 + 16
    for k, s in leg:
        fill, line = KIND_FILL[k]
        d.rectangle((x0 + 14, y - 7, x0 + 34, y + 7), fill=fill, outline=line)
        d.text((x0 + 44, y), s, font=font(13), fill=(230, 234, 244), anchor="lm")
        y += 20
    d.line((x0 + 14, y, x0 + 34, y), fill=(120, 210, 255), width=5)
    d.text((x0 + 44, y), "droga gracza   ★ punkt orientacyjny   ▲ front", font=font(13), fill=(230, 234, 244), anchor="lm")
    y += 20
    d.line((x0 + 14, y, x0 + 34, y), fill=(142, 140, 136), width=7)
    d.text((x0 + 44, y), "mur z basztami   ▬ ▬ urwisko zamiast muru", font=font(13), fill=(230, 234, 244), anchor="lm")
    y += 20
    d.line((x0 + 14, y, x0 + 34, y), fill=(150, 146, 138), width=3)
    d.text((x0 + 44, y), "mur oporowy / taras,  warstwice co 4 st. (gruba co 20)", font=font(13), fill=(230, 234, 244), anchor="lm")
    y += 20
    dashed(d, [(x0 + 14, y), (x0 + 34, y)], (30, 26, 24), 8, 5, 3)
    d.text((x0 + 44, y), "tunel     - - ścieżka     W1 widok (stożek)", font=font(13), fill=(230, 234, 244), anchor="lm")
    y += 24
    d.text((x0 + 14, y), "Widoki „wow”", font=font(14, True), fill=(255, 214, 150), anchor="lm")
    y += 19
    for i, v in enumerate(views):
        d.text((x0 + 14, y), f"W{i + 1} {v[5]}", font=font(12), fill=(230, 234, 244), anchor="lm")
        y += 19

    # scale bar + north
    x0, y0 = 20, 96
    d.rounded_rectangle((x0 - 8, y0 - 14, x0 + 100 * S + 70, y0 + 24), 6, fill=(16, 20, 34, 200))
    d.line((x0, y0, x0 + 100 * S, y0), fill=(255, 255, 255), width=4)
    for k in range(0, 101, 25):
        d.line((x0 + k * S, y0 - 5, x0 + k * S, y0 + 5), fill=(255, 255, 255), width=2)
    d.text((x0 + 100 * S + 8, y0), "100 st.", font=font(13, True), fill=(255, 255, 255), anchor="lm")
    d.text((x0, y0 + 14), "N ↑   1 st. ≈ 0,28 m; postać 5,5 st.", font=font(11), fill=(220, 226, 240), anchor="lm")

    img.convert("RGB").save(out_path, optimize=True)
    return area
