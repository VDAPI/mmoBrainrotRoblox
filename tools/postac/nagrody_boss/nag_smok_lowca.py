"""Dragonstalker (outfit_hunter_frostpeak), from Vaelgrath: a coat of the dragon's own hide (great pointed scales, the pale
plates of its belly on the chest), slate cloth stiff with frost, and one folded wing worn as a half cape from the left
shoulder: its wrist and claw stand over the shoulder, a comb of ice runs up its arm, the ice blue skin hangs to the knee.

The wing is on the left: the game's quiver (WeaponLooks.MOUNTS.quiver) stands behind the right shoulder, its foot at the
back's middle. Below the shoulder the wing keeps off the back, so the left arm has room to swing in the run.
Axes: +Y the back, +X the figure's left, Z up."""

import math

import numpy as np

import barwniki as D
from nagrody import Ornament, cells, fbm, grid, noise, step

L = D.hex_lin
HIDE, PALE, FROST, SLATE, STEEL, ICE, DEEP = "#8E989F", "#C3CACC", "#EAF4F8", "#2B333D", "#4A5560", "#7DB4D6", "#1C4668"


def scales(p, on, col, z, high, deep=0.80):
    """Great pointed scales in rows, an upper row over the lower one. `col`: across, a scale a unit; `z`: up, in studs.
    Every scale is folded along its middle (a lit and a shaded half), its rim is frosted, under it lies a dark gap."""
    q = z / high
    row = np.floor(q)
    v = q - row

    def one(r):  # the row's scale here: across from its middle -1..1, the scale's number, the depth of its rim
        c = col + 0.5 * (r % 2)
        k = np.floor(c)
        u = (c - k - 0.5) * 2
        return u, k + 31 * r, deep * (1 - np.abs(u) ** 1.35)
    u1, k1, e1 = one(row + 1)
    u0, k0, e0 = one(row)
    over = (1 - v) < e1
    t = np.where(over, e1 - (1 - v), v + e0)  # how far up from its rim
    u, k = np.where(over, u1, u0), np.where(over, k1, k0)
    under = np.where(over, 9, (1 - v) - e1)  # below the rim of the scale above
    who = np.abs(np.sin(k * 78.23) * 43758.5) % 1
    n = fbm(p.P, 7, 3, 4)
    c = L(HIDE) + (L(PALE) - L(HIDE)) * step(0.45, 0.0, t)[..., None]
    c = c * ((0.62 + 0.62 * n) * (0.78 + 0.42 * who) * np.where(u > 0, 0.80, 1.14))[..., None]
    crack = np.abs(noise(p.P, 9, 6) - 0.5)
    c = c * (1 - 0.45 * step(0.035, 0.01, crack) * step(0.1, 0.3, t))[..., None]
    c = c + (L(FROST) - c) * (0.85 * step(0.13, 0.05, t) * (0.55 + 0.45 * n))[..., None]
    c = c * (1 - 0.86 * step(0.20, 0.02, under))[..., None]
    p.lay(c, on)


def paint(p):
    coat = p.pl.of("L2_Kurta")
    torso = coat & (np.abs(p.x) < 0.80) & (p.z > 0.22)
    sleeve = coat & (np.abs(p.x) >= 0.62) & (p.z > 0.30) & ~(torso & (np.abs(p.x) < 0.70))
    skirt = coat & ~torso & ~sleeve
    p.even[coat] = 1  # the quilting and the stitches
    # the skirt: slate cloth, rime climbs up from the hem in long tongues
    y = D.lum(p.c)
    fold = np.clip(y / max(float(y[skirt].mean()), 1e-4), 0.35, 1.9) ** 0.8
    c = L(SLATE) * (fold * (0.8 + 0.4 * fbm(p.P, 8, 3)))[..., None]
    p.c[skirt] = c[skirt]
    p.m[skirt] = 1
    turn = np.arctan2(p.x, p.y)
    wave = lambda k, s: np.abs((turn * k + s) % 1 - 0.5) * 2  # noqa: E731
    rime = p.z + 0.80 - 0.40 * wave(2.07, 0.2) ** 2.2 - 0.22 * wave(5.1, 0.6) ** 2 - 0.10 * (fbm(p.P, 9, 9) - 0.5)
    p.lay(L("#5F8CAC") * (0.7 + 0.5 * fbm(p.P, 9, 4))[..., None], skirt * step(0.17, 0.02, rime) * 0.75)
    p.lay(L("#DCEAF1") * (0.75 + 0.4 * fbm(p.P, 13, 5))[..., None], skirt * step(0.03, -0.03, rime))
    # the hide; on the breast the broad pale plates of the dragon's belly
    wide = turn / (2 * math.pi)
    scales(p, torso.astype(float), wide * 9 + 0.5, p.z + 0.03 * np.sin(turn * 5), 0.27)
    side = np.where(p.x > 0, 1, -1)
    scales(p, sleeve.astype(float), np.arctan2((p.x - side * 0.955) * side, p.y) / (2 * math.pi) * 6 + 0.25, p.z + 0.1, 0.27)
    belly = torso & (p.N[..., 1] < -0.1)
    at = step(0.47, 0.44, np.abs(p.x) + 0.10 * (1.2 - p.z)) * belly
    q = (p.z + 0.30 * np.abs(p.x)) / 0.235 + 0.35
    v = q - np.floor(q)
    n = fbm(p.P, 6, 7, 4)
    c = (L("#A9B2B5") + (L("#E0E4E1") - L("#A9B2B5")) * step(0.55, 0.05, v)[..., None]) * (0.66 + 0.55 * n)[..., None]
    c = c * (1 - 0.8 * step(0.78, 0.98, v))[..., None] * (1 - 0.4 * step(0.03, 0.008, np.abs(noise(p.P, 8, 2) - 0.5)))[..., None]
    p.lay(c, at)
    p.shade(0.35, belly * step(0.05, 0.0, np.abs(np.abs(p.x) + 0.10 * (1.2 - p.z) - 0.47)))
    p.swap(["L1_Spodnia"], [("#4A4640 #5A554C #35322E", "#262C34"), ("#5A4A78 #2A2838", "#262C34")])
    dark = [("#4A3424 #6A4C34 #2E2018 #7E5C42", "#2E3035"), ("#5A3E72 #6E4E88 #3E2A52", "#46748F"), ("#C8D0D4 #9AA4AC", "#DCE8EE"), ("#C8A860 #8A6C30", "#A9B8C2"),
            ("#2C3844 #3E4C5A", "#39434E")]
    p.swap(["L5_Pasy", "L6_Pas"], dark)
    p.swap(["L7_Owijki"], [("#5A3E72 #6E4E88 #3E2A52", "#98A6B0"), ("#4A3424 #3A2A20 #6A4C34 #2E2018", "#30343B"), ("#C8D0D4 #9AA4AC", "#CFDCE4"), ("#2C2A30", "#2A2F37")], g=1.15)
    legs = p.pl.of("L7_Owijki").astype(float)
    # shins and forearms: rime on the upper edges, the forearms darker than the shins
    p.shade(0.42, legs * (p.z > -0.4) * (np.abs(p.x) > 0.7) * (p.z < 0.95) * step(0.10, 0.16, D.lum(p.c)))
    p.lay("#D6E6EE", legs * (p.N[..., 2] > -0.5) * step(-1.98, -2.10, p.z + 0.45 * (fbm(p.P, 5, 3) - 0.5)) * 0.65)
    pad = legs * (p.z > 0.98)  # the source's pad on the right shoulder: dark steel, its rims frosted
    p.even[pad > 0] = 1
    p.lay(L(STEEL) * np.clip(D.lum(p.c) / 0.04, 0.4, 1.8)[..., None], pad)
    p.lay(FROST, pad * step(0.60, 0.72, fbm(p.P, 8, 12, 3)) * 0.7)


def ornament(worn):
    o = Ornament()
    o.sharp = 38
    unit = lambda q: np.array(q, float) / np.linalg.norm(q)  # noqa: E731
    A = lambda *q: np.array(q, float)  # noqa: E731

    wrist = A(1.34, 0.74, 2.58)
    # the fingers: (the curve's middle handle, its tip), from the outer one to the skin's edge on the back
    fingers = [(A(2.24, 0.96, 2.02), A(1.96, 0.94, -0.16)), (A(1.72, 1.56, 1.45), A(1.30, 1.18, -1.08)), (A(0.98, 1.50, 1.50), A(0.76, 1.06, -0.50))]
    edge = (A(0.62, 0.68, 2.05), A(0.60, 0.62, 0.55))
    curves = [lambda t, m=m, e=e: (1 - t) ** 2 * wrist + 2 * t * (1 - t) * m + t * t * e for m, e in [*fingers, edge]]

    # the skin: a sheet between two fingers that sinks in the middle, its hem cut in an arc
    rows, across = 6, 4
    for i in range(3):
        a, b = curves[i], curves[i + 1]
        cut = (0.20, 0.20, 0.17)[i]

        def at(r, k, a=a, b=b, cut=cut):
            u, s = k / across, r / rows
            t = s * (1 - cut * 4 * u * (1 - u))
            q = a(t) * (1 - u) + b(t) * u
            return q - A(0.0, 0.20, 0) * 4 * u * (1 - u) * s
        for r in range(rows):
            for k in range(across):
                uv = [(k / across, 1 - r / rows), (k / across, 1 - (r + 1) / rows), ((k + 1) / across, 1 - (r + 1) / rows), ((k + 1) / across, 1 - r / rows)]
                q = [at(r, k), at(r + 1, k), at(r + 1, k + 1), at(r, k + 1)]
                if i % 2:
                    uv = [(1 - x, y) for x, y in uv]
                if r == 0:
                    o.both([q[0], q[1], q[2]], "blona", [((uv[0][0] + uv[3][0]) / 2, 1), uv[1], uv[2]])
                else:
                    o.both(q, "blona", uv)
    # the bones of the fingers, a claw at each end
    for i, (_, tip) in enumerate(fingers):
        r0 = (0.110, 0.100, 0.090)[i]
        ts = [0, 0.16, 0.36, 0.58, 0.80, 0.97]
        path = [curves[i](t) + A(0, 0.02, 0) for t in ts]
        o.tube(path, [r0 * w for w in (1.0, 0.82, 0.95, 0.70, 0.78, 0.50)], 5, "kosc", caps=False)
        d = unit(curves[i](1.0) - curves[i](0.9))
        o.tube([path[-1] - d * 0.02, path[-1] + d * 0.14, path[-1] + d * 0.36 - A(0, 0.07, 0)], [0.075, 0.060, 0], 5, "pazur", caps=False)

    # the arm of the wing: from the shoulder blade over the shoulder up to the wrist
    arm = [A(0.60, 0.50, 1.32), A(0.72, 0.60, 1.66), A(0.90, 0.72, 2.00), A(1.12, 0.77, 2.31), wrist + A(0, 0.02, 0.02)]
    o.tube(arm, [0.10, 0.17, 0.165, 0.135, 0.155], 7, "luska", v1=1.0)
    # the great claw of the wrist, bent over the shoulder to the front
    claw = [wrist + A(0.50 * math.sin(a * 1.5) ** 2 - 0.03 * a, -0.18 * a * a, 0.74 * math.sin(a * 1.45)) for a in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    o.tube(claw, [0.150, 0.150, 0.130, 0.100, 0.058, 0], 7, "pazur", caps=False)

    # the comb of ice up the arm and down the outer finger, highest by the wrist
    def spike(at, go, long, r):
        go = unit(go)
        o.shard(A(*at) - go * 0.06, A(*at) + go * long, r, "lod", 4, 0.6, 0.30, 1.12, 0.62)
    for q, go, long, r in ((A(0.76, 0.70, 1.84), (0.0, 0.85, 0.65), 0.42, 0.085), (A(0.90, 0.80, 2.08), (-0.08, 0.75, 0.8), 0.58, 0.100),
                           (A(1.05, 0.84, 2.31), (-0.08, 0.55, 1.0), 0.74, 0.110), (A(1.20, 0.86, 2.52), (0.02, 0.60, 1.0), 0.82, 0.115)):
        spike(q, go, long, r)
    for t, long in ((0.05, 0.62), (0.15, 0.54), (0.26, 0.46), (0.38, 0.36), (0.50, 0.27)):
        q = curves[0](t)
        d = unit(curves[0](t + 0.02) - q)
        spike(q + A(0.03, 0, 0), A(0.95, 0.30, 0) - d * 0.55, long, 0.055 + 0.07 * long)

    # three great scales over the left shoulder, the lowest first
    def scale(root, tip, wide, lift):
        root, tip = A(*root), A(*tip)
        ax = unit(tip - root)
        out = unit(root + tip - 2 * A(0.80, 0.0, 1.30))
        sd = unit(np.cross(ax, out))
        out = np.cross(sd, ax)
        m = root + (tip - root) * 0.45 + out * lift
        rim = [root - sd * wide * 0.62, root + (tip - root) * 0.45 - sd * wide, tip, root + (tip - root) * 0.45 + sd * wide, root + sd * wide * 0.62]
        uv = [(0.18, 0.98), (0.0, 0.55), (0.5, 0.0), (1.0, 0.55), (0.82, 0.98)]

        def put(pts, uvs):
            if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ out < 0:
                pts, uvs = pts[::-1], uvs[::-1]
            o.face(pts, "tarcza", uvs)
        ridge, top = m, root + out * lift * 0.6
        for a, b, ua, ub in ((0, 1, uv[0], uv[1]), (1, 2, uv[1], uv[2])):
            pts = [top if a == 0 else ridge, rim[a], rim[b]]
            put(pts, [(0.5, 0.98 if a == 0 else 0.5), ua, ub])
        put([top, rim[1], ridge], [(0.5, 0.98), uv[1], (0.5, 0.5)])
        put([ridge, rim[2], rim[3]], [(0.5, 0.5), uv[2], uv[3]])
        put([top, ridge, rim[3]], [(0.5, 0.98), (0.5, 0.5), uv[3]])
        put([top, rim[3], rim[4]], [(0.5, 0.98), uv[3], uv[4]])
        low = [q - out * 0.02 for q in rim]
        flip = np.cross(low[1] - low[0], low[2] - low[0]) @ out > 0
        o.face(low[::-1] if flip else low, "tarcza", uv[::-1] if flip else uv)
    for y, w in ((-0.27, 0.23), (0.24, 0.23)):
        scale((1.10, y, 1.60), (1.50, y * 1.45, 1.02), w, 0.10)
    scale((0.98, -0.02, 1.72), (1.52, -0.02, 1.18), 0.27, 0.12)
    for y, w in ((-0.25, 0.22), (0.26, 0.22)):
        scale((0.76, y, 1.82), (1.24, y * 1.5, 1.52), w, 0.09)
    scale((0.68, 0.0, 1.86), (1.26, 0.0, 1.64), 0.26, 0.10)

    # --- swatches
    def skin(w, h):
        """Ice blue skin: deep at the wrist and beside the bones, pale to the hem, white rime on it; veins like cracks in ice."""
        u, v, q = grid(w, h)
        n = fbm(q * (3, 4, 1), 1.0, 2, 4)
        t = np.clip(1 - v + 0.25 * (n - 0.5), 0, 1)
        c = L(DEEP) + (L("#4F93BE") - L(DEEP)) * step(0.0, 0.45, t)[..., None]
        c = c + (L("#A5D2EA") - c) * step(0.45, 0.95, t)[..., None]
        c = c * (0.70 + 0.55 * n)[..., None]
        c = c * (0.50 + 0.50 * step(0.0, 0.17, np.minimum(u, 1 - u)))[..., None]
        _, e, who = cells(q * (3.2, 5.5, 1), 1.0, 4)
        c = c * (0.80 + 0.42 * who)[..., None]
        c = c + (L("#CBE8F6") - c) * (0.70 * step(0.05, 0.015, e))[..., None]
        rime = v - 0.07 - 0.20 * np.abs((u * 5 + 0.3 * n) % 1 - 0.5) * 2 * noise(q * (6, 1, 1), 1.0, 9)
        return c + (L("#F2FAFD") - c) * step(0.03, -0.015, rime)[..., None]

    def bone(w, h):
        u, v, q = grid(w, h)
        n = fbm(q * (5, 14, 1), 1.0, 3, 4)
        c = L("#AEB7BA") * (0.55 + 0.85 * n)[..., None]
        ring = np.abs((v * 9 + 0.12 * np.sin(u * 6.28)) % 1 - 0.5)
        return c * (1 - 0.55 * step(0.42, 0.49, ring))[..., None]

    def hide(w, h):
        u, v, q = grid(w, h)
        r = np.floor(v * 7)
        f = v * 7 - r
        x = np.abs((u * 5 + 0.5 * (r % 2)) % 1 - 0.5) * 2
        t = f - 0.45 * x ** 1.4
        c = L("#A3ADB1") * (0.60 + 0.7 * fbm(q * (8, 8, 1), 1.0, 5, 3))[..., None]
        c = c + (L(FROST) - c) * (0.7 * step(0.16, 0.05, np.abs(t - 0.1)))[..., None]
        return c * (1 - 0.8 * step(0.06, -0.04, t))[..., None]

    def horn(w, h):  # dark at the root, steel, a pale point
        u, v, q = grid(w, h)
        n = fbm(q * (9, 3, 1), 1.0, 1, 4)
        c = L("#1C232B") + (L("#64727E") - L("#1C232B")) * step(0.02, 0.35, v)[..., None]
        c = c + (L("#D9E6EC") - c) * step(0.25, 0.68, v)[..., None]
        return c * (0.65 + 0.7 * n)[..., None]

    def ice(w, h):  # facets: every side of the spike its own light
        u, v, q = grid(w, h)
        side = np.floor(u * 4).astype(int) % 4
        k = np.array([1.0, 0.58, 1.12, 0.74])[side]
        c = L("#2F78AA") + (L("#8FCBEA") - L("#2F78AA")) * step(0.02, 0.45, v)[..., None]
        c = c + (L("#F4FBFE") - c) * step(0.42, 0.92, v)[..., None]
        c = c * (k * (0.85 + 0.3 * fbm(q * (6, 4, 1), 1.0, 7)))[..., None]
        rim = np.abs((u * 4 + 0.5) % 1 - 0.5)
        return c + (L("#F4FBFE") - c) * (0.75 * step(0.10, 0.04, rim))[..., None]

    def shield(w, h):  # a great scale: cracked grey hide, a frosted rim
        u, v, q = grid(w, h)
        x = np.abs(u - 0.5) * 2
        low = np.where(v < 0.55, v / 0.55 - x, 1 - x)  # 0 on the rim
        c = L("#8C979E") * (0.55 + 0.8 * fbm(q * (5, 5, 1), 1.0, 4, 4))[..., None] * np.where(u > 0.5, 0.86, 1.1)[..., None]
        _, e, _ = cells(q * (5, 5, 1), 1.0, 2)
        c = c * (1 - 0.6 * step(0.06, 0.02, e))[..., None]
        c = c * (0.45 + 0.55 * step(1.0, 0.72, v))[..., None]
        return c + (L(FROST) - c) * (0.9 * step(0.20, 0.09, low + 0.12 * (noise(q * (9, 9, 1), 1.0, 5) - 0.5)))[..., None]
    return o, {"blona": (200, 320, skin), "kosc": (40, 160, bone), "luska": (120, 128, hide), "pazur": (48, 96, horn), "lod": (64, 96, ice), "tarcza": (96, 112, shield)}


OUTFIT = ("outfit_hunter_frostpeak", {
    "look": "nag_smok_lowca", "name": "Łowca Smoków", "base": "cien", "off": ["L3_Kaptur", "L4_Szal"], "paint": paint, "ornament": ornament, "source_hair": "none",
    "gloss": {"blona": (0.0, 0.42), "kosc": (0.0, 0.6), "luska": (0.0, 0.6), "pazur": (0.15, 0.32), "lod": (0.0, 0.18), "tarcza": (0.05, 0.5)},
})
