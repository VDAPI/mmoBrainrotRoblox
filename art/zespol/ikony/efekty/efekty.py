"""13 kafelkow stanow (effect_*): symbol malowany swiatlem i metalem na prawie czarnym tle.
   python efekty.py [nazwa ...]   -> /tmp/ikony/efekty/tylko_2d/efekty/effect_<kind>.png (512x512)"""
import math
import os
import sys

from malarz import *  # noqa: F403

OUT = os.environ.get("OUT_EFEKTY", "/tmp/ikony/efekty/tylko_2d/efekty")


def solid(m, close=9):
    """Pelna sylwetka symbolu (bez przerw), warstwa pod wypuklym rysunkiem."""
    b = blur(m, close) > 0.42
    return blur(ndi.binary_fill_holes(b).astype(np.float32), 1.2)


def union(*ms):
    out = ms[0]
    for m in ms[1:]:
        out = np.maximum(out, m)
    return out


def chain(points, link=34, w=9):
    """Lancuch wzdluz lamanej: na przemian ogniwa z przodu (pierscien) i z boku (precik)."""
    face, side = [], []
    pts = [np.array(p, float) for p in points]
    dist = 0.0
    flat = []
    for a, b in zip(pts, pts[1:]):
        L = np.hypot(*(b - a))
        n = int(L)
        flat += [(a + (b - a) * i / n, math.atan2(*(b - a)[::-1])) for i in range(n)]
    step = int(link * 0.72)
    for i, k in enumerate(range(step // 2, len(flat), step)):
        (x, y), t = flat[k]
        (face if i % 2 == 0 else side).append((x, y, t))
        dist += 1

    def link_mask(items, fr):
        body = ""
        for x, y, t in items:
            g = f'transform="translate({x:.1f} {y:.1f}) rotate({math.degrees(t):.1f})"'
            if fr:
                body += (f'<rect x="{-link / 2}" y="{-link * 0.33}" width="{link}" height="{link * 0.66}" rx="{link * 0.33}" '
                         f'fill="none" stroke="#fff" stroke-width="{w}" {g}/>')
            else:
                body += f'<rect x="{-link / 2}" y="{-w * 0.62}" width="{link}" height="{w * 1.24}" rx="{w * 0.6}" {g}/>'
        return path_mask(body)

    return link_mask(side, False), link_mask(face, True)


def lay_chain(p, points, stops, link=34, w=9, rim=None, **kw):
    for m in chain(points, link, w):
        p.lay(m, stops, outline=2.5, depth=w * 0.55, rim=rim, rough=0.3, **kw)


# ---------------------------------------------------------------------------------------------- zle (czerwien, fiolet)
def anchor():
    v = "#8a3cff"
    p = Plotno(tint="#5a1cc0", amount=0.8, seed=11)
    m = sym("lorc/anchor", 256, 262, 400, rot=45)
    p.glow(m, v, r=(10, 34, 70), k=(0.5, 0.6, 0.5))
    p.wisps(m, "#7a2cf0", seed=21, reach=100, k=1.5, hot="#e0b8ff")
    lay_chain(p, [(420, -20), (392, 90), (300, 118), (256, 62)], IRON, 46, 11, rim="#b070ff")
    p.lay(m, STEEL, depth=17, seed=5, rim="#b46cff", rim_k=1.3, rough=0.5, wear=0.9)
    lay_chain(p, [(256, 70), (190, 150), (236, 236), (330, 290), (300, 372), (180, 420), (60, 540)], IRON, 46, 11,
              rim="#b070ff")
    crack = ridges(61, 70, 16, 50) * blur(m, 1)
    p.add("#a040ff", crack * 1.1 + blur(crack, 4) * 0.9 * m)
    p.sparks("#a050ff", 46, 31, r=(90, 250), streak=3)
    return p.image()


def cell():
    v = "#9a4cff"
    p = Plotno(tint="#3a1a70", amount=0.6, seed=14)
    core = np.exp(-(((XX - 256) / 105) ** 2 + ((YY - 268) / 150) ** 2))
    p.add("#7a34f0", core * 1.5)
    p.add("#d8a8ff", core ** 3 * 0.9)
    fig = path_mask('<path d="M256 150 C228 154 216 186 220 218 C186 232 170 268 170 312 L160 412 L352 412 L342 312 C342 268 326 232 292 218 C296 186 284 154 256 150Z"/>')
    p.glow(fig, "#c890ff", r=(4, 12, 26), k=(0.5, 0.5, 0.4))
    p.over("#0a0410", blur(fig, 1.2), 0.94)
    p.wisps(fig, v, seed=23, reach=70, k=1.0, hot="#e8ccff")
    bars = path_mask("".join(f'<path d="M{x} 74 Q{x + (x - 256) * 0.16:.0f} 250 {x} 436" fill="none" stroke="#fff" stroke-width="19"/>'
                             for x in (134, 195, 256, 317, 378)))
    hoop = path_mask('<path d="M112 254 Q256 290 400 254" fill="none" stroke="#fff" stroke-width="20"/>')
    p.lay(bars, IRON, depth=10, seed=6, rim="#b878ff", rim_k=1.4, rough=0.4, wear=0.8)
    p.lay(hoop, IRON, depth=10, seed=7, rim="#b878ff", rim_k=1.2, rough=0.4)
    plate = path_mask('<path d="M92 402 L420 402 L444 452 L68 452Z"/><path d="M256 26 C330 30 398 60 424 104 L88 104 C114 60 182 30 256 26Z"/>'
                      '<path d="M92 402 L420 402 L420 414 L92 414Z"/>')
    p.lay(plate, IRON, depth=16, seed=8, rim="#a868ff", rim_k=1.2, rough=0.6, wear=1)
    studs = union(*[disc(x, 255 + 13 - abs(x - 256) * 0.075, 12) for x in (134, 195, 256, 317, 378)],
                  *[disc(x, 427, 8) for x in (120, 188, 256, 324, 392)], *[disc(x, 86, 8) for x in (130, 193, 256, 319, 382)])
    p.lay(studs, STEEL, depth=9, outline=2, rim="#c890ff")
    lock = path_mask('<path d="M222 254 L290 254 L290 306 Q256 330 222 306Z"/>')
    p.lay(lock, IRON, depth=11, seed=3, rim="#c890ff")
    key = union(disc(256, 280, 8), path_mask('<path d="M252 282 L260 282 L264 302 L248 302Z"/>'))
    p.over("#000000", key)
    p.glow(key, "#c060ff", r=(2, 7, 16), k=(1.2, 1.0, 0.6))
    p.sparks("#a050ff", 40, 33, r=(170, 260))
    return p.image()


def challenged():
    p = Plotno(tint="#a01408", amount=0.75, seed=9)
    ring_m = ring(256, 256, 186, 12)
    p.rays("#ff4020", n=18, seed=4, r0=60, r1=300, k=0.5)
    p.flames(ring_m * (0.5 + 0.5 * fbm(5, 30, 2)), [(0, "#100000"), (0.2, "#6a0604"), (0.45, "#e02408"), (0.7, "#ff7a28"), (0.88, "#ffd080"), (1, "#fff4d8")],
             seed=12, height=88, turb=40, k=1.0)
    p.glow(ring_m, "#ff2a10", r=(4, 14, 40), k=(0.8, 0.8, 0.7))
    for flip, seed in ((False, 4), (True, 8)):
        rot = 45 if not flip else -45
        g = f'transform="translate(256 262) rotate({rot})"'
        blade = path_mask(f'<g {g}><path d="M-23 92 L-19 -188 L0 -244 L19 -188 L23 92Z"/></g>')
        full = path_mask(f'<g {g}><path d="M0 92 L0 -244 L19 -188 L23 92Z"/></g>')
        p.lay(blade, STEEL, depth=15, seed=seed, rough=0.35, rim="#ff5a30", rim_k=1.5, contrast=1.15)
        p.over("#10141c", full * (0.42 if not flip else 0.3))
        fuller = path_mask(f'<g {g}><path d="M-3 84 L-2 -170 L2 -170 L3 84Z"/></g>')
        p.over("#0b0d14", fuller, 0.7)
        guard = path_mask(f'<g {g}><path d="M-74 84 Q-40 100 0 88 Q40 100 74 84 Q82 106 66 116 Q30 112 0 120 Q-30 112 -66 116 Q-82 106 -74 84Z"/></g>')
        grip = path_mask(f'<g {g}><path d="M-11 112 L11 112 L10 186 L-10 186Z"/></g>')
        pom = path_mask(f'<g {g}><circle cx="0" cy="198" r="20"/></g>')
        p.lay(grip, metal_stops("#5a3018"), depth=9, seed=seed, rough=1.2)
        p.lay(guard, GOLD, depth=12, seed=seed, rim="#ff5a30", rim_k=0.9)
        p.lay(pom, GOLD, depth=16, seed=seed, rim="#ff5a30", rim_k=0.9)
    p.star(256, 176, 120, "#ff7a30", 1.0, 3.2)
    p.sparks("#ff5a18", 70, 5, r=(40, 250), streak=9, size=(1, 2.6))
    return p.image()


def exposedCrit():
    """Fatum: zniwiarz z kosa, kazdy cios w niego jest ciezszy."""
    p = Plotno(tint="#b0101c", amount=0.7, seed=17, centre=(270, 230))
    p.rays("#ff2030", 262, 200, 16, 8, 90, 330, 0.35)
    blade = path_mask('<path d="M128 96 C210 18 372 8 484 128 C392 76 250 78 142 138Z"/>')
    haft = path_mask('<path d="M112 84 L136 74 L160 168 L196 500 L172 500 L138 172Z"/>')
    cloak = path_mask('<path d="M274 84 C194 92 154 176 148 262 C140 350 92 416 62 520 L470 520 C446 420 404 346 398 262 C392 170 352 92 274 84Z"/>')
    p.glow(cloak, "#e01828", r=(12, 36, 80), k=(0.6, 0.6, 0.5))
    p.wisps(cloak, "#d01424", seed=41, reach=110, k=1.1, hot="#ff9088")
    folds = (np.sin((XX - 272) * 0.075 / (0.35 + YY / 620) + (fbm(3, 90, 3) - 0.5) * 5) * 7) * smooth(YY, 230, 360)
    p.lay(cloak, [(0, "#050306"), (0.3, "#120c14"), (0.55, "#2a1c26"), (0.78, "#5e3a42"), (1, "#c07a70")], depth=46, seed=12,
          rough=0.15, bump=folds, rim="#ff2a30", rim_k=1.5, spec=0.35)
    face = path_mask('<path d="M274 138 C226 142 202 194 208 246 C216 298 248 328 274 336 C300 328 332 298 340 246 C346 194 322 142 274 138Z"/>')
    p.over("#020102", blur(face, 5), 1.15)
    skull = sym("lorc/broken-skull", 274, 248, 132)
    p.over(np.broadcast_to(rgb("#7a1a1c"), (S, S, 3)) * fbm(8, 40, 3)[..., None], blur(solid(skull, 6), 5) * 0.55)
    for x, r in ((248, 0.28), (300, -0.28)):
        dx, dy = XX - x, YY - 236
        u, w = dx * math.cos(r) + dy * math.sin(r), -dx * math.sin(r) + dy * math.cos(r)
        e = np.clip(1.25 - (u / 19) ** 2 - (w / 8) ** 2, 0, 1)
        p.add("#ff2a18", e * 2.4 + blur(e, 7) * 2.6 + blur(e, 20) * 2.4)
        p.add("#fff0c0", e ** 2 * 1.8)
    p.lay(haft, metal_stops("#5a3a2a"), depth=11, seed=3, rim="#ff3030", rim_k=1.0, rough=1)
    p.glow(blade, "#ff2030", r=(6, 20), k=(0.7, 0.6))
    p.lay(blade, STEEL, depth=17, seed=4, rim="#ff4038", rim_k=1.5, contrast=1.2, wear=0.8)
    p.star(450, 106, 60, "#ff5040", 0.8, 2)
    p.sparks("#ff3018", 56, 6, r=(130, 260), up=True, streak=5)
    return p.image()


def fear():
    """Strach: krzyczaca zjawa z dymu."""
    p = Plotno(tint="#5a18b0", amount=0.9, seed=22)
    head = path_mask('<path d="M256 44 C166 44 124 112 130 190 C134 238 156 262 164 306 C172 376 206 464 256 470 C306 464 340 376 348 306 C356 262 378 238 382 190 C388 112 346 44 256 44Z"/>')
    n1, n2 = (fbm(31, 60, 3) - 0.5), (fbm(32, 60, 3) - 0.5)
    head = warp(head, n1 * 20, n2 * 20)
    p.rays("#7a30ff", 256, 220, 22, 9, 120, 350, 0.4)
    p.glow(head, "#7a2cff", r=(12, 40, 80), k=(0.7, 0.6, 0.5))
    p.wisps(head, "#7828f0", seed=51, reach=120, k=1.7, hot="#dcb4ff")
    tail = np.clip(sum(warp(head, n1 * 90, np.full((S, S), -k * 14.0, np.float32) + n2 * 60) for k in range(1, 9)) / 8, 0, 1)
    p.add("#5a20d0", tail * 0.6 * (1 - head))
    brow = np.exp(-(((XX - 256) / 105) ** 2 + ((YY - 158) / 26) ** 2)) * 12 + np.exp(-(((XX - 256) / 17) ** 2 + ((YY - 250) / 40) ** 2)) * 14 \
        + sum(np.exp(-(((XX - x) / 30) ** 2 + ((YY - 262) / 22) ** 2)) * 16 for x in (178, 334))
    p.lay(head, [(0, "#0a0318"), (0.25, "#2c1060"), (0.5, "#6c3cc8"), (0.7, "#b48cff"), (0.88, "#ecdcff"), (1, "#ffffff")], depth=64, seed=33,
          rough=0.35, bump=brow, rim="#d8a0ff", rim_k=1.0, spec=0.45, wear=0.9, outline=0)
    holes = path_mask('<path d="M160 182 C164 160 206 158 226 190 C232 218 206 240 184 234 C166 228 156 206 160 182Z"/>'
                      '<path d="M352 182 C348 160 306 158 286 190 C280 218 306 240 328 234 C346 228 356 206 352 182Z"/>'
                      '<path d="M256 290 C218 290 200 330 204 372 C208 416 230 444 256 446 C282 444 304 416 308 372 C312 330 294 290 256 290Z"/>'
                      '<path d="M244 254 L252 236 L254 262Z M268 254 L260 236 L258 262Z"/>')
    holes = warp(holes, n1 * 14, n2 * 14)
    p.over("#1a0638", blur(holes, 7), 1.3)
    p.over("#030108", blur(holes, 2.2), 1.2)
    for x in (197, 315):
        e = np.exp(-(((XX - x) ** 2 + (YY - 202) ** 2) / 60))
        p.add("#ff50e0", e * 2 + blur(e, 8) * 3.5)
        p.add("#ffffff", e ** 2 * 1.6)
    p.add("#a040ff", np.exp(-(((XX - 256) / 34) ** 2 + ((YY - 420) / 30) ** 2)) * 0.6)
    strands = ridges(71, 60, 9, 50) * head * (1 - blur(holes, 2))
    p.add("#a060ff", strands * 0.4)
    p.sparks("#a050ff", 46, 13, r=(160, 256))
    return p.image()


def silence():
    """Uciszenie: usta z kamienia skute lancuchem i klodka."""
    p = Plotno(tint="#5a1cc0", amount=0.85, seed=26)
    up = path_mask('<path d="M46 246 C110 206 164 150 212 150 C232 150 244 164 256 168 C268 164 280 150 300 150 C348 150 402 206 466 246 C400 240 340 258 256 258 C172 258 112 240 46 246Z"/>')
    lo = path_mask('<path d="M46 250 C112 252 172 270 256 270 C340 270 400 252 466 250 C420 316 340 372 256 372 C172 372 92 316 46 250Z"/>')
    m = union(up, lo)
    p.glow(m, "#8a34ff", r=(14, 40, 80), k=(0.6, 0.6, 0.5))
    p.wisps(m, "#7a2cf0", seed=57, reach=130, k=1.6, hot="#e0b8ff")
    lipst = [(0, "#120418"), (0.25, "#3c1050"), (0.5, "#7c2c94"), (0.7, "#bc6cc8"), (0.88, "#f0c0f0"), (1, "#ffffff")]
    creases = np.sin((XX - 256) * 0.22 * (1 + np.abs(XX - 256) / 900) + (fbm(2, 60, 2) - 0.5) * 6) * 2.2
    p.over("#040107", blur(union(m, path_mask('<path d="M46 244 L466 244 L256 284Z"/>')), 5), 1.6)
    p.lay(up, lipst, depth=48, seed=4, bump=creases, rough=0.25, rim="#d880ff", spec=0.8, shade=0.3)
    p.lay(lo, lipst, depth=52, seed=6, bump=creases, rough=0.25, rim="#d880ff", rim_k=1.1, spec=0.9, shade=0.3)
    lay_chain(p, [(-30, 96), (256, 262), (542, 428)], IRON, 60, 15, rim="#b878ff", rim_k=1.2)
    lay_chain(p, [(-30, 428), (256, 262), (542, 96)], IRON, 60, 15, rim="#b878ff", rim_k=1.2)
    sh = path_mask('<path d="M222 262 L222 226 A34 34 0 0 1 290 226 L290 262" fill="none" stroke="#fff" stroke-width="17"/>')
    p.lay(sh, STEEL, depth=9, rim="#c890ff")
    body = path_mask('<path d="M196 252 L316 252 Q324 252 324 262 L320 318 Q292 356 256 360 Q220 356 192 318 L188 262 Q188 252 196 252Z"/>')
    p.lay(body, IRON, depth=17, seed=9, rim="#c080ff", rim_k=1.5, rough=0.5, wear=1)
    key = union(disc(256, 292, 13), path_mask('<path d="M250 294 L262 294 L268 328 L244 328Z"/>'))
    p.over("#04000a", key)
    p.glow(key, "#c050ff", r=(2, 8, 20), k=(1.4, 1.2, 0.8))
    p.sparks("#a050ff", 40, 37, r=(170, 260))
    return p.image()


def torment():
    """Utrapienie: przygasle serce oplecione cierniem, slabsze leczenie."""
    p = Plotno(tint="#3c7a10", amount=0.7, seed=28)
    h = path_mask('<path d="M256 448 C120 350 74 262 84 186 C94 112 184 84 256 160 C328 84 418 112 428 186 C438 262 392 350 256 448Z"/>')
    p.glow(h, "#5cc018", r=(12, 38, 80), k=(0.5, 0.6, 0.5))
    p.wisps(h, "#4c9a14", seed=64, reach=110, k=1.5, hot="#d0ff80")
    p.lay(h, [(0, "#0c0210"), (0.28, "#2c0a38"), (0.52, "#6a1c74"), (0.72, "#b04ab0"), (0.88, "#f0a8e8"), (1, "#ffffff")], depth=74, seed=15, rough=0.5,
          rim="#90ff30", rim_k=0.9, spec=0.9, wear=1)
    crack = ridges(83, 100, 26, 60) * h
    p.over("#060008", crack, 0.9)
    p.add("#8aff20", (crack ** 2 * 0.9 + blur(crack, 5) * 0.8) * h)

    def vine(pts, seed, w=17):
        d = "M" + " ".join(f"{x} {y}" + (" C" if i == 0 else "") for i, (x, y) in enumerate(pts))
        P = [np.array(q, float) for q in pts]
        curve, tang = [], []
        for s in range(0, len(P) - 1, 3):
            a, b, c, e = P[s:s + 4]
            for t in np.linspace(0, 1, 40, endpoint=False):
                curve.append((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e)
        curve = np.array(curve)
        tang = np.gradient(curve, axis=0)
        th = ""
        for j, i in enumerate(range(6, len(curve) - 4, 11)):
            x, y = curve[i]
            a = math.degrees(math.atan2(tang[i][1], tang[i][0])) + (0 if j % 2 else 180)
            th += f'<path transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})" d="M-13 -4 L-1 -40 L13 -4Z"/>'
        return path_mask(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w}" stroke-linecap="round"/>{th}')

    st = [(0, "#060a04"), (0.28, "#1e2a10"), (0.5, "#4c6424"), (0.72, "#96b850"), (0.88, "#dcf0a0"), (1, "#ffffff")]
    for i, pts in enumerate(([(30, 330), (140, 300), (230, 330), (300, 250), (360, 180), (420, 140), (490, 130)],
                             [(36, 150), (120, 190), (190, 180), (260, 250), (330, 320), (400, 330), (480, 380)],
                             [(150, 490), (170, 420), (230, 400), (270, 360), (330, 330), (390, 250), (470, 250)])):
        p.lay(vine(pts, i), st, depth=9, seed=20 + i, rim="#a0ff40", rim_k=1.0, rough=0.7, wear=1)
    p.sparks("#80e020", 44, 39, r=(150, 256))
    return p.image()


# ---------------------------------------------------------------------------------------------- dobre (zloto, blekit)
def embers():
    p = Plotno(tint="#b04008", amount=0.8, seed=30, centre=(256, 330))
    src = disc(256, 380, 160, 60) * smooth(YY, 290, 380) * (0.35 + 0.65 * fbm(7, 44, 3))
    p.glow(src, "#ff6a10", r=(30, 70), k=(0.6, 0.8))
    p.flames(src, FIRE, seed=19, height=370, turb=60, k=1.0)
    p.flames(disc(256, 380, 90, 60) * smooth(YY, 300, 380), FIRE, seed=27, height=300, turb=50, k=0.9)
    rng = np.random.default_rng(5)
    pts = [(256 + rng.normal(0, 92), 398 + abs(rng.normal(0, 34))) for _ in range(28)]
    pts = sorted([(x, y + abs(x - 256) * 0.16, rng.uniform(34, 58)) for x, y in pts], key=lambda q: q[1])
    for i, (x, y, r) in enumerate(pts):
        n = rng.integers(5, 8)
        poly = " L".join(f"{x + r * rng.uniform(0.8, 1.1) * math.cos(t):.1f} {y + r * 0.8 * rng.uniform(0.8, 1.1) * math.sin(t):.1f}"
                         for t in np.sort(rng.uniform(-0.3, 0.3, n) + np.arange(n) * math.tau / n))
        c = path_mask(f'<path d="M{poly}Z"/>')
        p.over("#ff6a10", np.clip(blur(c, 2.2) * 2.2, 0, 1), 0.9)
        p.over(paint(c, [(0, "#0a0402"), (0.3, "#24100a"), (0.55, "#5e2410"), (0.75, "#c8541a"), (0.9, "#ffb050"), (1, "#fff0c0")], depth=r * 0.6,
                     seed=40 + i, rough=1.0, light=(0.0, -0.9), spec=0.3), c)
        cr = ridges(90 + i, 40, 12, 30) * c
        p.add("#ff7a14", cr * 1.5)
    p.glow(src, "#ff7a18", r=(8, 40), k=(0.12, 0.25))
    p.sparks("#ff9a20", 60, 45, 256, 230, r=(20, 230), up=True, streak=5, size=(1, 2.6), hot="#fff0b0")
    return p.image(expo=1.05)


def focus():
    """Skupienie: jastrzebie oko w kregu celowania."""
    p = Plotno(tint="#1450c0", amount=0.8, seed=35)
    p.rays("#ffc040", 256, 256, 12, 5, 130, 330, 0.55)
    for r, w in ((214, 5), (196, 2.5)):
        k = ring(256, 256, r, w)
        p.add("#ffb42c", k * 1.0 + blur(k, 5) * 1.6 + blur(k, 14) * 1.2)
    eye = path_mask('<path d="M42 262 C112 156 214 122 300 136 C382 150 440 206 474 250 C410 330 330 372 244 368 C160 364 90 318 42 262Z"/>')
    p.glow(eye, "#2a7cff", r=(14, 40, 80), k=(0.6, 0.6, 0.5))
    p.wisps(eye, "#2468f0", seed=66, reach=110, k=1.6, hot="#a8d8ff")
    lid = np.clip(blur(eye, 9) * 3, 0, 1)
    p.lay(lid, GOLD, depth=20, seed=16, rough=0.5, rim="#50b0ff", rim_k=1.1)
    p.over("#030612", blur(eye, 2) * 1.0)
    p.over(ramp(fbm(12, 60, 4) * 0.5 + 0.1, [(0, "#04102c"), (0.5, "#1c5ab8"), (1, "#c0e8ff")]), eye * 0.85)
    dx, dy = XX - 258, YY - 250
    rr, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    iris = np.clip(104 - rr, 0, 1) * eye
    fib = ndi.map_coordinates(fbm(18, 12, 3), [np.clip(rr * 0.5, 0, 511), (th + math.pi) / math.tau * 505], order=1)
    v = 0.30 + 0.5 * fib + 0.42 * np.exp(-((rr - 52) / 20) ** 2) - 0.6 * smooth(rr, 80, 104)
    p.over(ramp(np.clip(v, 0, 1), GOLD), iris)
    p.add("#ffb020", np.exp(-((rr - 48) / 20) ** 2) * iris * 0.55)
    pup = np.clip(1.3 - (dx / 19) ** 2 - (dy / 74) ** 2, 0, 1) * eye
    p.over("#020204", blur(pup, 1.5), 1.3)
    sh = smooth(eye - ndi.shift(blur(eye, 12), (26, 0), order=1), 0.15, 0.8) * eye
    p.over("#02040c", sh, 0.75)
    for x, y, r in ((222, 210, 13), (300, 296, 6)):
        g = np.exp(-((XX - x) ** 2 + (YY - y) ** 2) / r ** 2)
        p.add("#ffffff", g * 1.8)
    for a in range(4):
        t = a * math.pi / 2
        tick = path_mask(f'<path transform="rotate({a * 90} 256 256)" d="M247 14 L265 14 L256 92Z"/>')
        p.lay(tick, GOLD, depth=6, rim="#ffd880")
        p.glow(tick, "#ffb020", r=(5, 14), k=(0.6, 0.6))
    p.sparks("#ffc040", 34, 47, r=(180, 256))
    p.sparks("#50a0ff", 34, 48, r=(150, 256))
    return p.image()


def fromSkill():
    """Efekt z umiejetnosci: zwoj z rozswietlona runa."""
    p = Plotno(tint="#1450c0", amount=0.9, seed=37)
    g = 'transform="rotate(-9 256 256)"'
    page = path_mask(f'<g {g}><path d="M150 112 C240 124 300 104 366 114 C358 200 374 300 362 402 C290 392 220 412 146 400 C158 300 142 210 150 112Z"/></g>')
    r1 = path_mask(f'<g {g}><path d="M122 76 Q256 90 392 76 Q404 100 392 126 Q256 140 122 126 Q110 100 122 76Z"/></g>')
    r2 = path_mask(f'<g {g}><path d="M118 388 Q256 402 396 388 Q408 412 396 438 Q256 452 118 438 Q106 412 118 388Z"/></g>')
    knobs = path_mask(f'<g {g}><circle cx="108" cy="101" r="19"/><circle cx="406" cy="101" r="19"/><circle cx="104" cy="413" r="19"/><circle cx="410" cy="413" r="19"/></g>')
    al = union(page, r1, r2)
    p.rays("#ffc040", 256, 256, 14, 5, 150, 340, 0.4)
    p.glow(al, "#2a7cff", r=(12, 36, 70), k=(0.7, 0.7, 0.6))
    p.wisps(al, "#2468f0", seed=73, reach=130, k=1.7, hot="#b8e0ff")
    par = [(0, "#1a0c04"), (0.25, "#5a3c1c"), (0.5, "#b08a50"), (0.72, "#e6cc92"), (0.88, "#fbeecb"), (1, "#ffffff")]
    p.lay(page, par, depth=30, seed=24, rough=0.8, rim="#60b8ff", rim_k=1.2, spec=0.2, wear=1.2)
    c = np.exp(-(((XX - 256) / 105) ** 2 + ((YY - 258) / 125) ** 2)) * page
    p.over("#0a1c4a", c, 0.85)
    p.lay(r1, par, depth=24, seed=25, rough=0.5, rim="#60b8ff", rim_k=1.1, wear=1.1)
    p.lay(r2, par, depth=24, seed=26, rough=0.5, rim="#60b8ff", rim_k=1.1, wear=1.1)
    p.lay(knobs, GOLD, depth=17, seed=3, rim="#80c8ff")
    rune = path_mask(f'<g {g} fill="none" stroke="#fff" stroke-width="9" stroke-linejoin="round"><circle cx="256" cy="256" r="84"/>'
                     '<path d="M256 178 L256 334 M256 206 L304 238 L256 270 L208 238Z M224 300 L256 274 L288 300"/></g>')
    p.add("#ffb020", rune * 1.4 + blur(rune, 6) * 1.2 + blur(rune, 18) * 0.9)
    p.add("#fff4c0", blur(rune, 1.4) ** 2 * 1.2)
    p.star(256, 238, 80, "#ffc860", 0.9, 2.4)
    p.sparks("#50a0ff", 40, 53, r=(170, 256), streak=3)
    p.sparks("#ffc040", 34, 54, r=(100, 240), up=True)
    return p.image()


def headhunter():
    """Lowca Glow: rogata czaszka potwora jako trofeum na skrzyzowanych wloczniach."""
    p = Plotno(tint="#1846b0", amount=0.75, seed=39)
    p.rays("#ffc040", 256, 236, 16, 7, 100, 330, 0.5)
    for rot in (38, -38):
        g = f'transform="translate(256 270) rotate({rot})"'
        haft = path_mask(f'<g {g}><path d="M-11 -190 L11 -190 L11 290 L-11 290Z"/></g>')
        tip = path_mask(f'<g {g}><path d="M0 -318 L36 -226 L13 -178 L-13 -178 L-36 -226Z"/></g>')
        p.lay(haft, metal_stops("#6a4424"), depth=8, rough=1, rim="#50a0ff")
        p.lay(tip, STEEL, depth=13, rim="#60b0ff", contrast=1.2)
    horns = path_mask('<path d="M190 176 C130 176 82 140 78 52 C44 120 60 214 170 244Z"/><path d="M322 176 C382 176 430 140 434 52 C468 120 452 214 342 244Z"/>')
    skull = path_mask('<path d="M256 130 C200 130 160 158 158 214 C156 250 172 268 186 288 C196 330 204 356 214 412 C224 446 240 458 256 460 C272 458 288 446 298 412 C308 356 316 330 326 288 C340 268 356 250 354 214 C352 158 312 130 256 130Z"/>')
    m = union(horns, skull)
    p.glow(m, "#2a78ff", r=(12, 36, 70), k=(0.7, 0.6, 0.5))
    p.wisps(m, "#2468f0", seed=87, reach=100, k=1.4, hot="#b0dcff")
    rib = np.sin(np.hypot(XX - 256, YY - 40) * 0.42) * 1.6
    p.lay(horns, metal_stops("#9a6a34"), depth=26, seed=6, bump=rib, rim="#60b4ff", rim_k=1.3)
    b = sum(np.exp(-(((XX - x) / 34) ** 2 + ((YY - 200) / 12) ** 2)) * 14 for x in (212, 300)) + np.exp(-(((XX - 256) / 16) ** 2 + ((YY - 320) / 80) ** 2)) * 14 \
        + sum(np.exp(-(((XX - x) / 16) ** 2 + ((YY - 286) / 16) ** 2)) * 10 for x in (196, 316))
    gb = [(0, "#140a04"), (0.25, "#54340e"), (0.5, "#b0823a"), (0.72, "#f0cc78"), (0.88, "#fff0c0"), (1, "#ffffff")]
    p.lay(skull, gb, depth=50, seed=9, bump=b, rim="#60b4ff", rim_k=1.2, wear=1, rough=0.5)
    holes = path_mask('<path d="M178 222 C196 214 224 222 238 244 C232 268 206 274 190 262 C180 252 174 238 178 222Z"/><path d="M334 222 C316 214 288 222 274 244 C280 268 306 274 322 262 C332 252 338 238 334 222Z"/>'
                      '<path d="M242 352 C232 372 234 392 244 398 C252 394 254 374 250 352Z M270 352 C280 372 278 392 268 398 C260 394 258 374 262 352Z"/>')
    p.over("#0a0402", blur(holes, 1.8), 1.3)
    for x in (212, 300):
        e = np.exp(-(((XX - x) ** 2 + (YY - 246) ** 2) / 70))
        p.add("#ffa820", e * 2 + blur(e, 8) * 4)
        p.add("#ffffff", e ** 2 * 1.3)
    p.star(256, 158, 66, "#ffc040", 1.0, 2.6)
    p.sparks("#ffc040", 44, 55, r=(170, 256))
    return p.image()


def momentum():
    """Ped: skrzydlaty but zbroi w podmuchu."""
    p = Plotno(tint="#1450c0", amount=0.8, seed=43)
    streak = np.zeros((S, S), np.float32)
    rng = np.random.default_rng(8)
    for _ in range(24):
        y, x1, L, w = rng.uniform(120, 480), rng.uniform(120, 460), rng.uniform(120, 330), rng.uniform(1.0, 5)
        yy = y - 26 * np.sin(XX / 110 + y / 90)
        u = (x1 - XX) / L
        streak += np.exp(-((YY - yy) / w) ** 2) * np.clip(1 - u, 0, 1) * smooth(u, 0, 0.06) * rng.uniform(0.4, 1)
    p.add("#2a78ff", streak * 0.6 + blur(streak, 7) * 0.9)
    p.add("#e0f4ff", np.clip(streak, 0, 1) ** 2 * 0.6)
    g = 'transform="translate(20 34) scale(0.88) rotate(-10 300 300)"'
    shaft = path_mask(f'<g {g}><path d="M250 78 C290 66 350 64 392 74 C398 140 380 200 372 262 L262 274 C268 206 256 140 250 78Z"/></g>')
    heel = path_mask(f'<g {g}><path d="M262 262 L374 252 C384 296 372 330 360 356 L356 400 L236 404 C226 350 252 318 262 262Z"/></g>')
    plates = [path_mask(f'<g {g}><path d="{d}"/></g>') for d in (
        "M430 344 C468 352 500 372 508 402 L440 404 C446 380 442 358 430 344Z",
        "M398 318 C426 322 448 340 456 362 C460 380 458 394 454 404 L392 404 C404 374 406 344 398 318Z",
        "M364 288 C392 294 414 312 420 336 C426 364 418 388 412 404 L344 404 C364 368 372 326 364 288Z")]
    sole = path_mask(f'<g {g}><path d="M230 400 L508 400 Q512 412 504 420 L340 422 L330 414 L296 414 L290 434 L232 434 Q226 416 230 400Z"/></g>')
    cuff = path_mask(f'<g {g}><path d="M238 66 Q322 44 404 62 Q412 82 402 104 Q322 90 244 110 Q234 88 238 66Z"/></g>')
    wings = [sym("lorc/feathered-wing", 176, 280, 220, rot=-24), sym("lorc/feathered-wing", 158, 204, 300, rot=-6)]
    al = union(shaft, heel, *plates, *wings)
    p.glow(al, "#2a7cff", r=(12, 36, 70), k=(0.6, 0.6, 0.5))
    p.wisps(al, "#2468f0", seed=93, reach=90, k=1.2, hot="#b8e0ff")
    kw = dict(rim="#60b8ff", rim_k=1.4, rough=0.3)
    p.lay(sole, metal_stops("#5a3418"), depth=12, seed=12, **kw)
    p.lay(heel, metal_stops("#a8661c", "#ffe8b0"), depth=34, seed=11, **kw)
    for i, m in enumerate(plates):
        p.lay(m, GOLD, depth=22, seed=30 + i, **kw)
    p.lay(shaft, metal_stops("#a8661c", "#ffe8b0"), depth=42, seed=13, **kw)
    for d in ("M250 150 Q322 166 384 150 L380 176 Q320 192 254 176Z", "M262 226 Q322 240 376 224 L374 250 Q320 266 262 252Z"):
        p.lay(path_mask(f'<g {g}><path d="{d}"/></g>'), GOLD, depth=11, seed=15, rough=0.1, rim="#80c8ff")
    gem = path_mask(f'<g {g}><path d="M322 54 L338 80 L322 106 L306 80Z"/></g>')
    p.lay(cuff, GOLD, depth=17, seed=14, **kw)
    p.lay(gem, metal_stops("#2a80ff", "#e8f8ff"), depth=12)
    wst = [(0, "#0a1630"), (0.22, "#28508c"), (0.45, "#7cb0e8"), (0.65, "#d8ecff"), (0.82, "#fffbea"), (1, "#ffffff")]
    for i, w in enumerate(wings):
        p.glow(w, "#58a8ff", r=(8, 24), k=(0.3, 0.3))
        p.lay(w, wst, depth=12, seed=50 + i, rough=0.2, rim="#ffd060", rim_k=0.7, wear=0.7)
    p.star(286, 268, 54, "#ffd060", 0.9, 2.2)
    p.sparks("#ffc040", 40, 57, r=(120, 256), streak=4)
    return p.image()


def trophySeal():
    """Pieczec Trofeum: zlany zloty wosk z odcisnieta czaszka zwierza."""
    p = Plotno(tint="#1846b0", amount=0.8, seed=46)
    p.rays("#ffc040", 256, 240, 18, 11, 130, 350, 0.5)
    rib = path_mask('<path d="M176 330 L104 486 L160 470 L190 512 L262 350Z"/><path d="M336 330 L408 486 L352 470 L322 512 L250 350Z"/>')
    pts = []
    for t in np.linspace(0, math.tau, 240, endpoint=False):
        r = 176 + 8 * math.sin(3 * t + 0.7) + 11 * math.sin(7 * t + 2.1) + 7 * math.sin(8 * t)
        pts.append((256 + r * math.cos(t) * 1.05, 236 + r * math.sin(t)))
    seal = path_mask('<path d="M' + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + 'Z"/>')
    al = union(rib, seal)
    p.glow(al, "#2a78ff", r=(12, 36, 70), k=(0.7, 0.7, 0.6))
    p.wisps(al, "#2468f0", seed=97, reach=110, k=1.6, hot="#b0dcff")
    p.lay(rib, metal_stops("#1c56b8", "#d0ecff"), depth=26, seed=7, rough=0.3, rim="#80c8ff", bump=np.sin((XX - 256) * 0.13 + YY * 0.02) * 4)
    p.lay(seal, GOLD, depth=40, seed=17, rough=1.0, rim="#60b4ff", rim_k=1.3, spec=1.2)
    dish = disc(256, 236, 128)
    p.over(paint(dish, [(0, "#0c0502"), (0.3, "#3a1d06"), (0.55, "#7c4a10"), (0.78, "#c88a24"), (1, "#ffe08a")], depth=16, seed=18, rough=0.4,
                 light=(0.55, 0.75)), dish)
    rope = path_mask('<circle cx="256" cy="236" r="128" fill="none" stroke="#fff" stroke-width="11"/>')
    p.lay(rope, GOLD, depth=6, seed=2, rough=0.1, outline=2, bump=np.sin(np.arctan2(YY - 236, XX - 256) * 60 + np.hypot(XX - 256, YY - 236) * 0.35) * 1.6)
    horns = path_mask('<path d="M222 192 C186 190 160 172 156 128 C138 170 152 222 214 226Z M290 192 C326 190 352 172 356 128 C374 170 360 222 298 226Z"/>')
    sk = path_mask('<path d="M256 162 C220 162 198 182 198 214 C198 238 208 246 216 260 C222 290 226 312 234 332 Q256 352 278 332 C286 312 290 290 296 260 C304 246 314 238 314 214 C314 182 292 162 256 162Z"/>')
    p.lay(horns, GOLD, depth=15, seed=19, rough=0.2, rim="#fff0b0", rim_k=0.6)
    p.lay(sk, GOLD, depth=26, seed=20, rough=0.2, rim="#fff0b0", rim_k=0.6)
    ho = path_mask('<path d="M210 218 C224 212 240 220 246 234 C240 250 224 252 214 244Z M302 218 C288 212 272 220 266 234 C272 250 288 252 298 244Z M246 292 L252 318 L240 316Z M266 292 L260 318 L272 316Z"/>')
    p.over("#1c0a02", blur(ho, 1.2), 1.2)
    p.star(142, 128, 80, "#ffd060", 1.1, 2.6)
    p.star(372, 322, 44, "#ffd060", 0.8, 2)
    p.sparks("#ffc040", 46, 59, r=(190, 256))
    return p.image()


ALL = dict(anchor=anchor, cell=cell, challenged=challenged, embers=embers, exposedCrit=exposedCrit, fear=fear, focus=focus,
           fromSkill=fromSkill, headhunter=headhunter, momentum=momentum, silence=silence, torment=torment, trophySeal=trophySeal)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or ALL:
        ALL[name]().save(os.path.join(OUT, f"effect_{name}.png"))
        print(name, flush=True)
