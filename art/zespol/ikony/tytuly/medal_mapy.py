# Medal tytulu -> mapy (wysokosc, kolor, metalicznosc, szorstkosc, swiecenie, maska). Uzywa medal_render.py.
import io, re, math, functools, numpy as np, cairosvg
from PIL import Image
from scipy import ndimage as nd

GI = "/tmp/gameicons/"
W = 768          # robocza rozdzielczosc map
OUTN = 340       # siatka i tekstury
yy, xx = np.mgrid[0:W, 0:W]
X = (xx + 0.5) / W * 2 - 1
Y = 1 - (yy + 0.5) / W * 2
R = np.hypot(X, Y)
TH = np.arctan2(X, Y)                       # 0 = gora, rosnie zgodnie z zegarem
PX = 2.0 / W
RO, RI = 0.865, 0.715                       # zewnetrzny / wewnetrzny promien obreczy

def hx(c):
    c = c.lstrip("#"); return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def aa(d, w=1.2):                            # maska z odleglosci (dodatnia = w srodku)
    return np.clip(d / (PX * w) + 0.5, 0, 1)

# (jasny, ciemny, metalicznosc, szorstkosc)
METAL = {
    "bronze": ("#dc9f66", "#552a16", .92, .33), "gold": ("#ffcc74", "#7c3f12", .95, .30),
    "silver": ("#e9eff6", "#56616e", .95, .27), "steel": ("#a9b4c2", "#2e3640", .92, .34),
    "ice": ("#cdeeff", "#2f74b4", .55, .22), "copper": ("#f39a66", "#682612", .92, .32),
    "iron": ("#8d8781", "#2a2624", .85, .45), "verdigris": ("#86cdb0", "#1c463a", .55, .42),
    "olive": ("#c3bc62", "#3f3f14", .8, .38), "night": ("#9db6f2", "#1c2a5e", .8, .32),
    "bone": ("#fbeecd", "#80603a", .05, .42), "wood": ("#c98d52", "#46260f", .05, .5),
    "crimson": ("#f0463c", "#5a0a10", .35, .33), "emerald": ("#6fe08c", "#0e4a26", .35, .33),
    "leaf": ("#a6d85a", "#24511a", .2, .4), "violet": ("#cc9cff", "#43208a", .4, .3),
    "azure": ("#69c4ff", "#10407e", .4, .28), "amber": ("#ffbe3a", "#93450a", .4, .25),
    "ember": ("#ffb14e", "#b02c08", .2, .4), "moon": ("#fffbe6", "#a99f9a", .1, .5),
    "rose": ("#ff9fb4", "#7c2340", .3, .35), "parch": ("#f3dca6", "#80551f", .02, .6),
    "fox": ("#ff9a4a", "#7a2c0c", .15, .42), "teal": ("#66e0d6", "#0c4a52", .4, .28),
    "obsidian": ("#5d5666", "#121018", .6, .25), "slate": ("#93a2ae", "#29323a", .15, .6),
}

@functools.lru_cache(None)
def noise(scale, seed=1, oct=4):
    rng = np.random.RandomState(seed); out = np.zeros((W, W)); a = 1.0; s = scale
    for _ in range(oct):
        n = max(2, int(math.ceil(W / s)) + 3)
        g = rng.rand(n, n)
        z = np.zeros((0, 0))
        z = z[:W, :W]
        if z.shape != (W, W): z = np.array(Image.fromarray(g.astype("f4")).resize((W, W), 3))
        out += a * z; a *= 0.5; s = s / 2
    out -= out.min(); return out / out.max()

@functools.lru_cache(None)
def svg_mask(icon, px=1024):
    s = open(GI + icon + ".svg", encoding="utf8").read()
    s = re.sub(r'<path[^>]*d="M0 0h512v512H0(V0)?z"[^>]*/>', "", s, count=1)
    a = np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=px, output_height=px))).convert("RGBA"))[:, :, 3]
    ys, xs = np.nonzero(a > 100)
    assert len(xs), icon
    return Image.fromarray(a), xs, ys

def place(icon, scale=1.0, dx=0.0, dy=0.0, rot=0.0, flip=False, fit=0.66):
    im, xs, ys = svg_mask(icon)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rad = np.hypot(xs - cx, ys - cy).max()
    k = rad / (fit * scale * W / 2)          # px zrodla na px wyniku
    ox, oy = (1 + dx) * W / 2, (1 - dy) * W / 2
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); f = -1 if flip else 1
    m = (f * k * c, f * k * s, cx - f * k * (c * ox + s * oy), -k * s, k * c, cy + k * s * ox - k * c * oy)
    if k > 1: im = Image.fromarray(nd.gaussian_filter(np.array(im, "f4"), k * 0.4).astype("u1"))
    return np.array(im.transform((W, W), Image.AFFINE, m, Image.BICUBIC), float) / 255

def round_h(mask, r):                        # zaokraglony / dlutowany przekroj, r w px
    d = nd.distance_transform_edt(mask > 0.5)
    t = np.clip(d / r, 0, 1)
    return 0.55 * np.sqrt(1 - (1 - t) ** 2) + 0.45 * t

class Medal:
    def __init__(s):
        s.H = np.zeros((W, W)); s.C = np.zeros((W, W, 3)); s.M = np.zeros((W, W)); s.G = np.full((W, W), .5)
        s.E = np.zeros((W, W, 3)); s.A = np.zeros((W, W))
    def put(s, m, h, col, metal, rough, emit=None):
        m3 = m[..., None]
        s.H = s.H * (1 - m) + h * m; s.C = s.C * (1 - m3) + col * m3
        s.M = s.M * (1 - m) + metal * m; s.G = s.G * (1 - m) + rough * m
        s.E = s.E * (1 - m3) + (0 if emit is None else emit) * m3
        s.A = np.maximum(s.A, m)
    def metal(s, m, h01, base, amp, name, tone=1.0, emit=0.0, seed=3):
        hi, lo, me, ro = METAL[name]
        n = noise(40, seed); f = noise(6, seed + 1, 2)
        t = np.clip(h01 * 1.05 + (n - .5) * .35 - .02, 0, 1)[..., None]
        col = (hx(lo) * (1 - t) + hx(hi) * t) * tone * (0.9 + 0.2 * f[..., None]) * (1 + 0.12 * Y[..., None])
        s.put(m, base + amp * h01, np.clip(col, 0, 1), me, np.clip(ro + (n - .5) * .22, .12, .9),
              np.clip(col, 0, 1) * emit if emit else None)
    def shade_field(s, m, k, r):             # ciemna obwodka wokol symbolu
        d = nd.distance_transform_edt(m < 0.5)
        s.C *= (1 - k * np.exp(-(d / r) ** 1.3))[..., None]

# ---------- pola (tlo medalu) ----------
def star4(cx, cy, r, p=.55):
    u, v = np.abs(X - cx) / r, np.abs(Y - cy) / r
    return np.clip(1 - (u ** p + v ** p) ** (1 / p), 0, 1)
def field(md, f, seed):
    c = hx(f["c"]); c2 = hx(f.get("c2", f["c"]))
    n = noise(150, seed); n2 = noise(26, seed + 5)
    t = np.clip(R / RI, 0, 1)
    grad = 1.15 - 0.55 * t ** 2.4
    col = (c * (1 - n[..., None] * .55) + c2 * (n[..., None] * .55)) * grad[..., None] * (0.72 + 0.56 * n2[..., None])
    h = 0.012 * n2; em = np.zeros((W, W, 3)); me = np.full((W, W), f.get("m", .45)); ro = np.full((W, W), .42)
    rng = np.random.RandomState(seed)
    for tx in f.get("tex", []):
        name, tc = (tx, None) if isinstance(tx, str) else (tx[0], hx(tx[1]))
        arg = tx[2] if not isinstance(tx, str) and len(tx) > 2 else None
        def over(m, cc, hh=0.0, e=0.0):
            nonlocal col, h, em
            m3 = np.clip(m, 0, 1)[..., None]
            col = col * (1 - m3) + cc * m3; h = h * (1 - m3[..., 0]) + (h * .3 + hh) * m3[..., 0]
            em = em * (1 - m3) + cc * e * m3
        if name == "rays":
            k = arg or 24; w = .5 + .5 * np.cos(TH * k)
            col = col * (0.62 + 0.62 * ss(.2, .8, w))[..., None] if tc is None else col * (1 - ss(.45, .8, w)[..., None] * .75) + tc * ss(.45, .8, w)[..., None] * .75 * grad[..., None]
            h += .022 * w * ss(.05, .4, R)
        elif name == "grid":
            g = np.zeros((W, W))
            for r0 in (.2, .38, .55): g = np.maximum(g, aa(.008 - np.abs(R - r0), 1.5))
            for k in range(8):
                a = k * math.pi / 8; g = np.maximum(g, aa(.007 - np.abs(X * math.cos(a) + Y * math.sin(a)), 1.5))
            over(g * .8, tc if tc is not None else c * 2.2, .03)
        elif name == "waves":
            for i in range(5):
                y0 = -.12 - i * .13; ph = i * 1.3
                yl = y0 + .045 * np.abs(np.sin(X * 9 + ph)) * 1.0
                sh = ss(0, .10, yl - Y)
                cc = (tc if tc is not None else c * 1.8) * (1.0 - .12 * i)
                b = aa(yl - Y)
                over(b, (cc * (1.25 - .95 * sh)[..., None]), .05 - .03 * sh)
        elif name == "dunes":
            for i in range(4):
                y0 = -.02 - i * .17; yl = y0 + .07 * np.sin(X * (3.2 + i * .5) + i * 2.1) + .03 * np.sin(X * 7 + i)
                sh = ss(0, .2, yl - Y); over(aa(yl - Y), tc * (1.2 - .75 * sh)[..., None] * (1 - .1 * i), .045 - .03 * sh)
        elif name == "mount":
            rx = np.random.RandomState(arg or 7)
            for i, (y0, k) in enumerate(((.10, .60), (-.20, 1.0))):
                best = np.full((W, W), -9.); cc = np.zeros((W, W, 3)); wob = (noise(30, 9) - .5) * .09; zz = (noise(46, 6) - .5) * .30
                for x0 in np.arange(-.85, .95, .42) + rx.uniform(-.1, .1) + i * .21:
                    top = y0 + rx.uniform(.18, .46); sl = rx.uniform(.95, 1.35); ht = top - sl * np.abs(X - x0) + wob
                    sh = np.where(X - x0 + zz * np.clip(top - Y, 0, 1) < 0, 1.12, .50) * (1 - .35 * ss(0, .8, top - Y)); snow = ss(.20, .12, top - Y + zz * .6)
                    c1 = (tc * (1 - snow[..., None]) + (tc * .2 + .8) * snow[..., None]) * (k * sh)[..., None]
                    up = ht > best; best = np.where(up, ht, best); cc = np.where(up[..., None], c1, cc)
                over(aa(best - Y), cc, .03 + .02 * i)
        elif name == "forest":
            for i, (y0, k, st) in enumerate(((.02, .55, .15), (-.22, 1.0, .21))):
                yl = np.full((W, W), y0 - .1)
                for j, x0 in enumerate(np.arange(-.9, .95, st)):
                    top = y0 + .2 + .16 * ((j * 37 + i * 11) % 5) / 5; dxx = np.abs(X - x0)
                    v = top - Y; saw = .30 * v + .035 * ((v * 11) % 1); yl = np.maximum(yl, np.where((v > 0) & (dxx < saw * .72), Y + .02, -9))
                over(aa(yl - Y), tc * k * (.75 + .6 * n2[..., None]), .03 + .02 * i)
        elif name == "hills":
            for i in range(3):
                yl = -.12 - i * .17 + .08 * np.sin(X * 2.6 + i * 2.4); sh = ss(0, .3, yl - Y)
                over(aa(yl - Y), tc * (1.25 - .7 * sh)[..., None] * (.85 + .3 * n2[..., None]), .03)
        elif name in ("moon", "sun"):
            r0 = arg or .48; d = r0 - np.hypot(X, Y - f.get("my", .06))
            em += tc * (np.exp(-np.clip(-d, 0, 9) / .10) * .30)[..., None] * (d < 0)[..., None]
            cr = noise(60, 21); over(aa(d), tc * (.62 + .55 * cr)[..., None], .035 + .02 * np.sqrt(np.clip(d / r0, 0, 1)), .55)
        elif name == "stars":
            k = np.zeros((W, W))
            for _ in range(arg or 16):
                a, r0 = rng.uniform(0, 6.283), rng.uniform(.25, .66)
                k = np.maximum(k, ss(.02, .35, star4(r0 * math.sin(a), r0 * math.cos(a), rng.uniform(.05, .10))))
            over(k, tc, .03, .9)
        elif name == "flames":
            nn = noise(120, seed + 9); w = nd.map_coordinates(nn, [np.clip((yy * .55 + 60), 0, W - 1), np.clip(xx + 22 * np.sin(Y * 9 + X * 4), 0, W - 1)], order=1)
            v = np.clip((-.02 - Y) * .95 + (w - .42) * 1.5 + .28 * R, 0, 1.2); a1 = ss(.12, .30, v)
            cc = np.stack([np.ones((W, W)), np.clip(.14 + v * .42, 0, .70), np.clip(v * .20 - .06, 0, .25)], -1) if tc is None else tc * (.5 + .9 * v)[..., None]
            over(a1, np.clip(cc, 0, 1) * .85, .02 + .025 * v, .55)
        elif name == "lava":
            g = noise(110, seed + 3); cr = np.exp(-np.abs(g - .5) / .022) + .7 * np.exp(-np.abs(noise(70, seed + 8) - .5) / .016)
            over(np.clip(cr, 0, 1), np.array([1, .42, .08]) if tc is None else tc, -.01, 1.0)
        elif name == "hex":
            sz = .115; q = (X * 2 / 3) / sz; r2 = (-X / 3 + math.sqrt(3) / 3 * Y) / sz; x3, z3 = q, r2; y3 = -x3 - z3
            rx_, ry_, rz_ = np.round(x3), np.round(y3), np.round(z3); dx, dy, dz = abs(rx_ - x3), abs(ry_ - y3), abs(rz_ - z3)
            a = (dx > dy) & (dx > dz); b = (~a) & (dy > dz); rx_ = np.where(a, -ry_ - rz_, rx_); rz_ = np.where(~a & ~b, -rx_ - ry_, rz_)
            d = np.maximum.reduce([abs(x3 - rx_ - (z3 - rz_)) , abs((x3 - rx_) * 2 + (z3 - rz_)), abs((z3 - rz_) * 2 + (x3 - rx_))])
            e = ss(.78, .9, d); over(e, tc, .05); col = col * (1 - .35 * ss(.3, .8, d) * (1 - e))[..., None]
        elif name == "brick":
            rh = .13; row = np.floor((Y + 1) / rh); u = ((X + 1 + (row % 2) * .13) / .26) % 1; v = ((Y + 1) / rh) % 1
            e = np.minimum(np.minimum(u, 1 - u) * .26, np.minimum(v, 1 - v) * rh); g = 1 - ss(.004, .016, e)
            tone = .8 + .5 * np.random.RandomState(3).rand(99, 99)[(row % 99).astype(int), (np.floor((X + 1 + (row % 2) * .13) / .26) % 99).astype(int)]
            col = col * tone[..., None]; over(g * .85, c * .22, -.02); h += .03 * ss(.004, .03, e)
        elif name == "scales":
            s_ = .15; best = np.zeros((W, W)); 
            row = np.floor(Y / (s_ * .5))
            for k in (2, 1, 0, -1):
                rr = row + k; cx0 = (np.floor(X / s_ - (rr % 2) * .5) + .5 + (rr % 2) * .5) * s_; d = np.hypot(X - cx0, Y - rr * s_ * .5 - s_ * .12) / (s_ * .56)
                best = np.where(d < 1, 1 - .75 * d ** 3 , best)
            col = col * (.35 + .95 * best)[..., None]; h += .03 * best
        elif name == "swirl":
            w = .5 + .5 * np.cos(TH * (arg or 5) + R * 13); over(ss(.55, .95, w) * .8 * ss(.05, .3, R), tc, .025, .35)
        elif name == "wind":
            w = .5 + .5 * np.sin(Y * 26 + 3.2 * np.sin(X * 3 + Y * 2)); over(ss(.75, .98, w) * ss(.1, .5, noise(120, 31)) * .8, tc, .02, .2)
        elif name == "snow":
            k = np.zeros((W, W))
            for _ in range(arg or 26):
                a, r0 = rng.uniform(0, 6.283), rng.uniform(.1, .68); k = np.maximum(k, aa(rng.uniform(.010, .024) - np.hypot(X - r0 * math.sin(a), Y - r0 * math.cos(a)), 3))
            over(k, tc, .03, .5)
        elif name == "bolts":
            for b in range(3):
                x0 = (-.42, .02, .45)[b]; ys_ = np.linspace(-.8, .8, 13); xs_ = x0 + rng.uniform(-.09, .09, 13); d = np.abs(X - np.interp(Y[:, 0], ys_, xs_)[:, None])
                over(ss(.022, .006, d), tc, .03, 1.2); em += tc * (np.exp(-d / .035) * .35)[..., None]
        elif name == "runes":
            for k in range(12):
                a = k * math.pi / 6; u = (X * math.cos(a) - Y * math.sin(a)); v = X * math.sin(a) + Y * math.cos(a) - .60
                g = np.maximum(aa(np.minimum(.009 - abs(u), .055 - abs(v))), 0); sg = (k * 7) % 5
                for q in range(2): g = np.maximum(g, aa(np.minimum(.008 - abs((v - (.035 - .045 * q)) - (1 if (sg + q) % 2 else -1) * u), np.minimum(u * (1 if sg % 3 else -1) + .002, .042 - abs(u)))))
                over(g, tc, .02, .9)
        elif name == "ring":
            over(aa(.014 - np.abs(R - (arg or .60)), 1.5), tc, .035, .15)
        elif name == "quarter":
            over(aa(np.where(X * Y > 0, 1, -1) * np.minimum(abs(X), abs(Y))) , tc * grad[..., None] * (.75 + .5 * n2[..., None]), .015)
        elif name == "chevron":
            over(aa(.13 - np.abs(Y + np.abs(X) * .8 + .12)), tc * grad[..., None] * (.75 + .5 * n2[..., None]), .02)
        elif name == "pale":
            over(aa((arg or .24) - np.abs(X)), tc * grad[..., None] * (.75 + .5 * n2[..., None]), .02)
        elif name == "bend":
            over(aa(.17 - np.abs(X - Y) * .707), tc * grad[..., None] * (.75 + .5 * n2[..., None]), .02)
        else: raise ValueError(name)
    lu = col.mean(-1, keepdims=True); col = (lu + (col - lu) * .88) * .92
    m = aa(RI + .03 - R)
    md.put(m, h, np.clip(col, 0, 1), me, ro, em)
    sh = ss(RI - .17, RI, R)                   # cien pod obrecza
    md.C *= (1 - .45 * sh * (R < RI + .03))[..., None]; md.E *= (1 - .5 * sh)[..., None]

# ---------- obrecze ----------
def band(md, a, b, name, amp=.085, base=.03, bev=.035, tone=1.0, groove=None):
    d = np.minimum(R - a, b - R); m = aa(d); t = np.clip(d / bev, 0, 1); h = .6 * np.sqrt(1 - (1 - t) ** 2) + .4 * t
    if groove is not None: h = h * (1 - groove)
    n = noise(22, 12); h = np.clip(h - .13 * ss(.62, .85, n), 0, 1)
    md.metal(m, h, base, amp, name, tone)
def studs(md, k, r0, rad, name, off=.5, skip4=True, base=.105, amp=.04):
    for i in range(k):
        a = (i + off) * 2 * math.pi / k
        if skip4 and min(abs((a % (math.pi / 2)) - q) for q in (0, math.pi / 2)) < .2: continue
        d = np.hypot(X - r0 * math.sin(a), Y - r0 * math.cos(a)); m = aa(rad - d); md.C *= (1 - .55 * ss(rad * 1.7, rad, d) * (d > rad))[..., None]
        md.metal(m, np.sqrt(np.clip(1 - (d / rad) ** 2, 0, 1)) * .8 + .2, base, amp, name, 1.1)
def points(md, name, gem=None, ang=(0, 90, 180, 270), ln=.165, wd=.085, r0=.812, p=.72, base=.10, amp=.10):
    for a in ang:
        a = math.radians(a); u = X * math.cos(a) - Y * math.sin(a); v = X * math.sin(a) + Y * math.cos(a) - r0
        f = 1 - ((np.abs(u) / wd) ** p + (np.abs(v) / ln) ** p) ** (1 / p); m = aa(f * wd * .8)
        md.C *= (1 - .6 * np.exp(-np.clip(-f, 0, 9) / .25) * (f < 0))[..., None]
        md.metal(m, np.clip(f * 1.15 + .22, 0, 1), base, amp, name, 1.08)
        if gem:
            q = 1 - (np.abs(u) / (wd * .52) + np.abs(v) / (ln * .36)); g = aa(q * wd * .45)
            md.metal(g, np.clip(q * 1.3 + .25, 0, 1), base + .06, .06, gem, 1.1, emit=.35)
def tri(md, k, r_in, r_out, w, name, off=0.0, inward=True, base=.05, amp=.09, skip=None):
    a = ((TH / (2 * math.pi) * k + off) % 1 - .5) * 2 * math.pi / k * R
    t = (R - r_in) / (r_out - r_in); t = t if inward else 1 - t
    hw = w * np.clip(t, 0, 1) ** .8; d = np.where((t > 0) & (t < 1), hw - np.abs(a), -1); m = aa(d)
    md.metal(m, np.clip(d / w * 1.3 + .15, 0, 1), base, amp, name)
def leaves(md, k, r0, name, ln=.085, wd=.034, base=.09, amp=.07, tilt=50, mirror=True):
    for i in range(k):
        for side in ((1, -1) if mirror else (1,)):
            a = math.pi - (i + .7) * math.pi / (k + .4) * 1.0; a = a * side
            for off, tl in ((.028, tilt), (-.028, -tilt)):
                cx, cy = (r0 + off) * math.sin(a), (r0 + off) * math.cos(a)
                t0 = math.atan2(-math.cos(a) * side * -1, -math.sin(a) * side) if False else None
                tx, ty = -side * math.cos(a), side * math.sin(a)      # w strone gory
                q = math.radians(tl) * -side * .6; dx_, dy_ = tx * math.cos(q) - ty * math.sin(q), tx * math.sin(q) + ty * math.cos(q)
                u = (X - cx) * dx_ + (Y - cy) * dy_; v = -(X - cx) * dy_ + (Y - cy) * dx_
                f = 1 - np.sqrt((u / ln) ** 2 + (np.abs(v) / (wd * np.clip(1 - u / ln * .55, .2, 2))) ** 2)
                m = aa(f * wd); md.metal(m, np.clip(f * 1.2 + .15 - .35 * np.exp(-np.abs(v) / .005), 0, 1), base, amp, name, 1.05)
def crescent(md, name, base=.10, amp=.09, ang=(0, 90, 180, 270)):
    for a in ang:
        a = math.radians(a); r0 = .82; cx, cy = r0 * math.sin(a), r0 * math.cos(a)
        d1 = .105 - np.hypot(X - cx, Y - cy); d2 = np.hypot(X - cx * .925 * 1.0, Y - cy * .925) - .078
        d2 = np.hypot(X - (r0 + .055) * math.sin(a), Y - (r0 + .055) * math.cos(a)) - .078
        d = np.minimum(d1, d2); md.C *= (1 - .6 * np.exp(-np.clip(-d, 0, 9) / .02) * (d < 0) * (R > RI - .02))[..., None]
        md.metal(aa(d), np.clip(d / .03 + .2, 0, 1), base, amp, name, 1.1)

def rim(md, r):
    t, m = r["t"], r["m"]; m2 = r.get("m2", m); gem = r.get("gem")
    if t == "nity":                                    # zwykly: gladka obrecz z nitami i roza wiatrow
        band(md, RI, RO, m); studs(md, 16, .79, .019, m2); points(md, m2)
    elif t == "podwojna":                              # rzadki: dwie obrecze, paciorki w kanale
        band(md, RI - .01, RO, m, amp=.03, base=.02, tone=.45); band(md, .805, RO + .005, m, bev=.025); band(md, RI - .015, .757, m, bev=.02, amp=.075)
        studs(md, 40, .781, .015, m2, base=.05, amp=.045, skip4=False); points(md, m2, gem, ln=.175)
    elif t == "klejnoty":                              # epicki: nacinana obrecz, klejnoty w czterech punktach
        a = TH / (2 * math.pi) * 48; g = .55 * ss(.32, .5, np.abs((a % 1) - .5) * 1.0 + .0) * ((R > .755) & (R < .83))
        band(md, RI - .02, RO + .01, m, groove=g); points(md, m2, None, (45, 135, 225, 315), ln=.105, wd=.06, r0=.80)
        points(md, m2, gem, ln=.19, wd=.115, p=.8)
    elif t == "wieniec":                               # legendarny: liscie na obreczy, promienie, klejnoty
        tri(md, 32, .83, .915, .035, m, off=.5, inward=False, base=.0, amp=.07)
        band(md, RI - .02, .865, m, tone=.55, amp=.05); band(md, RI - .025, .735, m2, bev=.018, amp=.08); leaves(md, 9, .80, m2)
        points(md, m2, gem, ln=.20, wd=.125, p=.8, base=.13)
    elif t == "lina":                                  # rodzina atlas_*: lina okretowa i fala
        g = .5 + .5 * np.cos(TH * 44 + (R - .79) * 42); d = np.minimum(R - .735, RO - R); tt = np.clip(d / .062, 0, 1); hh = np.sqrt(1 - (1 - tt) ** 2) * (.45 + .55 * g)
        band(md, RI - .02, .75, m2, bev=.018, amp=.09); md.metal(aa(d), hh, .02, .10, m); points(md, m2, gem, ln=.15, wd=.095, p=.85)
    elif t == "kly":                                   # rodzina best_*: obrecz z klami do srodka
        tri(md, 28, .60, RI + .02, .045, r.get("m3", "bone"), base=.05, amp=.07); band(md, RI, RO + .005, m); band(md, .775, .805, m2, base=.07, amp=.05, bev=.012)
        points(md, m2, gem, ln=.175, wd=.10, p=.78)
    elif t == "plecionka":                             # rodzina chapter_*: plecionka dwoch wsteg
        band(md, RI - .02, RO + .01, m, tone=.42, amp=.04)
        for ph, b in ((0, 0), (math.pi, .0)):
            c0 = .79 + .036 * np.cos(TH * 14 + ph); ov = .02 * np.sin(TH * 14 + ph * 1.0 + .0); d = .0185 - np.abs(R - c0)
            md.metal(aa(d), np.clip(d / .0185, 0, 1) ** .5 * (.75 + 12 * ov * .5), .055, .07, m2)
        band(md, RI - .025, .738, m, bev=.016); band(md, .845, RO + .012, m, bev=.014); points(md, m2, gem, ln=.17, wd=.105, p=.82)
    elif t == "deski":                                 # rodzina side_*: osiem odcinkow skutych klamrami
        a = (TH / (2 * math.pi) * 8 + .5) % 1; gr = ss(.016, .006, np.minimum(a, 1 - a) * 2 * math.pi / 8 * R); gr = np.maximum(gr * .8, .45 * ss(.012, .004, np.abs(R - .755)))
        band(md, RI, RO, m, groove=gr)
        for k in range(8):
            q = (k + .5) * math.pi / 4; u = X * math.cos(q) - Y * math.sin(q); v = X * math.sin(q) + Y * math.cos(q) - .79; d = np.minimum(.045 - abs(u), .088 - abs(v))
            md.metal(aa(d), np.clip(d / .025, 0, 1), .06, .075, m2); dd = np.hypot(u, v); md.metal(aa(.02 - dd), np.sqrt(np.clip(1 - (dd / .02) ** 2, 0, 1)), .13, .03, m2, 1.15)
        points(md, m2, gem, ln=.135, wd=.085, p=.95)
    elif t == "region":                                # side_region_*: jak deski, z pedami lisci i klejnotami
        band(md, RI - .015, RO + .01, m, tone=.6, amp=.055); band(md, .845, RO + .014, m, bev=.014, amp=.08); band(md, RI - .022, .735, m, bev=.014, amp=.08)
        leaves(md, 9, .79, m2, ln=.07, wd=.03); points(md, m, gem, ln=.19, wd=.12, p=.85, base=.13)
    elif t == "ksiezyc":                               # rodzina s2_*: nocna stal, polksiezyce, gwiazdki
        band(md, RI, RO, m); band(md, .775, .803, m2, base=.07, amp=.05, bev=.012, tone=.8)
        points(md, m2, gem, (45, 135, 225, 315), ln=.10, wd=.07, r0=.79, p=.6); crescent(md, m2)
    elif t == "lod":                                   # lodowe kolce
        rng = np.random.RandomState(4)
        tri(md, 24, .80, .945, .055, m2, off=.5, inward=False, base=.0, amp=.10); tri(md, 32, .62, .74, .035, m2, off=.2, inward=True, base=.03, amp=.06)
        band(md, RI, RO, m); band(md, .765, .81, m2, base=.07, amp=.05, bev=.018); points(md, m2, gem, ln=.21, wd=.12, p=.85)
    elif t == "ped":                                   # wiosna: ped z liscmi
        band(md, RI - .01, RO, m, tone=.55, amp=.05); c0 = .79 + .03 * np.sin(TH * 10); d = .016 - np.abs(R - c0); md.metal(aa(d), np.clip(d / .016, 0, 1) ** .5, .07, .05, m2)
        leaves(md, 12, .79, m2, ln=.075, wd=.036, tilt=70); points(md, m, gem, ln=.20, wd=.12, p=.82, base=.13)
    else: raise ValueError(t)

# ---------- symbol ----------
def symbol(md, s, fit_k=1.0):
    m = place(s["i"], s.get("s", 1.0) * fit_k, s.get("x", 0), s.get("y", 0), s.get("r", 0), s.get("f", False))
    if s.get("w"): m = np.clip(s["w"] + .5 - nd.distance_transform_edt(m < .5), 0, 1)      # pogrubienie rycin, px
    if not s.get("over"): m = m * aa(RI + .02 - R)                                        # dlugie symbole chowaja sie pod obrecz
    c = s.get("c", 7); pad = 24
    q = nd.distance_transform_edt(np.pad(m > .5, pad) == 0) <= c; sil = (nd.distance_transform_edt(q) > c)[pad:-pad, pad:-pad] | (m > .5)
    if s.get("fill"): sil = nd.binary_fill_holes(sil)
    out = np.clip(nd.gaussian_filter((nd.distance_transform_edt(~sil) <= 3).astype(float), 1.0), 0, 1)
    z = s.get("z", .03)
    glow = s.get("glow")
    if glow:
        g = nd.gaussian_filter(out, 26) * .9 + nd.gaussian_filter(out, 9) * .5; md.E += hx(glow) * (g * (1 - out) * s.get("gk", .8) * (R < RI))[..., None]
    md.shade_field(sil.astype(float), .78 if not glow else .3, 15)
    name = s.get("m", "gold"); hi, lo, me, ro = METAL[name]
    rb = round_h(out, 10)
    dark = hx(s["b"]) if "b" in s else hx(lo) * .62   # podklad pod rycinami
    md.put(out, z + .06 * rb, np.clip(dark * (.85 + .7 * rb)[..., None], 0, 1), me * .7, .5, dark * s['be'] if s.get('be') else None)   # be = podklad swieci
    dt = nd.distance_transform_edt(m > .5); rh = s.get("rh") or float(np.clip(np.percentile(dt[m > .5], 93) * .95, 5, 19))   # cienkie ryciny: wezszy skos
    h = round_h(m, rh);  big = np.sqrt(np.clip(nd.distance_transform_edt(sil) / 110, 0, 1))
    h = nd.gaussian_filter(.62 * h + .38 * big, 1.1)
    h = .22 + .78 * np.clip(h / max(.5, np.percentile(h[m > .5], 97)), 0, 1)
    md.metal(np.clip(m, 0, 1), h, z + .04, s.get("d", .15), name, s.get("tone", 1.0), s.get("e", 0.0))
def build(it):
    md = Medal(); seed = sum(map(ord, it["id"])) % 97 + 2
    field(md, it["field"], seed)
    under = [s for s in it["sym"] if not s.get("over")]; top = [s for s in it["sym"] if s.get("over")]
    for s in under: symbol(md, s)
    # symbol nie wchodzi na obrecz, chyba ze over
    rim(md, it["rim"])
    for s in top: symbol(md, dict(s, z=s.get("z", .09)))
    edge = nd.distance_transform_edt(md.A > .5); md.C *= (.35 + .65 * np.clip(edge / 5, 0, 1))[..., None]
    lin = lambda c: np.clip(c, 0, 1) ** 2.2
    def dn(a): 
        a = a.astype("f4")
        if a.ndim == 2: return np.array(Image.fromarray(a).resize((OUTN, OUTN), Image.LANCZOS))
        return np.stack([dn(a[..., i]) for i in range(a.shape[2])], -1)
    H = md.H * np.clip(edge / 7, 0, 1) ** .5
    return dict(h=dn(nd.gaussian_filter(H, .8)), c=dn(lin(md.C)), e=np.clip(dn(np.clip(md.E, 0, 3) ** 2.2), 0, None), m=np.clip(dn(md.M), 0, 1), g=np.clip(dn(md.G), .05, 1), a=np.clip(dn(md.A), 0, 1))
