"""Painted materials of the outfit "Gajowy" (baza_lowca.py): each style gets the pattern coordinates (studs) of an
island and returns sRGB colour and a height map, like the styles in tropiciel.py (whose plain leather, metal, cord and
rope styles it reuses)."""

import math

import numpy as np
import tropiciel as T

K = T.K
C = K.C
PI = math.pi

GREEN, GREEN_L, GREEN_D = "#4A5A36", "#61704A", "#39442B"  # brief #4A5A34 / #3E4A2C
ACCENT = "#4FA35A"  # fletchings only
TRIM, TRIM_WORN = "#33613A", "#A59F78"  # the mantle's tape: the accent two tones down, bare threads where it is worn
LINEN, LINEN_D = "#D9CDAE", "#A2947A"
COAT, COAT2, COAT_D = "#785234", "#876144", "#4C3524"
THREAD = "#D8CBA6"


def bounds(isl):
    return isl.gb or [isl.lo[0], isl.hi[0], isl.lo[1], isl.hi[1]]


def put(col, mask, c):
    return np.where(mask[..., None], c, col)


def cloth(U, V, base, light, dark, seed, period=0.022, felt=False):
    """Hand-painted cloth: a coarse weave (felt: no weave, a fine uneven nap), wandering light and dark patches."""
    n = K.fbm(U, V, 5, 4, seed)
    tw = 2.4 * (K.fbm(U, V, 26, 2, seed + 5) - 0.5) if felt else np.sin(2 * PI * (U + V) / period)
    col = C(base)[None, None, :] * (0.86 + 0.24 * n + (0.05 if felt else 0.022) * tw)[..., None]
    col = K.lerp(col, C(light), K.sstep(0.52, 0.80, K.fbm(U, V, 2.4, 3, seed + 1)) * 0.5)
    col = K.lerp(col, C(dark), K.sstep(0.58, 0.84, K.fbm(U, V, 3.2, 3, seed + 2)) * 0.45)
    return col, (0.0016 if felt else 0.0010) * tw, n


def seam(col, hgt, d, along, thread=THREAD, w=0.006, off=0.019, amt=0.75):
    """A sewn seam: a dark groove at d = 0 and hand stitches along both sides."""
    col = put(col, np.abs(d) < w, col * 0.5)
    hgt = np.where(np.abs(d) < w, hgt - 0.006, hgt)
    st = (np.abs(np.abs(d) - off) < 0.0045) & K.dash(along, 0.034)
    return K.lerp(col, C(thread), st * amt), np.where(st, hgt + 0.004, hgt)


def st_shirt(U, V, isl):
    """Unbleached linen: slubs, soft gathers, a grubby hem, a mended elbow."""
    p, g = isl.params, bounds(isl)
    col, hgt, n = cloth(U, V, LINEN, "#E6DCC0", LINEN_D, 301, 0.016)
    slub = K.fbm(U * 0.4, V * 7.0, 9, 2, 304)
    col = col * (0.95 + 0.12 * (slub - 0.5))[..., None]
    if p.get("sleeve"):
        L, ve = p["L"], p["v_end"]
        col, hgt = seam(col, hgt, T.wrapd(U, p["seam_u"], L), V, "#7E6E54", amt=0.6)
        # gathers: at the shoulder and above the bracer, fading in the middle; creases in the elbow's crook
        gath = np.sin(2 * PI * (U / 0.085 + 0.5 * K.fbm(U, V, 3, 2, 305)))
        vz = V - ve + 0.20
        near = K.sstep(0.30, 0.0, np.abs(vz - 0.72)) + K.sstep(1.05, 1.35, vz)
        col = col * (1 - 0.20 * near * np.clip(gath, 0, 1))[..., None]
        hgt = hgt + 0.010 * near * gath
        cu = T.wrapd(U, L * (3 * PI / 2 - PI / 12) / (2 * PI), L)
        for k, (dv, bend) in enumerate(((-0.08, 1.4), (-0.02, 2.0), (0.05, 1.2), (0.12, 2.2))):
            m = (np.abs(vz - 0.80 - dv - bend * cu * cu) < 0.008) & (cu < 0.11)
            col, hgt = put(col, m, col * 0.68), np.where(m, hgt - 0.006, hgt)
        if not isl.name.endswith("_R"):
            pu, pv = T.wrapd(U, L * (PI / 2 - PI / 12) / (2 * PI), L), np.abs(vz - 0.82)
            col = put(col, (pu < 0.095) & (pv < 0.085), C("#A8936C") * (0.85 + 0.3 * n[..., None]))
            ed = (np.maximum(pu / 0.095, pv / 0.085) > 0.80) & (np.maximum(pu / 0.095, pv / 0.085) < 0.92)
            col = put(col, ed & K.dash(U + V, 0.03), C("#5E4C34"))
    if p.get("hem"):
        vb = V - g[2]
        fold = np.sin(2 * PI * (U / 0.21 + 0.4 * n))
        col = col * (0.92 + 0.10 * fold)[..., None]
        hgt = hgt + 0.006 * fold
        col = put(col, (np.abs(vb - 0.045) < 0.005) & K.dash(U, 0.032), C("#6E5C42"))
        dirt = K.sstep(0.45, 0.75, K.fbm(U, V, 8, 4, 307) + 0.45 * K.sstep(0.16, 0.0, vb)) * K.sstep(0.22, 0.02, vb)
        col = K.lerp(col, C("#7A6850"), dirt * 0.65)
        col = col * (1 - 0.35 * K.sstep(0.18, 0.40, vb))[..., None]  # in the coat's shade
    return np.clip(col, 0, 1), hgt


def st_trouser(U, V, isl):
    """Green wool: seams down both sides, a leather-brown knee patch, faded over the thigh."""
    g = bounds(isl)
    col, hgt, n = cloth(U, V, "#465334", "#5A6844", "#333E27", 321, 0.026)
    L = g[1] - g[0]
    for su in (0.0, L * 0.5):
        col, hgt = seam(col, hgt, T.wrapd(U, su, L), V, "#8E9468", amt=0.55)
    if isl.params.get("leg"):
        vt = (V - g[2]) / max(1e-3, g[3] - g[2])
        front = T.wrapd(U, L * 0.75 - L / 24, L)
        col = K.lerp(col, C("#6C7E52"), K.sstep(0.22, 0.0, front) * K.sstep(0.35, 0.65, vt) * n * 0.7)
        kv = -1.02 + 1.22
        q = np.maximum(front / 0.125, np.abs(V - kv - 0.045) / 0.125)
        if isl.name.endswith("_R"):
            col = put(col, q < 1.0, C("#5E4A30") * (0.85 + 0.35 * n[..., None]))
            col = put(col, (q > 0.80) & (q < 0.90) & K.dash(U + V, 0.032), C(THREAD) * 0.9)
            hgt = np.where(q < 1.0, hgt + 0.006, hgt)
        cr = np.sin(2 * PI * (V + 0.05 * np.sin(U * 9)) / 0.075) > 0.86
        col = put(col, cr & (np.abs(V - kv) < 0.18) & (T.wrapd(U, L * 0.25, L) < 0.2), col * 0.72)
    return np.clip(col, 0, 1), hgt


def st_coat(U, V, isl):
    """The leather coat (#7A5232): panels with stitched seams, a darker shoulder yoke and hem facing, eyelets along the
    side lacing, worn light on the chest and at the hem's edge, dark and greasy round the belt."""
    p, g = isl.params, bounds(isl)
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = g, dict(base=COAT, base2=COAT2, vein_f=16, vein_w=0.004, vein_c=1.14)
    col, hgt = T.st_leather(U, V, sub)
    n = K.fbm(U, V, 4, 4, 341)
    us, vs, zs = p["us"], p["vs"], p["zs"]
    zz = np.interp(V, vs, zs)
    L = g[1] - g[0]
    # tone: big soft patches, so no large area reads as one flat brown
    col = K.lerp(col, C(COAT_D), K.sstep(0.50, 0.80, K.fbm(U, V, 1.7, 3, 342)) * 0.45)
    col = K.lerp(col, C("#9C7450"), K.sstep(0.55, 0.80, K.fbm(U, V, 2.1, 3, 343)) * 0.35)
    for f in (0.22, 0.47, 0.72):  # side, back, side
        col, hgt = seam(col, hgt, U - g[0] - L * f, V)
    yoke = np.interp(1.40, zs, vs)
    col = put(col, V > yoke, col * 0.82)
    col, hgt = seam(col, hgt, V - yoke, U)
    # the skirt: soft vertical folds, a facing strip along the hem, scuffed and muddy
    fold = np.sin(2 * PI * (U / 0.42 + 0.3 * n))
    sk = K.sstep(0.35, -0.1, zz)
    col = col * (1 + 0.12 * sk * fold)[..., None]
    vb = V - g[2]
    col = put(col, vb < 0.085, col * 0.74)
    col, hgt = seam(col, hgt, vb - 0.085, U)
    # the belt's grease and shadow
    col = col * (1 - 0.32 * np.exp(-((zz - 0.40) / 0.13) ** 2))[..., None]
    col, hgt = T.scratches(col, hgt, U, V, 345, 0.42)
    # the front edges: a turned facing, tooled lines, eyelets where the lace goes
    d = T.edist(U, V, isl, "lr")
    col = put(col, d < 0.07, col * 0.80)
    col, hgt = seam(col, hgt, d - 0.07, V)
    for z in p["eyelets"]:
        v0 = np.interp(z, zs, vs)
        r = np.sqrt((V - v0) ** 2 + (d - 0.035) ** 2)
        col = put(col, r < 0.021, C(T.BRASS) * 0.8)
        col = put(col, r < 0.010, C("#17110C"))
        hgt = np.where((r < 0.021) & (r > 0.010), hgt + 0.007, hgt)
    e = T.edist(U, V, isl, "lrb")
    col = K.lerp(col, C("#B48A62"), K.sstep(0.022, 0.0, e) * (0.35 + 0.6 * n))
    # a patch on the back's lower right, darker hide, crooked
    pu, pv = U - L * 0.60, V - np.interp(0.98, zs, vs)
    x, y = pu * 0.995 - pv * 0.10, pu * 0.10 + pv * 0.995
    q = np.maximum(np.abs(x) / 0.12, np.abs(y) / 0.10)
    col = put(col, q < 1, C("#5E4028") * (0.85 + 0.35 * n[..., None]))
    col = put(col, (q > 0.80) & (q < 0.90) & K.dash(x + y, 0.032), C(THREAD))
    hgt = np.where(q < 1, hgt + 0.006, hgt)
    mud = K.sstep(0.50, 0.75, K.fbm(U, V, 7, 4, 346) + 0.35 * K.sstep(0.25, 0.0, vb)) * K.sstep(0.28, 0.0, vb)
    col = K.lerp(col, C("#4A3B2B"), mud * 0.5)
    return np.clip(col, 0, 1), hgt


def st_mantle(U, V, isl):
    """The mantle: felted green wool, faded on the shoulders, folds, a bright green tape sewn along the dags (its
    thread cream), panel seams, one mended dag."""
    p, g = isl.params, bounds(isl)
    if p.get("fold"):
        col, hgt, n = cloth(U, V, GREEN_D, GREEN, "#2C371F", 361, felt=True)
        d = T.edist(U, V, isl, "lrb")
        return trim(col, hgt, d, U, n, 0.023)
    base = (GREEN_D, GREEN, "#2E3A20") if p.get("upper") else (GREEN, GREEN_L, GREEN_D)
    col, hgt, n = cloth(U, V, *base, 365 if p.get("upper") else 371, felt=True)
    L = g[1] - g[0]
    vt = np.clip((V - g[2]) / max(1e-3, g[3] - g[2]), 0, 1)
    col = col * (0.80 + 0.30 * vt)[..., None]
    uf = (U - g[0]) / L
    sh = np.exp(-((uf - 0.32) / 0.09) ** 2) + np.exp(-((uf - 0.90) / 0.09) ** 2)
    rub = sh * K.sstep(0.45, 0.95, vt) * K.sstep(0.35, 0.7, K.fbm(U, V, 8, 4, 375) + 0.15)
    col = K.lerp(col, C("#8E9A70") * (0.85 + 0.3 * n[..., None]), rub * 0.55)
    # the broad folds from the shoulders (the geometry's own): a deep shade in each, a light ridge beside it
    uu = np.interp(U, p["us"], p["uu"])
    fold, ridge = p["fold_fn"](uu, 1 - vt), p["fold_fn"](uu + 0.036, 1 - vt)
    col = K.lerp(col, C("#1F2A17"), 0.74 * fold)
    col = K.lerp(col, C("#7E8C5E"), 0.38 * ridge * (1 - fold))
    if not p.get("upper"):
        # a row of plain worked chevrons over the dags, a darned patch behind the right shoulder
        vb = V - g[2]
        x = np.abs(np.mod(U / 0.13, 1.0) - 0.5) * 0.13
        ch = (np.abs(vb - 0.33 - x * 0.9) < 0.007) | (np.abs(vb - 0.37 - x * 0.9) < 0.005)
        col = K.lerp(col, C("#A9AE86"), ch * (0.45 + 0.35 * n) * (K.fbm(U, V, 9, 2, 377) > 0.36))
        hgt = np.where(ch, hgt + 0.004, hgt)
        x, y = U - g[0] - L * 0.66, V - g[2] - (g[3] - g[2]) * 0.66
        x, y = x + 0.12 * y, y - 0.12 * x
        q = np.maximum(np.abs(x) / 0.13, np.abs(y) / 0.10)
        col = put(col, q < 1, C("#5C5A38") * (0.85 + 0.35 * n[..., None]))
        col = K.lerp(col, C(THREAD), ((q > 0.80) & (q < 0.90) & K.dash(x + y, 0.034)) * 0.85)
        hgt = np.where(q < 1, hgt + 0.005, hgt)
    for f in (0.30, 0.62, 0.86):
        col, hgt = seam(col, hgt, U - g[0] - L * f, V, "#A7AC82", amt=0.6)
    # how near a dag's tip: there the tape is rubbed through
    tt = p["teeth"]
    k = np.clip(np.searchsorted(tt, U) - 1, 0, len(tt) - 2)
    a, b = np.take(tt, k), np.take(tt, k + 1)
    tip = np.clip(1 - np.abs(2 * (U - a) / (b - a) - 1), 0, 1)
    return trim(col, hgt, V - g[2], U, n, 0.031 if not p.get("upper") else 0.027, K.sstep(0.62, 0.86, tip))


def st_mantle_in(U, V, isl):
    """The mantle's inside: the same felt, darker and never faded (another colour would read as a hole in the pleats)."""
    col, hgt, _ = cloth(U, V, GREEN_D, GREEN, "#2C371F", 387, felt=True)
    return np.clip(col * 0.9, 0, 1), hgt


def trim(col, hgt, d, along, n, w, tip=0.0):
    """The tape along an edge: narrow, dull green, its width wandering; rubbed to bare threads at the dags' tips (tip =
    1) and here and there between; a thin cream running stitch above it, a soft shadow under it."""
    w = w * (0.86 + 0.28 * K.fbm(along, d * 0, 4, 2, 383))
    grain = K.fbm(along, d, 16, 3, 381)
    worn = np.clip(K.sstep(0.60, 0.80, K.fbm(along, d, 6, 3, 382)) * 0.7 + tip * K.sstep(0.22, 0.42, grain), 0, 1)
    tape = d < w
    tc = C(TRIM) * (0.74 + 0.40 * n + 0.12 * (grain - 0.5))[..., None]
    tc = K.lerp(tc, C(TRIM_WORN) * (0.80 + 0.35 * grain[..., None]), worn * 0.9)
    tc = tc * (1 - 0.30 * K.sstep(0.0, -0.012, d))[..., None]  # the cloth's cut edge
    col = col * (1 - 0.26 * K.sstep(w + 0.05, w, d))[..., None]
    col = put(col, tape, tc)
    hgt = np.where(tape, hgt + 0.007, hgt)
    st = (np.abs(d - w - 0.020) < 0.0045) & K.dash(along, 0.046, 0.5)
    col = K.lerp(col, C("#B9B286"), st * 0.6)
    return np.clip(col, 0, 1), np.where(st, hgt + 0.003, hgt)


def st_band(U, V, isl):
    """The boots' linen bands, grey-buff: weave, a shadowed edge where the next turn lies over, grime."""
    g = bounds(isl)
    col, hgt, n = cloth(U, V, "#A3946F", "#B9AB86", "#74674C", 391, 0.015)
    d = T.edist(U, V, isl, "lr")
    col = col * (0.62 + 0.38 * K.sstep(0.0, 0.035, d))[..., None]
    st = (np.abs(d - 0.022) < 0.004) & K.dash(V, 0.03)
    col = K.lerp(col, C("#5E5038"), st * 0.7)
    vt = np.minimum(V - g[2], g[3] - V) * 0 + (V - g[2]) / max(1e-3, g[3] - g[2])
    mud = K.sstep(0.45, 0.70, K.fbm(U, V, 6, 4, 392) + 0.3 * K.sstep(0.6, 0.0, vt))
    return np.clip(K.lerp(col, C("#5A4B36"), mud * 0.55), 0, 1), hgt + 0.006 * K.sstep(0.0, 0.03, d)


def st_glove(U, V, isl):
    """The shooting glove: tan leather, darker sewn tips where the string runs, a seam round the hand."""
    g = bounds(isl)
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = g, dict(base="#8A6440", base2="#9C7650", vein_f=14, vein_w=0.004, vein_c=1.15, soft=True)
    col, hgt = T.st_leather(U, V, sub)
    vb = V - g[2]
    col = put(col, vb < 0.10, C("#64462E") * (0.85 + 0.3 * K.fbm(U, V, 8, 3, 401)[..., None]))
    col, hgt = seam(col, hgt, vb - 0.10, U)
    col, hgt = seam(col, hgt, np.mod(U + 0.075, 0.236) - 0.118, V, amt=0.6)
    return np.clip(col, 0, 1), hgt


def st_lowquiver(U, V, isl):
    """The quiver: dark brown hide with a canvas cover between its ends, a sewn-on leather panel facing out, laced along
    the top, punched triangles at the foot, scuffed."""
    g = bounds(isl)
    sub = K.Island("tmp", "leather")
    sub.gb, sub.params = g, dict(base="#3E2618", base2="#4E3222", vein_f=13, vein_w=0.004, vein_c=1.2)
    col, hgt = T.st_leather(U, V, sub)
    n = K.fbm(U, V, 5, 4, 411)
    Lr, Lv = g[1] - g[0], g[3] - g[2]
    # the canvas cover, grubby at its ends, sewn to the leather
    cc, ch, _ = cloth(U, V, "#B9A67E", "#CBBB95", "#8A7755", 412, 0.017)
    dv = np.minimum(V - g[2] - Lv * 0.13, g[2] + Lv * 0.90 - V)
    cc = cc * (0.70 + 0.30 * K.sstep(0.0, 0.10, dv))[..., None]
    cc = K.lerp(cc, C("#6E5C40"), K.sstep(0.55, 0.8, K.fbm(U, V, 5, 4, 413)) * 0.45)
    col, hgt = put(col, dv > 0, cc), np.where(dv > 0, ch + 0.006, hgt)
    col = put(col, (np.abs(dv - 0.022) < 0.005) & K.dash(U, 0.034), C("#4A3222"))
    uc = T.wrapd(U, g[0], Lr)  # 0 = facing away from the back
    v0, v1 = g[2] + Lv * 0.36, g[2] + Lv * 0.64
    q = np.maximum(uc / 0.15, np.abs(V - (v0 + v1) / 2) / ((v1 - v0) / 2))
    col = put(col, q < 1, C("#7A5232") * (0.82 + 0.35 * n[..., None]))
    col = put(col, (q > 0.86) & (q < 0.93) & K.dash(U + V, 0.03), C(THREAD))
    hgt = np.where(q < 1, hgt + 0.006, hgt)
    for f in (0.02,):
        vv = (V - g[2] - Lv * f) / 0.07
        tri = np.abs(np.mod(U / 0.055, 1.0) - 0.5) * 2 < 1 - vv
        m = tri & (vv > 0) & (vv < 1)
        col, hgt = put(col, m, col * 0.5), np.where(m, hgt - 0.006, hgt)
    ds = T.wrapd(U, g[0] + Lr * 0.25, Lr)
    cv = np.mod(V, 0.07) / 0.07 - 0.5
    lace = (np.abs(ds - np.abs(cv) * 0.05) < 0.008)
    col = put(col, lace, C("#5A3C26") * (0.8 + 0.3 * n[..., None]))
    hgt = np.where(lace, hgt + 0.007, hgt)
    col, hgt = T.scratches(col, hgt, U, V, 415, 0.5)
    vt = (V - g[2]) / Lv
    return np.clip(K.lerp(col, col * 1.4 + 0.03, K.sstep(0.14, 0.0, vt) * 0.5), 0, 1), hgt


def st_vane(U, V, isl):
    """Fletchings: goose cream (hen vanes) or the accent green (the cock vane): fine barbs slanting back from the quill,
    a few of them split, a shade along the shaft."""
    x, y = U / 0.075, V / 0.26
    barb = 0.5 + 0.5 * np.sin(2 * PI * (y * 20 - x * 5))
    split = (np.abs(np.mod(y * 3.1 - x * 0.8 + 0.2, 1.0) - 0.5) < 0.035) & (x > 0.45)
    base, dark = ("#F0E8D0", "#C9BA94") if isl.params.get("pale") else ("#58A860", "#33703C")
    col = K.lerp(C(base), C(dark), 0.30 * barb + 0.45 * K.sstep(0.30, 0.0, x))
    col = put(col, split, C(dark) * 0.8)
    return np.clip(np.broadcast_to(col, U.shape + (3,)), 0, 1), 0.0006 * barb


def st_quill(U, V, isl):
    """The brooch's feathers: a pheasant's, buff with dark chevrons and a pale quill."""
    x, y = (U - 0.05) / 0.05, V / 0.48
    barb = np.sin(2 * PI * (y * 34 - np.abs(x) * 5)) > 0.1
    col = K.lerp(C("#8E6A42"), C("#D2BC8E"), K.sstep(0.0, 0.6, y)) * (0.86 + 0.14 * barb)[..., None]
    col = put(col, (np.abs(np.mod(y * 6 + np.abs(x) * 0.7, 1.0) - 0.5) < 0.15) & (y > 0.1), C("#3E2A1C"))
    col = put(col, np.abs(x) < 0.09, C("#EDE2C8"))
    return np.clip(col, 0, 1), 0.002 * barb


def st_brooch(U, V, isl):
    """Old brass, dark in the grooves: a rim, eight punched rays, a boss."""
    x, y = U - 0.088, V - 0.088
    r, a = np.sqrt(x * x + y * y) / 0.088, np.arctan2(y, x)
    n = K.fbm(U, V, 14, 3, 421)
    col = C("#A8854A")[None, None, :] * (0.70 + 0.45 * n)[..., None]
    groove = (np.abs(r - 0.80) < 0.05) | (np.abs(r - 0.34) < 0.05) | ((np.abs(np.sin(4 * a)) < 0.16) & (r > 0.4) & (r < 0.74))
    col = put(col, groove, C("#4A3820"))
    col = put(col, (r > 0.86) | (r < 0.24), col * 1.22)
    return np.clip(col, 0, 1), np.where(groove, -0.006, 0.0)


STYLES = {
    "shirt": st_shirt, "trouser": st_trouser, "coat": st_coat, "mantle": st_mantle, "mantle_in": st_mantle_in, "band": st_band, "glove": st_glove,
    "lowquiver": st_lowquiver, "vane": st_vane, "quill": st_quill, "brooch": st_brooch,
}
MR = {"coat": (0.0, 0.62), "glove": (0.0, 0.66), "lowquiver": (0.0, 0.56), "vane": (0.0, 0.8), "quill": (0.0, 0.8),
      "brooch": (1.0, 0.45)}
