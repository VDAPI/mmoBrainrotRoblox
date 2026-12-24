"""Aury, smuga zwiadowcy i trzy bronie: te same warstwy i tekstury co w grze (Data/CosmeticStyles + art/vfx), uklad jak w starych
kafelkach (tools/icons/make_cosmetic_icons.py), ale z malowana postacia, poswiata i wiekszymi ksztaltami.
   python kosmetyki_aura.py [id ...]"""
import os
import sys

from malarz import *  # noqa: F403

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))

OUT = os.environ.get("OUT_KOSMETYKI", "/tmp/ikony/kosmetyki/tylko_2d/kosmetyki")
VFX = os.path.join(REPO, "art", "vfx")
_tex = {}


def tex(name):
    if name not in _tex:
        _tex[name] = Image.open(os.path.join(VFX, name + ".png")).convert("RGBA")
    return _tex[name]


def frames(name, n):
    """Arkusz n x n klatek -> lista klatek."""
    t = tex(name)
    s = t.width // n
    return [t.crop((x * s, y * s, x * s + s, y * s + s)) for y in range(n) for x in range(n)]


def stamp(p, im, x, y, w, col, op=1.0, h=None, rot=0.0, add=True, dark=False):
    h = h or w * im.height / im.width
    t = im.resize((max(2, int(w)), max(2, int(h))), Image.Resampling.LANCZOS)
    if rot:
        t = t.rotate(rot, resample=Image.Resampling.BICUBIC, expand=True)
    a = np.asarray(t, np.float32) / 255
    big = np.zeros((S, S), np.float32)
    lum = np.zeros((S, S), np.float32)
    x0, y0 = int(x - t.width / 2), int(y - t.height / 2)
    sx, sy = max(0, -x0), max(0, -y0)
    ex, ey = min(t.width, S - x0), min(t.height, S - y0)
    if ex <= sx or ey <= sy:
        return big
    big[y0 + sy:y0 + ey, x0 + sx:x0 + ex] = a[sy:ey, sx:ex, 3]
    lum[y0 + sy:y0 + ey, x0 + sx:x0 + ex] = a[sy:ey, sx:ex, :3].max(-1)
    m = big * lum if not dark else big
    if add:
        p.add(col, m * op)
    else:
        c = ramp(lum, [(0, rgb(col) * 0.15), (0.5, rgb(col) * 0.7), (0.85, rgb(col)), (1, rgb(col) * 0.5 + 0.5)])
        p.over(c, big * op)
    return m * op


FEET, HEAD, CX = 452, 128, 256
FIG = ('<path d="M256 104 C232 104 220 122 222 144 C223 158 230 168 238 174 C214 180 194 190 188 212 C180 244 182 290 184 330 '
       'C184 372 176 414 166 450 Q256 466 346 450 C336 414 328 372 328 330 C330 290 332 244 324 212 C318 190 298 180 274 174 '
       'C282 168 289 158 290 144 C292 122 280 104 256 104Z"/>')
CLOAK_LINES = ('<path d="M232 184 C224 260 214 360 200 448 M280 184 C288 260 298 360 312 448 M256 196 C256 280 254 360 256 456 '
               'M206 206 C206 270 204 330 190 400 M306 206 C306 270 308 330 322 400" fill="none" stroke="#fff" stroke-width="3"/>')


def figure(p, c1, c2, back=1.0):
    """Zakapturzona postac: czarna sylwetka, swiatlo krawedzi w barwie aury, faldy plaszcza."""
    m = path_mask(FIG)
    p.glow(m, c1, r=(4, 12, 34), k=(0.75 * back, 0.6 * back, 0.55 * back), hide=1)
    p.over("#07070c", m)
    inner = blur(m, 5)
    p.add(c1, np.clip(m - inner * 0.98, 0, 1) * m * 1.7)
    p.add(c2, np.clip(m - blur(m, 14), 0, 1) * m * 0.35)
    p.add(c1, blur(path_mask(CLOAK_LINES), 1.2) * m * 0.22)
    p.add(c1, m * smooth(YY, 330, 455) * 0.16)
    face = path_mask('<path d="M256 118 C240 118 234 132 236 146 C238 158 246 166 256 170 C266 166 274 158 276 146 C278 132 272 118 256 118Z"/>')
    p.over("#010103", face, 0.9)
    return m


def ground(p, name, w, col, op, flat=0.3, rot=0):
    im = tex(name)
    if rot:
        im = im.rotate(rot, resample=Image.Resampling.BICUBIC)
    m = stamp(p, im, CX, FEET, w, col, op, h=w * flat)
    p.add(col, blur(m, 8) * 0.7)


def ringpos(rng, r, y, flat=0.3):
    t = rng.uniform(0, math.tau)
    return CX + math.cos(t) * r, y + math.sin(t) * r * flat, math.sin(t)


def smoke(p, seed, col, y0, y1, w, k, curl=90, edge=0.42):
    """Opar: zawirowany szum przyciety do slupa."""
    f = warp(fbm(seed, 120, 5, 1.0, 1.2), (fbm(seed + 1, 80, 3) - 0.5) * curl * 2, (fbm(seed + 2, 80, 3) - 0.5) * curl * 2)
    env = np.exp(-((XX - CX) / w) ** 4) * smooth(YY, y0, y0 + 70) * (1 - smooth(YY, y1 - 30, y1))
    a = smooth(f, edge, 0.95) * env
    r = ridges(seed + 4, 70, 6, 70) * env
    p.add(col, a * k + r * k * 0.5)


def scatter(p, im, n, seed, box, size, cols, op=(0.6, 1), spin=180, add=True, glow=0.5, mask=None, front=1.0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        f = im[i % len(im)] if isinstance(im, list) else im
        m = stamp(p, f, x, y, rng.uniform(*size), cols[i % len(cols)], rng.uniform(*op) * front, rot=rng.uniform(-spin, spin), add=add)
        if glow:
            p.add(cols[i % len(cols)], blur(m, 7) * glow)


def halo(p, im, n, r, y, size, cols, seed=1, op=1.0, flat=0.32, spin=0, glow=0.7, behind=None, add=True):
    for i in range(n):
        t = math.tau * i / n + 0.2
        z = math.sin(t)
        if behind is not None and (z < 0) != behind:
            continue
        k = 0.78 + 0.22 * z
        m = stamp(p, im, CX + math.cos(t) * r, y + z * r * flat, size * k, cols[i % len(cols)], op * k, rot=(i * 47 % 360) if spin else 0, add=add)
        p.add(cols[i % len(cols)], blur(m, 6) * glow)


def shell(rng, r, y0, y1):
    t = rng.uniform(0, math.tau)
    return CX + math.cos(t) * r, rng.uniform(y0, y1), math.sin(t)


def shell_stamps(p, im, n, r, y0, y1, size, cols, seed, behind, spin=180, glow=0.5, op=1.0, h=None, add=True):
    rng = np.random.default_rng(seed)
    for i in range(n):
        x, y, z = shell(rng, r, y0, y1)
        s, rot, q = rng.uniform(*size), rng.uniform(-spin, spin), rng.uniform(0.7, 1)
        if (z < 0) != behind:
            continue
        m = stamp(p, im, x, y, s, cols[i % len(cols)], op * q, rot=rot, h=None if h is None else s * h, add=add)
        if glow:
            p.add(cols[i % len(cols)], blur(m, 6) * glow)


def bg(c1, c2, seed, k=0.55):
    p = Plotno(base="#17151f", tint=rgb(c1) * 0.6 + rgb(c2) * 0.4, amount=k * 1.5, seed=seed, centre=(256, 270), radius=330)
    return p


def done(p):
    return p.image(crush=0.3, vig=0.35, expo=1.1)


# ---------------------------------------------------------------------------------- aury
def aura_arena_frost(c1, c2):
    p = bg(c1, c2, 1)
    p.add(c2, np.exp(-(((XX - 256) / 90) ** 2 + ((YY - 280) / 120) ** 2)) * 0.35)
    for b in (True, False):
        shell_stamps(p, tex("ice_shard"), 26, 122, 180, 440, (40, 74), [c1, "#7cc0f0"], 4, b, spin=30, op=0.7, glow=0.3)
        halo(p, tex("snowflake"), 7, 70, 88, 62, [c1, c2], behind=b)
        if b:
            figure(p, c1, c2)
    return done(p)


def aura_arena_ember(c1, c2):
    p = bg(c1, c2, 2)
    stamp(p, tex("rays"), 256, 240, 520, c2, 0.55)
    figure(p, c1, c2)
    src = np.clip(sum(np.exp(-(((XX - 256 - 112 * math.cos(t)) / 15) ** 2 + ((YY - 444 - 24 * math.sin(t)) / 9) ** 2)) for t in np.linspace(0, math.tau, 15)), 0, 1)
    p.flames(src, [(0, "#100000"), (0.18, "#7a1608"), (0.42, "#ff5a30"), (0.68, "#ffa850"), (0.86, "#ffe08a"), (1, "#fffbe0")], seed=5, height=150, turb=24)
    p.sparks("#ff8a40", 50, 6, 256, 330, r=(30, 170), up=True, streak=6, size=(1.2, 3))
    return done(p)


def aura_arena_storm(c1, c2):
    p = bg(c1, c2, 3)
    ground(p, "swirl", 330, c1, 1.3, 0.32)
    rng = np.random.default_rng(8)

    def bolts(front):
        body = ""
        for i in range(9):
            x, y, z = shell(rng, 118, 170, 400)
            pts, dx = [(x, y)], 0
            for j in range(7):
                x += rng.choice((-1, 1)) * rng.uniform(4, 30) + (x - 256) * 0.03
                y += rng.uniform(12, 22)
                pts.append((x, y))
            if i % 2 == front:
                body += '<path d="M' + " L".join(f"{a:.0f} {b:.0f}" for a, b in pts) + f'" fill="none" stroke="#fff" stroke-width="{rng.uniform(2.4, 4):.1f}" stroke-linejoin="miter"/>'
        m = path_mask(body)
        p.add(c2, m * 2.2)
        p.add(c1, blur(m, 4) * 1.1 + blur(m, 14) * 1.5)
    bolts(0)
    figure(p, c1, c2)
    bolts(1)
    for i in range(6):
        t = i * 1.05
        p.star(256 + 66 * math.cos(t), 84 + 20 * math.sin(t), 26, c2, 0.9, 1.8, rot=t)
    p.sparks(c1, 40, 9, 256, 270, r=(90, 190), size=(1, 2.6))
    return done(p)


def aura_arena_moon(c1, c2):
    p = bg(c1, c2, 4)
    m = disc(256, 206, 146)
    p.glow(m, c1, r=(10, 30, 60), k=(0.4, 0.5, 0.5))
    p.over(paint(m, [(0, "#20264a"), (0.35, "#5a68b8"), (0.65, "#b0b4f0"), (0.9, "#e8eaff"), (1, "#ffffff")], depth=120, rough=1.2, wear=0.5, seed=9, spec=0.3), m, 0.8)
    figure(p, c1, c2, 0.8)
    r = path_mask('<ellipse cx="256" cy="86" rx="70" ry="20" fill="none" stroke="#fff" stroke-width="7"/>')
    p.add("#dfe2ff", r * 0.9)
    p.add(c2, blur(r, 5) * 2.2)
    rng = np.random.default_rng(3)
    for _ in range(13):
        p.star(rng.uniform(100, 412), rng.uniform(60, 430), rng.uniform(16, 34), c1, 0.9, 1.7)
    return done(p)


def aura_arena_crown(c1, c2):
    p = bg(c1, c2, 5)
    halo(p, tex("hit_star"), 7, 76, 88, 60, [c2], behind=True)
    shell_stamps(p, tex("feather"), 9, 128, 130, 400, (52, 84), [c1], 12, True, add=False, glow=0.3)
    figure(p, c1, c2)
    crown = sym("lorc/crown", 256, 96, 112)
    p.glow(crown, c2, r=(5, 16, 36), k=(0.8, 0.7, 0.6))
    p.lay(crown, GOLD, depth=9, rim=c2)
    halo(p, tex("hit_star"), 7, 76, 92, 60, [c2], behind=False)
    shell_stamps(p, tex("feather"), 9, 128, 130, 400, (52, 84), [c1], 12, False, add=False, glow=0.3)
    p.sparks(c2, 40, 7, 256, 440, r=(20, 130), up=True, streak=2, size=(1.2, 3))
    return done(p)


def aura_arena_diamond(c1, c2):
    p = bg(c1, c2, 6)
    ground(p, "magic_circle", 350, c1, 1.5, 0.32)
    egg = np.hypot((XX - 256) / 132, (YY - 284) / 192)
    sh = np.exp(-((egg - 1) / 0.05) ** 2) * (0.4 + 0.6 * fbm(4, 70, 3))
    p.add(c1, sh * 0.8 + np.exp(-((egg - 1) / 0.2) ** 2) * 0.28)

    def gem(front):
        for i in range(6):
            t = i * math.tau / 6 + 0.35
            z = math.sin(t)
            if (z > 0) != front:
                continue
            x, y, s = 256 + 78 * math.cos(t), 84 + 22 * z, 0.8 + 0.25 * z
            g = f'transform="translate({x:.1f} {y:.1f}) scale({s:.2f}) rotate({12 * math.cos(t):.0f})"'
            a = path_mask(f'<path {g} d="M0 -34 L14 -8 L0 30 L-14 -8Z"/>')
            p.glow(a, c1, r=(4, 12), k=(0.8, 0.8))
            p.lay(a, [(0, "#0c4a5a"), (0.35, "#28a8b4"), (0.65, "#8af0f0"), (1, "#ffffff")], depth=9, outline=1.6, rough=0.1, spec=1.2)
            p.add("#ffffff", path_mask(f'<path {g} d="M0 -34 L14 -8 L0 -8Z"/>') * 0.35)
    gem(False)
    figure(p, c1, c2)
    gem(True)
    p.sparks(c2, 26, 5, 256, 290, r=(100, 180), up=True, streak=2, size=(1.4, 3))
    return done(p)


def aura_cauldron(c1, c2):
    p = bg(c1, c2, 7)
    mix = smooth(YY, 130, 400)[..., None]
    col = rgb(c1) * mix + rgb(c2) * (1 - mix)
    for s, w, k in ((21, 170, 0.9), (31, 150, 0.6)):
        f = warp(fbm(s, 120, 5, 1.0, 1.3), (fbm(s + 1, 80, 3) - 0.5) * 200, (fbm(s + 2, 80, 3) - 0.5) * 160)
        env = np.exp(-((XX - 256) / w) ** 4) * smooth(YY, 60, 190)
        p.add(col, smooth(f, 0.42, 0.95) * env * k + ridges(s + 4, 80, 6, 80) * env * 0.5)
    ground(p, "mist_pool", 360, c1, 1.0, 0.34)
    figure(p, c1, c2)
    rng = np.random.default_rng(6)
    for _ in range(20):
        x, y, r = 256 + rng.normal(0, 88), rng.uniform(170, 450), rng.uniform(5, 17)
        cc = c1 if y > 290 else c2
        p.add(cc, ring(x, y, r, 2.4, 1.4) * 0.9 + disc(x, y, r) * 0.18)
        p.add("#ffffff", np.exp(-((XX - x + r * .35) ** 2 + (YY - y + r * .4) ** 2) / (r * 0.24) ** 2) * 0.9)
    smoke(p, 61, c1, 330, 480, 160, 0.55)
    p.sparks(c2, 20, 5, 256, 230, r=(60, 160))
    return done(p)


def aura_s1_frostmist(c1, c2):
    p = bg(c1, c2, 8)
    smoke(p, 71, c1, 130, 490, 175, 0.75, edge=0.36)
    figure(p, c1, c2)
    p.add(c2, np.exp(-(((XX - 256) / 34) ** 2 + ((YY - 250) / 44) ** 2)) * 0.5)
    smoke(p, 81, c1, 270, 490, 180, 0.85, edge=0.4)
    scatter(p, tex("snowflake"), 15, 7, (110, 230, 402, 440), (22, 46), [c2], glow=0.5)
    return done(p)


def aura_s1_starfrost(c1, c2):
    p = bg(c1, c2, 9)
    ground(p, "ring", 330, c1, 1.6, 0.3)
    ground(p, "ring", 210, c1, 1.1, 0.3)
    shell_stamps(p, tex("snowflake"), 22, 124, 150, 430, (22, 42), [c2, c1], 14, True)
    figure(p, c1, c2)
    shell_stamps(p, tex("snowflake"), 22, 124, 150, 430, (22, 42), [c2, c1], 14, False)
    rng = np.random.default_rng(5)
    for i in range(12):
        x, y = rng.uniform(110, 400), rng.uniform(40, 200)
        p.add(c1, np.exp(-((XX - x) / 2.2) ** 2) * np.where(YY < y, np.exp((YY - y) / 40), 0) * 0.7)
        p.star(x, y, rng.uniform(20, 38), c1, 1.0, 2)
    return done(p)


def aura_s2_duskmist(c1, c2):
    p = bg(c1, "#4a3a80", 10, 0.7)
    ground(p, "mist_pool", 400, c1, 0.7, 0.34)
    sw = tex("swirl")
    stamp(p, sw, 256, 282, 380, c1, 0.6)
    figure(p, c1, "#4a3a80")
    m = path_mask('<path d="M120 330 C180 390 330 392 398 320" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round"/>'
                  '<path d="M128 214 C196 268 318 266 388 200" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round"/>')
    m = warp(m, (fbm(3, 40, 3) - 0.5) * 30, (fbm(4, 40, 3) - 0.5) * 34) * (0.3 + 0.9 * fbm(6, 30, 3))
    p.add(c1, blur(m, 6) * 0.7 + blur(m, 14) * 0.9)
    smoke(p, 91, c1, 340, 495, 190, 1.1, edge=0.33)
    return done(p)


def aura_s2_nightheart(c1, c2):
    p = bg(c1, c2, 11)
    stamp(p, tex("rays"), 256, 230, 560, c2, 0.75)
    ground(p, "magic_circle", 380, c1, 2.2, 0.32)
    shell_stamps(p, tex("dark_spark"), 20, 126, 120, 430, (26, 48), [c1], 16, True, glow=0.8, op=1.4)
    figure(p, c1, c2)
    h = path_mask('<path d="M256 300 C214 270 206 240 222 226 C236 214 252 222 256 236 C260 222 276 214 290 226 C306 240 298 270 256 300Z"/>')
    p.glow(h, c1, r=(5, 16, 36), k=(1, 0.9, 0.7))
    p.lay(h, [(0, "#10144a"), (0.35, "#3444b0"), (0.65, "#8a80f0"), (1, "#ffffff")], depth=18, rim=c2, spec=1.1)
    shell_stamps(p, tex("dark_spark"), 20, 126, 120, 430, (26, 48), [c1], 16, False, glow=0.8, op=1.4)
    return done(p)


def aura_s2_starnight(c1, c2):
    p = bg(c1, c2, 12)
    figure(p, c2, c1)
    p.add(c2, np.exp(-((np.hypot((XX - 256) / 128, (YY - 290) / 180) - 0.9) / 0.22) ** 2) * 0.3 * (0.4 + 0.9 * fbm(5, 80, 4)))
    for i in range(9):
        t = math.tau * i / 9
        z = math.sin(t)
        p.star(256 + 84 * math.cos(t), 86 + 26 * z, 30 + 10 * z, c1, 1.1, 2.2)
    m = path_mask('<ellipse cx="256" cy="86" rx="84" ry="26" fill="none" stroke="#fff" stroke-width="2.5"/>')
    p.add(c1, m * 0.6 + blur(m, 6) * 1.2)
    rng = np.random.default_rng(4)
    for i in range(30):
        x, y = rng.uniform(90, 422), rng.uniform(130, 460)
        p.star(x, y, rng.uniform(9, 22), c2 if i % 3 else c1, 0.95, 1.5)
    return done(p)


# ---------------------------------------------------------------------------------- smuga i bronie
RUN = ('<path d="M352 122 C330 116 312 130 312 152 C312 162 316 170 322 176 C292 188 268 214 256 246 C238 292 196 316 150 332 '
       'C200 344 250 336 286 312 L262 356 C236 372 206 376 176 392 L168 416 L186 430 C222 414 262 406 286 392 L322 340 L352 378 L338 440 '
       'L344 452 L388 452 L390 440 L366 430 L384 372 C384 356 366 340 350 318 L356 262 L386 288 L430 268 L424 250 L390 258 L366 216 '
       'C360 200 352 190 350 184 C370 182 382 168 384 152 L396 146 C392 132 374 124 352 122Z"/>')


def trail_scout(c1, c2):
    p = bg(c1, c2, 13)
    f = warp(fbm(5, 90, 5, 1.6, 0.9), (fbm(6, 60, 3) - 0.5) * 90, (fbm(7, 60, 3) - 0.5) * 60)
    env = smooth(f, 0.34, 0.9) * np.exp(-((YY - 440 + (320 - XX) * 0.10) / (20 + np.clip(330 - XX, 0, 400) * 0.16)) ** 2) * (1 - smooth(XX, 280, 350)) * smooth(XX, 0, 130) * smooth(YY, 250, 330) * (1 - smooth(YY, 450, 500))
    p.over("#b8a474", env * 0.75)
    p.add(c2, env ** 2 * 0.35)
    m = path_mask(RUN)
    p.glow(m, c1, r=(4, 12, 32), k=(0.7, 0.6, 0.5), hide=1)
    p.over("#07080a", m)
    p.add(c1, np.clip(m - blur(m, 5) * 0.98, 0, 1) * m * 1.7)
    rng = np.random.default_rng(12)
    names = ("lorc/falling-leaf", "delapouite/oak-leaf", "lorc/linden-leaf")
    cols = ("#7fa36a", "#c99a4a", "#9ab85a", "#b8743a", "#d9c79a")
    for i, (x, y, s) in enumerate(((236, 424, 56), (176, 388, 64), (120, 430, 58), (74, 364, 52), (196, 462, 44), (130, 322, 42), (44, 436, 46), (262, 376, 38), (58, 300, 34))):
        lf = sym(names[i % 3], x, y, s, rng.uniform(0, 360))
        p.lay(solid_(lf), metal_stops(cols[i % 5]), depth=7, outline=2, shade=0.5, spec=0.3)
        p.over(rgb(cols[i % 5]) * 0.3, np.clip(solid_(lf) - lf, 0, 1), 0.7)
    return done(p)


def solid_(m, c=2.5):
    return blur(ndi.binary_fill_holes(blur(m, c) > 0.42).astype(np.float32), 1.0)


def weapon_parts():
    g = 'transform="translate(196 316) rotate(45)"'
    blade = path_mask(f'<path {g} d="M-24 0 L-21 -300 L0 -352 L21 -300 L24 0Z"/>')
    half = path_mask(f'<path {g} d="M0 0 L0 -352 L21 -300 L24 0Z"/>')
    guard = path_mask(f'<path {g} d="M-86 -14 C-60 4 -30 2 0 -8 C30 2 60 4 86 -14 C92 6 76 26 52 24 C30 22 14 26 0 30 C-14 26 -30 22 -52 24 C-76 26 -92 6 -86 -14Z"/>')
    grip = path_mask(f'<path {g} d="M-12 26 L12 26 L11 112 L-11 112Z"/>')
    pom = path_mask(f'<path {g} d="M0 104 L22 126 L0 152 L-22 126Z"/>')
    return blade, half, guard, grip, pom


def weapon_arena_grandmaster(c1, c2):
    p = bg(c1, c2, 14)
    blade, half, guard, grip, pom = weapon_parts()
    m = np.maximum.reduce([blade, guard, grip, pom])
    p.glow(m, c1, r=(8, 24, 60), k=(1.0, 0.8, 0.7))
    x, y = (XX - 196) * 0.7071 + (YY - 316) * 0.7071, (XX - 196) * 0.7071 - (YY - 316) * 0.7071  # x w poprzek, y ku czubkowi

    def helix(front):
        for ph in (0, math.pi):
            t = y / 34 + ph
            dep = np.cos(t)
            amp = 66 * (1 - np.clip(y / 420, 0, 1) * 0.45)
            a = np.exp(-((x - np.sin(t) * amp) / (3.2 + 3.5 * np.clip(dep if front else -dep, 0, 1))) ** 2) * smooth(y, 6, 50) * (1 - smooth(y, 300, 370))
            a = a * (smooth(dep, -0.1, 0.2) if front else smooth(-dep, -0.1, 0.2)) * (0.5 + 0.6 * fbm(4, 26, 3))
            p.add(c1, a * 1.4 + blur(a, 8) * 2)
            p.add(c2, a ** 2 * 1.4)
    helix(False)
    p.lay(blade, [(0, "#12041c"), (0.28, "#4a1470"), (0.52, "#a048d8"), (0.75, "#e0a8ff"), (1, "#ffffff")], depth=16, rim=c2, seed=5)
    p.over("#1c0430", half, 0.35)
    r = path_mask('<g transform="translate(196 316) rotate(45)" fill="none" stroke="#fff" stroke-width="4"><path d="M0 -30 L0 -270 M-8 -90 L0 -106 L8 -90 M-8 -150 L0 -166 L8 -150 M-8 -210 L0 -226 L8 -210"/></g>')
    p.add(c2, r * 1.2 + blur(r, 5) * 1.0)
    p.lay(grip, metal_stops("#3a2050"), depth=9, rough=1)
    p.lay(guard, GOLD, depth=15, seed=2, rim=c1)
    p.lay(pom, metal_stops(c1), depth=14, rim=c2)
    helix(True)
    p.star(436, 76, 70, c2, 1.2, 3)
    rng = np.random.default_rng(9)
    for i in range(14):
        u, o = rng.uniform(0.05, 1), rng.uniform(-90, 90)
        mm = stamp(p, tex("dark_spark"), 196 + 240 * u + o * 0.7, 316 - 240 * u + o * 0.7, rng.uniform(18, 36), c1, 1.4)
        p.add(c1, blur(mm, 5) * 0.8)
    return done(p)


def thorn(p, full, c1, c2):
    """Ciern Vaelu: drzewce oplecione cierniem (sam trzon) albo cala wlocznia ze zlotym grotem i roza."""
    g = 'transform="translate(256 256) rotate(45)"'
    top = -150 if full else -236
    haft = path_mask(f'<path {g} d="M-13 {top} C-9 -60 -17 40 -12 246 L12 246 C17 40 9 -60 13 {top}Z"/>')
    x, y = (XX - 256) * 0.7071 + (YY - 256) * 0.7071, (XX - 256) * 0.7071 - (YY - 256) * 0.7071
    y0, y1 = -220, (140 if full else 226)

    def vine(front):
        t = y / 24
        dep = np.cos(t) * (1 if front else -1)
        a = np.clip((6.5 - np.abs(x - np.sin(t) * 24)) / 1.4 + 0.5, 0, 1) * (dep > -0.12) * (y > y0) * (y < y1)
        return blur(a.astype(np.float32), 0.7)
    body = ""
    for i, yy_ in enumerate(np.arange(y0 + 18, y1 - 6, 24 * math.pi)):
        for s in (1, -1):
            yy2 = yy_ + (24 * math.pi / 2 if s < 0 else 0) + 24 * math.pi / 4 - 18
            body += f'<path {g} d="M{s * 22} {-yy2 - 9:.0f} L{s * 47} {-yy2 - 15:.0f} L{s * 24} {-yy2 + 8:.0f}Z"/>'
    thorns = path_mask(body)
    gst = metal_stops("#5c8a3c", "#f0ffc0") if not full else GOLD
    p.lay(vine(False), gst, depth=6, outline=2, rim=c1)
    p.lay(haft, metal_stops("#7a5230", "#ffe0a8"), depth=12, seed=4, rough=1.3, wear=1.3, rim=c1, rim_k=1.2)
    p.lay(thorns, gst, depth=6, outline=2, rim=c2)
    p.lay(vine(True), gst, depth=6, outline=2, rim=c2)
    return g


def weapon_thorn_shaft(c1, c2):
    p = bg(c1, c2, 15)
    g0 = 'transform="translate(256 256) rotate(45)"'
    m = path_mask(f'<path {g0} d="M-22 -232 L22 -232 L22 242 L-22 242Z"/>')
    p.glow(m, c1, r=(10, 28, 60), k=(0.7, 0.8, 0.7))
    p.glow(m, c2, r=(20,), k=(0.35,))
    g = thorn(p, False, c1, c2)
    for d in ("M-18 -244 L18 -244 L20 -206 L-20 -206Z", "M-18 222 L18 222 L14 252 L-14 252Z"):
        p.lay(path_mask(f'<path {g} d="{d}"/>'), GOLD, depth=9, rim=c2)
    # ulamany czub: brak grotu, swiecace pekniecie
    stub = path_mask(f'<path {g} d="M-13 -242 L-8 -262 L-2 -248 L3 -270 L8 -250 L13 -242Z"/>')
    p.lay(stub, metal_stops("#a8743c", "#ffe8b0"), depth=6)
    p.glow(stub, c2, r=(4, 14), k=(0.9, 1.4))
    for x, y, s, r in ((330, 250, 62, 20), (184, 236, 58, 200), (282, 368, 54, 70), (420, 214, 46, 120), (120, 330, 44, 300), (356, 384, 38, 10), (222, 120, 40, 260)):
        lf = sym("lorc/linden-leaf", x, y, s, r)
        p.glow(solid_(lf), c1, r=(6, 14), k=(0.4, 0.4))
        p.lay(solid_(lf), metal_stops("#6aa050", "#f0ffc8"), depth=8, outline=2, shade=0.5)
        p.over("#1c3414", np.clip(solid_(lf) - lf, 0, 1), 0.7)
    p.sparks(c2, 30, 5, r=(40, 220))
    return done(p)


def weapon_thorn_whole(c1, c2):
    p = bg(c1, c2, 16)
    stamp(p, tex("rays"), 372, 140, 520, c2, 0.8)
    g0 = 'transform="translate(256 256) rotate(45)"'
    along = np.clip(((XX - 256) - (YY - 256)) * 0.7071 / 300 * 0.5 + 0.5, 0, 1)[..., None]
    col = rgb(c1) * (1 - along) + rgb(c2) * along
    m = path_mask(f'<path {g0} d="M-22 -150 L22 -150 L22 242 L-22 242Z M0 -300 L46 -186 L20 -130 L-20 -130 L-46 -186Z"/>')
    p.add(col, blur(m, 10) * 0.7 + blur(m, 26) * 0.7 + blur(m, 60) * 0.6)
    g = thorn(p, True, c1, c2)
    barbs = path_mask(f'<path {g} d="M-14 -128 C-46 -128 -70 -150 -78 -196 C-60 -172 -40 -166 -26 -170Z M14 -128 C46 -128 70 -150 78 -196 C60 -172 40 -166 26 -170Z"/>')
    head = path_mask(f'<path {g} d="M0 -306 C14 -262 46 -224 42 -188 C38 -166 20 -152 14 -128 L-14 -128 C-20 -152 -38 -166 -42 -188 C-46 -224 -14 -262 0 -306Z"/>')
    half = path_mask(f'<path {g} d="M0 -306 C14 -262 46 -224 42 -188 C38 -166 20 -152 14 -128 L0 -128Z"/>')
    ice = [(0, "#0c2444"), (0.28, "#3c7cb0"), (0.52, "#94d8f4"), (0.75, "#e0f8ff"), (1, "#ffffff")]
    p.lay(barbs, GOLD, depth=9, rim=c2)
    p.lay(head, ice, depth=18, rim="#ffffff", contrast=1.2)
    p.over("#0c3058", half, 0.32)
    collar = path_mask(f'<path {g} d="M-22 -134 L22 -134 L18 -104 L-18 -104Z"/><path {g} d="M-14 226 L14 226 L0 262Z"/>')
    p.lay(collar, GOLD, depth=10)
    rose = sym("lorc/spiral-bloom", 318, 194, 70, rot=20)
    p.lay(solid_(rose, 4), metal_stops("#c8901c", "#fff0b0"), depth=16, rim=c2)
    p.over("#4a2a04", np.clip(solid_(rose, 4) - rose, 0, 1), 0.8)
    petal = tex("petal")
    rng = np.random.default_rng(7)
    for _ in range(12):
        u, o = rng.uniform(-0.8, 0.9), rng.uniform(-110, 110)
        mm = stamp(p, petal, 256 + 170 * u + o * 0.7, 256 - 170 * u + o * 0.7, rng.uniform(24, 42), "#f0c050", 1.0, rot=rng.uniform(0, 360), add=False)
        p.add(c1, blur(mm, 6) * 0.4)
    p.star(462, 48, 80, c2, 1.2, 3)
    p.sparks(c1, 30, 5, r=(60, 230))
    return done(p)


ITEMS = {
    "aura_arena_crown": ("#D9A0FF", "#FFF0B0"), "aura_arena_diamond": ("#3AE0E0", "#D8FBFF"), "aura_arena_ember": ("#FF7A5A", "#FFE08A"),
    "aura_arena_frost": ("#A8DCFF", "#F2FAFF"), "aura_arena_moon": ("#B0B4F0", "#5A68B8"), "aura_arena_storm": ("#8C7CFF", "#E6ECFF"),
    "aura_cauldron": ("#5AE0A8", "#9A6BFF"), "aura_s1_frostmist": ("#A8C8C8", "#E8F4FF"), "aura_s1_starfrost": ("#88B0E8", "#E8F4FF"),
    "aura_s2_duskmist": ("#8A7AC8", "#2A2440"), "aura_s2_nightheart": ("#4A5AC8", "#B8A8FF"), "aura_s2_starnight": ("#FFB8E8", "#6A5AC8"),
    "trail_scout": ("#7FA36A", "#D9C79A"), "weapon_arena_grandmaster": ("#B04AE0", "#F4D8FF"),
    "weapon_thorn_shaft": ("#9FD18B", "#E8C25A"), "weapon_thorn_whole": ("#E8C25A", "#CFF6FF"),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or ITEMS:
        globals()[k](*ITEMS[k]).save(os.path.join(OUT, k + ".png"))
        print(k, flush=True)
