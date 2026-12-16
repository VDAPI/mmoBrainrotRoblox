"""Outfit "Zakon Lampy" (postac.zakon_lampy): the Priest's battle-cleric kit on body B v3 (tools/postac/cialo_b.py).

Brief (Producent, R03): the signature read from the player's camera (behind, above) is a big brass lantern hanging
at the belt (it swings on its own bone; the flame in the game is a Neon part + PointLight, see WPISY.md) and a
chainmail hauberk under a shorter olive-grey linen surplice (the mail skirt shows under it). Details: a round
shield-medallion with the lantern sign on the chest, leather straps crossed over the chest, red wax seals with
parchment ribbons (a warm accent, never blood), leather-and-steel pauldrons, a monk's hood or collar, bracers,
boots. Palette clearly apart from the Dawn Priest (white + gold + halo): olive-grey linen, steel, brown leather,
lantern brass, red wax, dusk navy.

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas):
  L1_Przeszywanica  navy quilted gambeson: torso, fitted sleeves to the wrist; dark trousers
  L2_Kolczuga       the mail hauberk: torso, a split skirt to the knee with a dagged hem and brass rings, sleeves
                    (v1a to the elbow, v1b to the forearm)
  L3_Komza          the olive-grey linen surplice: v1a with wide sleeves to above the elbow and a monk's hood lying
                    on the shoulders (a pointed lobe down the back), v1b a sleeveless tabard (open sides) with a
                    navy scapular front and back and a standing monk's collar; the lantern sign on the back
  L4_Pas            the belt with a brass buckle, two leather straps crossed over the chest, a pouch, the lantern's
                    iron hook
  L5_Zbroja         pauldrons (leather under a steel cap and two lames, brass rivets), bracers with a steel plate
  L5_Ozdoby         the shield-medallion (steel, brass rim, the lantern sign, an amber stone), three wax seals with
                    parchment ribbons
  L5_Latarnia       the lantern (rigid, own bone "Lantern" under LowerTorso: it swings back in the walk and the run):
                    a six-sided brass frame, amber glass, a pierced roof, a ring, a short chain
  L5_Drzewce        v5: the crook staff up the back (ash, iron crook and ferrule, brass collar, leather bands)
  L6_Buty           tall leather boots with a turned cuff, a strap with a brass buckle

Versions: v1a (surplice with sleeves, hood, short mail sleeves) and v1b (sleeveless tabard, scapular, standing
collar, long mail sleeves) are the two explored variants; v1a was chosen (the hood and the lantern sign on the olive
back read from the player camera, v1b's navy stripe read as a plain band). v2 = v1a + a 1.5x lantern (v1: 1.3),
navy silk ribbons on the seals (cream strips read as fangs), the mail closed further in front, a hood tassel.
v3 (default) = v2 + a pointed hood lobe (the emblem below it shows whole), a bigger lantern sign on the back, the
surplice's front split closed, the boot cuff 0.07 lower (the bent knee no longer dips into it).
v4 (critic 4.2 on v3) = v3 + a hood with body (a twisted roll round the neck, the bag a full pointed pocket
standing ~0.3 off the shoulder blades, the tassel at its point), a navy scapular down the front with thread lamps and
flames (it covers the front split; a dark underlap behind the split), the medallion 20 % bigger, the lantern 0.31
further out on a longer chain (it hangs below the swinging hand and shows beside the thigh from the front), panes 15 %
brighter, slimmer boot shafts (cuff 0.1 lower), the surplice worn (hem rubbed dark, dirt under the arms, patches), the
mail skirt 0.05 roomier at the left thigh, and a lantern-vs-legs/boots/hand test.
v5 (default; critic 3.8 on v4: the signature did not read from the player camera, the torso a plain tube) = v4 +
the lantern moved to a short ash crook staff strapped up the right of the back (new layer L5_Drzewce, rigid on
UpperTorso): it hangs from the crook's hook beside the head over the right shoulder (bone "Lantern" now under
UpperTorso), its body ~35 % bigger (radial 2.0, height 1.72 vs 1.5), so from both player cameras it is a bright
plate apart from the body's outline (like the Dawn Priest's halo); the surplice's skirt in three panels with side
slits (the mail shows in them), its hem flared 18 % and the waist cinched; the mail 0.15 longer; the hood's bag a
real lump (0.5 off the back, the point mid-back) and the roll r 0.16; seals 1.5x; the surplice's AO 30 % lighter,
less grime, wider embroidered cuffs and the slits bound in navy with thread flames.
Shared fixes for all: grid quads split into triangles along the lining's diagonal, the lining skinned like its outer
vertex, a light AO on the linings, the skirts kept out of the hanging hands.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/zakon_lampy.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|v5] [--no-render] [--fast] [--preview]  (env ZL_PROBE / ZL_DEBUG: debug probes,
     ZL_PLAYER: only the two player cameras)
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import zakon_lampy_geo as G  # noqa: E402
import zakon_lampy_paint as P  # noqa: E402
import zakon_lampy_kit as K  # noqa: E402
from zakon_lampy_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402
from zakon_lampy_kit import (w_trunk, w_arm, w_leg, w_foot, head_bvh, push_out_head, fold_rows,  # noqa: E402
                             gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
FEAT = {}

for _s, _p in (("wool", (0.9, 0.0, 0.25, 0.0)), ("mail", (0.42, 0.85, 0.0, 0.0)), ("steel", (0.34, 0.9, 0.0, 0.0)),
               ("wax", (0.4, 0.0, 0.0, 0.0)), ("glass", (0.14, 0.0, 0.0, 0.0))):
    K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["linen"] = (0.9, 0.0, 0.1, 0.0)
K.SLOT_PROPS["crystal"] = (0.12, 0.0, 0.0, 0.0)
K.SLOT_PROPS["gem"] = (0.12, 0.0, 0.0, 0.0)
K.SLOT_PROPS["metal"] = (0.36, 0.9, 0.0, 0.0)

# palette (biblia stylu: 3 colours + metal, one warm accent)
KOMZA = "#878369"  # olive-grey linen surplice
KOMZA_D = "#6B6852"
KOMZA_IN = "#7C7861"
NAVY = "#1E2A44"  # dusk navy: hood / scapular, hem bands
NAVY_L = "#2B3A5A"
GAMB = "#28354F"  # quilted gambeson
MAIL = "#7E858C"
STEEL = "#8C9298"
STEEL_D = "#6E747B"
LEATHER = "#5A3D28"
LEATHER_D = "#3B2A1F"
LEATHER_L = "#76533A"
BRASS = "#B08A4A"
BRASS_L = "#D2B06A"
THREAD = "#C9A55A"  # brass-coloured thread
WAX = "#A2442F"
WAX_D = "#73291C"
RIBBON = "#C4B593"
TROUSERS = "#4A4136"
AMBER = "#FFB35C"
FLAME = "#E0782A"
IRON = "#4A4A4C"


def v2():
    return VARIANT in ("v2", "v3", "v4", "v5")


def v3():
    return VARIANT in ("v3", "v4", "v5")


def v4():
    return VARIANT in ("v4", "v5")


def v5():
    return VARIANT == "v5"


def feat(name):
    return FEAT.get(name, False)


def set_variant(v):
    global VARIANT
    VARIANT = v
    FEAT.clear()
    if v == "v1b":
        FEAT.update({"hood": False, "scapular": True, "sleeves": False, "tabard": True, "mail_long": True})
    else:  # v1a and the versions built on it
        FEAT.update({"hood": True, "scapular": False, "sleeves": True, "tabard": False, "mail_long": False})


# ---------------------------------------------------------------------------------------------------------------
# skirts (body B v3: soles at -2.223) and weights (from Kapłan Świtu v4)

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76, -2.10]
SK_A = [0.700, 0.732, 0.772, 0.832, 0.882, 0.932, 0.979, 1.019, 1.059]
SK_B = [0.442, 0.462, 0.500, 0.550, 0.590, 0.630, 0.670, 0.708, 0.748]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]
SK_AMP = [0.0, 0.004, 0.012, 0.022, 0.032, 0.040, 0.047, 0.053, 0.058]
SK_N = 2.3
LOWER = 0.7


def w_skirt(p, band=0.42, lower=LOWER, soft=0.3, back=0.15):
    """Kapłan v4: the thigh's pull on the front and side panels 30% lower (to the LowerTorso), a wide left/right
    blend (no hard wedges at the run's +-46 deg thigh)."""
    r = math.hypot(p.x, p.y) or 1.0
    k = soft * (1.0 - ss(0.2, 0.7, p.y / r)) + back * ss(0.3, 0.8, p.y / r)
    w = w_trunk(p, max(band, 0.42), lower * (1 - k))
    out, moved = {}, 0.0
    for b, v in w.items():
        if "Leg" in b:
            out[b] = v * (1 - k)
            moved += v * k
        else:
            out[b] = v
    if moved > 0:
        out["LowerTorso"] = out.get("LowerTorso", 0.0) + moved
    return out


def torso_w(p):
    up = ss(0.32, 0.64, p.z)
    return {"UpperTorso": up, "LowerTorso": 1 - up} if up < 1 else {"UpperTorso": 1.0}


def skirt_at(z, out=0.0):
    zs = SK_Z[::-1]
    a, b, cy, amp = tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))
    k = 1.0 + 0.18 * ss(0.20, -2.10, z)
    return a * k + out, b * k + out, cy, amp


def clamp_hands(rows, xmax):
    """Keeps the skirts' sides out of the hanging hands (body B: the hand's inner face at |x| ~0.84, z -0.35..0.1):
    |x| at most xmax there, blended out above and below."""
    for row in rows:
        for q in row:
            k = ss(0.25, 0.05, q.z) * ss(-0.75, -0.45, q.z)
            lim = lerp(9.0, xmax, k)
            if abs(q.x) > lim:
                q.x = math.copysign(lim, q.x)


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


def hull_r(bvh, z, t, cy=0.0):
    """Radius of the horizontal hull of the surfaces in bvh at height z along angle t (radians) from (0, cy)."""
    hits = []
    for a in range(0, 360, 8):
        ar = math.radians(a)
        o = Vector((3.0 * math.cos(ar), cy + 3.0 * math.sin(ar), z))
        h = bvh.ray_cast(o, Vector((-math.cos(ar), -math.sin(ar), 0)), 3.5)
        if h[0] is not None:
            hits.append((h[0].x, h[0].y - cy))
    if len(hits) < 3:
        return 0.6
    return hull_radius(hits, t)


def ray_front(bvh, x, z, dy=-1.0, start=3.0, default=-0.5):
    """The outermost surface point at (x, z) seen from the front (dy -1) or from the back (dy +1)."""
    hit = bvh.ray_cast(Vector((x, dy * start, z)), Vector((0, -dy, 0)), 2 * start)
    if hit[0] is None:
        return Vector((x, default * -dy * -1 if dy < 0 else -default, z)), Vector((0, dy, 0))
    n = hit[1].normalized()
    if n.y * dy < 0:
        n = -n
    return hit[0], n


def ray_down(bvh, x, y, default=1.75):
    hit = bvh.ray_cast(Vector((x, y, 3.2)), Vector((0, 0, -1)), 6.0)
    if hit[0] is None:
        return Vector((x, y, default)), Z.copy()
    n = hit[1].normalized()
    if n.z < 0:
        n = -n
    return hit[0], n


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_band(*a, **kw):
    return lambda cv: P.band(cv, *a, **kw)


def lay_linen_folds(period=0.36, amount=0.06):
    def f(cv):
        warp = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.5), cv.rng) * 0.6
        ph = 2 * math.pi * cv.su / period + warp * 2.5
        fold = np.sin(ph) * 0.65 + np.sin(ph * 0.47 + 1.3) * 0.35
        env = 0.5 + 0.5 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.9), cv.rng)
        k = 1 + amount * env * np.where(fold < 0, fold * 1.3, fold * 0.6)
        k *= 1 - 0.08 * (1 - np.clip(cv.sv / max(1e-3, 0.3 * cv.H), 0, 1))
        cv.mul(k)
    return f


def lay_wear(amount=0.10, hem=0.25, tint="#5C5442"):
    """Road dust at the hem (no tears)."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.05), cv.rng)
        dust = np.clip(1 - cv.sv / hem, 0, 1) ** 2.0 * (0.7 + 0.3 * n) * 0.3
        t = P.hexf(tint)
        cv.img = cv.img * (1 - amount * dust[..., None]) + t[None, None, :] * (amount * 0.6 * dust[..., None])
    return f


def lay_sewn_seams(fracs, dark=0.78, light=1.06):
    def f(cv):
        lw = max(2, int(0.022 * cv.ppu))

        def path(fr, off):
            pts = []
            for yy in range(0, cv.h, 2):
                sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                pts.append(cv.px(fr * cv.half_at(sv) + off, sv))
            return pts
        m = Image.new("L", (cv.w, cv.h), 0)
        hl = Image.new("L", (cv.w, cv.h), 0)
        st_ = Image.new("L", (cv.w, cv.h), 0)
        dm, dh, ds = ImageDraw.Draw(m), ImageDraw.Draw(hl), ImageDraw.Draw(st_)
        for fr in fracs:
            dm.line(path(fr, 0.0), fill=255, width=lw)
            dh.line(path(fr, 0.024), fill=255, width=max(1, lw // 2))
            pts = path(fr, -0.03)
            step = max(3, int(0.05 * cv.ppu))
            for k in range(0, len(pts) - 2, step):
                ds.line((pts[k], pts[min(len(pts) - 1, k + max(1, step // 3))]), fill=255, width=1)
        a = np.asarray(m, np.float32) / 255.0
        b = np.asarray(hl, np.float32) / 255.0
        c = np.asarray(st_, np.float32) / 255.0
        cv.img = cv.img * ((1 - (1 - dark) * a) * (1 + (light - 1) * b) * (1 - 0.12 * c))[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.35 * a)
    return f


def lay_creases(n=8, top_frac=0.35, seed=3, strength=0.14):
    def f(cv):
        r = random.Random(seed)
        dark = Image.new("L", (cv.w, cv.h), 0)
        lit = Image.new("L", (cv.w, cv.h), 0)
        dd, dl = ImageDraw.Draw(dark), ImageDraw.Draw(lit)
        for i in range(n):
            su = (-0.9 + 1.8 * (i + r.uniform(0.2, 0.8)) / n) * cv.W / 2
            sv0 = cv.H * r.uniform(0.92, 1.0)
            sv1 = cv.H * (1 - top_frac * r.uniform(0.6, 1.2))
            bend = r.uniform(-0.05, 0.05)
            pts = [(su + bend * math.sin(math.pi * t), sv0 + (sv1 - sv0) * t) for t in np.linspace(0, 1, 14)]
            for k in range(len(pts) - 1):
                w = max(1, int((0.03 * (1 - k / len(pts))) * cv.ppu))
                (x0, y0), (x1, y1) = cv.px(*pts[k]), cv.px(*pts[k + 1])
                dd.line((x0, y0, x1, y1), fill=255, width=w)
                dl.line((x0 + w, y0, x1 + w, y1), fill=160, width=max(1, w // 2))
        a = np.asarray(dark.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
        b = np.asarray(lit.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
        cv.img = cv.img * ((1 - strength * a) * (1 + 0.06 * b))[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.25 * a)
    return f


def lay_band_shadows(bands, below=0.18, above=0.08, reach=0.035, edges=None):
    def f(cv):
        k = np.ones_like(cv.sv)
        for lo, hi in bands:
            d_below = lo - cv.sv
            d_above = cv.sv - hi
            k *= 1 - below * np.where(d_below > 0, np.exp(-d_below / reach), 0.0)
            k *= 1 - above * np.where(d_above > 0, np.exp(-d_above / reach), 0.0)
        if edges is not None and not cv.closed:
            d = cv.edge - edges
            k *= 1 - below * np.where(d > 0, np.exp(-d / reach), 0.0)
        cv.mul(k.astype(np.float32))
    return f


def lay_quilt(spacing=0.13, amount=0.20, stitch="#4A5A78"):
    """Quilted gambeson: diamond channels (darker stitched lines, the padding puffed and lit between them)."""
    def f(cv):
        a = (cv.su + cv.sv) / spacing
        b = (cv.su - cv.sv) / spacing
        fa, fb = a - np.floor(a), b - np.floor(b)
        la = np.exp(-(np.minimum(fa, 1 - fa) / 0.07) ** 2)
        lb = np.exp(-(np.minimum(fb, 1 - fb) / 0.07) ** 2)
        line = np.maximum(la, lb)
        puff = np.sin(np.pi * fa) * np.sin(np.pi * fb)
        lit = np.clip(0.5 - fa, -0.5, 0.5) * 0.5 + np.clip(0.5 - fb, -0.5, 0.5) * 0.2
        cv.mul(1 - amount * 0.9 * line + amount * 0.35 * (puff - 0.5) + amount * 0.25 * lit * puff)
        sc = P.hexf(stitch)
        dash = (np.sin((cv.su - cv.sv) * cv.ppu * 0.9) > 0.2) * la + (np.sin((cv.su + cv.sv) * cv.ppu * 0.9) > 0.2) * lb
        dash = np.clip(dash, 0, 1) * 0.45
        cv.img = cv.img * (1 - dash[..., None]) + sc[None, None, :] * dash[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.5 * line) + 0.25 * puff
    return f


def lay_mail(ring=0.052, gap="#26292D", hi="#C7CDD3"):
    """Riveted chainmail: staggered rows of rings (a dark hole, a lit upper-left arc, dark gaps between rings),
    each ring raised in the height map."""
    def f(cv):
        rh = ring * 0.62
        row = np.floor(cv.sv / rh)
        off = np.where(row % 2 == 0, 0.0, 0.5)
        u = cv.su / ring + off
        cu = u - np.floor(u) - 0.5
        cvv = (cv.sv / rh - row) - 0.5
        dx, dy = cu, cvv * 0.62 / 0.58
        d = np.sqrt(dx * dx + dy * dy)
        ring_m = np.clip(1 - np.abs(d - 0.34) / 0.13, 0, 1)
        hole = d < 0.2
        ang = np.arctan2(-dy, dx)
        lit = np.clip(np.cos(ang - 2.3), 0, 1)
        base_ = cv.img.copy()
        g = P.hexf(gap)
        h = P.hexf(hi)
        k = (0.78 + 0.32 * ring_m)[..., None]
        img = base_ * k
        img = np.where(hole[..., None], img * 0.35 + g[None, None, :] * 0.65, img)
        between = (ring_m < 0.05) & ~hole
        img = np.where(between[..., None], img * 0.55 + g[None, None, :] * 0.45, img)
        img = img * (1 - 0.45 * (lit * ring_m)[..., None]) + h[None, None, :] * (0.45 * lit * ring_m)[..., None]
        cv.img = img
        cv.hgt = np.maximum(cv.hgt, 0.6 * ring_m) - 0.4 * hole
    return f


def lay_mail_hem(col=BRASS, h=0.06):
    """A row of brass rings along the mail's hem (the dagged edge)."""
    def f(cv):
        m = cv.sv < h
        rings = lay_mail(0.05, gap="#3A2A12", hi="#F0D38E")
        c2 = P.Canvas(cv.w, cv.h, cv.W, cv.H, closed=cv.closed, seed=5)
        c2.img[:] = P.hexf(col)[None, None, :]
        c2.su, c2.sv = cv.su, cv.sv
        rings(c2)
        cv.img = np.where(m[..., None], c2.img, cv.img)
        cv.hgt = np.where(m, c2.hgt, cv.hgt)
    return f


def lay_lamp_emblem(sv_c, size, col=THREAD, core=AMBER, rays=True, ring=True, su_c=0.0, dark="#2A2618"):
    """The order's sign: a big lantern (lit window, flame), a ring round it and thin rays, in couched thread."""
    def f(cv):
        g = P.rgb8(P.hexf(col))
        gd = P.rgb8(P.hexf(col) * 0.62)
        sh = P.rgb8(P.hexf(dark))

        def draw(d):
            x, y = cv.px(su_c, sv_c if sv_c >= 0 else cv.H + sv_c)
            R = size * cv.ppu
            lw = max(2, int(0.022 * cv.ppu))
            if rays:
                for k in range(16):
                    a = 2 * math.pi * k / 16 + math.pi / 16
                    L0, L1 = R * 1.05, R * (1.45 if k % 2 == 0 else 1.28)
                    d.line((x + math.cos(a) * L0 + 2, y + math.sin(a) * L0 + 2, x + math.cos(a) * L1 + 2,
                            y + math.sin(a) * L1 + 2), fill=sh, width=lw)
                    d.line((x + math.cos(a) * L0, y + math.sin(a) * L0, x + math.cos(a) * L1, y + math.sin(a) * L1),
                           fill=g if k % 2 == 0 else gd, width=lw)
            if ring:
                e = R * 0.98
                d.ellipse((x - e + 2, y - e + 2, x + e + 2, y + e + 2), outline=sh, width=lw + 1)
                d.ellipse((x - e, y - e, x + e, y + e), outline=g, width=lw + 1)
                e2 = R * 0.90
                d.ellipse((x - e2, y - e2, x + e2, y + e2), outline=gd, width=max(1, lw // 2))
            P.lamp_glyph(d, x, y + R * 0.06, R * 0.74, g, core=P.rgb8(P.hexf(core)), flame=P.rgb8(P.hexf(FLAME)),
                         line=sh)
        cv.overlay(draw, relief=1.0)
    return f


def lay_scap_glyphs(items, col=THREAD, dark="#141B2C"):
    """v4 scapular: lamps and flames in couched thread down the strip (items: (sv from the bottom, kind, size))."""
    def f(cv):
        g = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(dark))
        core = P.rgb8(np.clip(P.hexf(AMBER) * 1.1, 0, 1))
        fl = P.rgb8(P.hexf(FLAME))

        def draw(d):
            for sv, kind, size in items:
                if sv > cv.H - 0.06:
                    continue
                x, y = cv.px(0.0, sv)
                R = size * cv.ppu
                if kind == "lamp":
                    P.lamp_glyph(d, x, y, R, g, core=core, flame=fl, line=sh)
                else:
                    o = max(1, int(R * 0.08))
                    P.flame_glyph(d, x + o, y + o, R, sh)
                    P.flame_glyph(d, x, y, R, g, inner=core)
        cv.overlay(draw, relief=1.0)
    return f


def lay_grime(spots, amount=0.16, tint="#4E4836", seed=5):
    """v4: dirt and rubbed wear 1-2 tones darker: spots = [(su as a fraction of the half width, sv, radius)]."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.06), np.random.default_rng(seed))
        m = np.zeros_like(cv.sv)
        for fu, sv, r in spots:
            su = fu * cv.half_at(sv)
            d = np.sqrt((cv.su - su) ** 2 + ((cv.sv - sv) * 1.3) ** 2) / r
            m = np.maximum(m, np.clip(1 - d, 0, 1) ** 1.4)
        m = m * (0.55 + 0.45 * n)
        t = P.hexf(tint)
        cv.img = cv.img * (1 - amount * m[..., None]) + t[None, None, :] * (amount * 0.45 * m[..., None])
    return f


def lay_hem_grime(h=0.16, amount=0.22, tint="#4A4232", seed=9):
    """v4: the hem rubbed dark and frayed: a darker band with a ragged top edge and a few lighter thread-bare
    flecks just above the hem band."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.04), rng)
        top = h * (0.75 + 0.5 * n)
        m = np.clip((top - cv.sv) / (0.5 * h), 0, 1)
        t = P.hexf(tint)
        cv.img = cv.img * (1 - amount * m[..., None]) + t[None, None, :] * (amount * 0.4 * m[..., None])
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.015), rng)
        fleck = (n2 > 0.80) & (cv.sv > 0.15) & (cv.sv < 0.30)
        cv.img = np.where(fleck[..., None], cv.img * 1.10, cv.img)
    return f


def lay_patches(items, seed=7):
    """v4: sewn-on linen patches: items = [(su fraction, sv, w, h, tone)] (tone multiplies the cloth), a dark
    edge and dashed stitches round each."""
    def f(cv):
        st_ = Image.new("L", (cv.w, cv.h), 0)
        ed = Image.new("L", (cv.w, cv.h), 0)
        ds, de = ImageDraw.Draw(st_), ImageDraw.Draw(ed)
        tone = np.ones_like(cv.sv)
        for fu, sv, w, h, k in items:
            su = fu * cv.half_at(sv)
            x0, y0 = cv.px(su - w / 2, sv + h / 2)
            x1, y1 = cv.px(su + w / 2, sv - h / 2)
            inside = (np.abs(cv.su - su) < w / 2) & (np.abs(cv.sv - sv) < h / 2)
            tone = np.where(inside, k, tone)
            lw = max(1, int(0.012 * cv.ppu))
            de.rectangle((x0, y0, x1, y1), outline=255, width=lw)
            inset = max(2, int(0.018 * cv.ppu))
            step = max(3, int(0.035 * cv.ppu))
            for xx in range(int(x0) + inset, int(x1) - inset, step):
                ds.line((xx, y0 + inset, xx + step // 2, y0 + inset), fill=255, width=1)
                ds.line((xx, y1 - inset, xx + step // 2, y1 - inset), fill=255, width=1)
            for yy in range(int(y0) + inset, int(y1) - inset, step):
                ds.line((x0 + inset, yy, x0 + inset, yy + step // 2), fill=255, width=1)
                ds.line((x1 - inset, yy, x1 - inset, yy + step // 2), fill=255, width=1)
        a = np.asarray(ed, np.float32) / 255.0
        b = np.asarray(st_, np.float32) / 255.0
        cv.img = cv.img * (tone * (1 - 0.30 * a) * (1 - 0.25 * b))[..., None]
        cv.hgt = np.maximum(cv.hgt, 0.25 * (tone != 1.0))
        cv.hgt = np.minimum(cv.hgt, np.where(a > 0, -0.3, cv.hgt))
    return f


def lay_stitch_edges(col="#C9A878", inset=0.022, dash=0.03):
    """Saddle stitching along both long edges of a strap (open grid) or along the top and bottom of a band."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            step = max(3, int(dash * cv.ppu))
            lw = max(1, int(0.008 * cv.ppu))
            if not cv.closed:
                for side in (-1, 1):
                    pts = []
                    for yy in range(0, cv.h, 1):
                        sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                        pts.append(cv.px(side * (cv.half_at(sv) - inset), sv))
                    for k in range(0, len(pts) - step, 2 * step):
                        d.line((pts[k], pts[k + step]), fill=c, width=lw)
            else:
                for sv in (inset, cv.H - inset):
                    _, y = cv.px(0, sv)
                    for x in range(0, cv.w - step, 2 * step):
                        d.line((x, y, x + step, y), fill=c, width=lw)
        cv.overlay(draw, relief=-0.3)
    return f


def lay_rivets(svs, n, col=BRASS_L, r=0.018, us=None):
    """Rows of round rivets (a lit dome, a dark rim) at heights svs across the piece."""
    def f(cv):
        c, hl, sh = P.rgb8(P.hexf(col)), P.rgb8(P.hexf("#FFF0C4")), P.rgb8(P.hexf("#2A2016"))

        def draw(d):
            for sv in svs:
                svv = sv if sv >= 0 else cv.H + sv
                half = cv.half_at(svv)
                cols = us if us is not None else [(-1 + 2 * (k + 0.5) / n) for k in range(n)]
                for fu in cols:
                    x, y = cv.px(fu * half, svv)
                    e = r * cv.ppu
                    d.ellipse((x - e + 1, y - e + 1, x + e + 1, y + e + 1), fill=sh)
                    d.ellipse((x - e, y - e, x + e, y + e), fill=c)
                    d.ellipse((x - e * 0.5, y - e * 0.6, x, y - e * 0.1), fill=hl)
        cv.overlay(draw, relief=0.8)
    return f


def lay_dagged(depth=0.05, period=0.11, col=None):
    """Scalloped (dagged) lower edge painted dark past the cut: reads as a cut leather / cloth edge."""
    def f(cv):
        ph = (cv.su / period) % 1.0
        cut = depth * (0.5 + 0.5 * np.cos(2 * math.pi * ph))
        m = cv.sv < cut
        cv.img = np.where(m[..., None], cv.img * 0.45, cv.img)
        e = np.exp(-((cv.sv - cut) / 0.012) ** 2)
        cv.mul(1 + 0.25 * e)
    return f


def lay_highlight_cap(cap=0.90):
    def f(cv):
        mx = cv.img.max(axis=2, keepdims=True)
        cv.img = cv.img * np.where(mx > cap, (cap + (mx - cap) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    return f


def lay_lines_v(spacing, col, width=0.004):
    def f(cv):
        def draw(d):
            n = max(2, int(cv.W / spacing))
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                d.line((x, 0, x, cv.h), fill=P.rgb8(P.hexf(col)), width=max(1, int(width * cv.ppu)))
        cv.overlay(draw)
    return f


def engrave_links(col="#3A2A12"):
    def f(cv):
        n = max(4, int(cv.H / 0.045))
        k = np.floor(cv.V * n)
        fr = cv.V * n - k
        gap = np.exp(-((fr - 0.5) / 0.12) ** 2)
        turned = np.where(k % 2 == 0, 1.12, 0.86)
        cv.mul(turned * (1 - 0.7 * gap))
    return f


def engrave_crest(col="#3C4046", rivet_v=0.12, n_rivets=7):
    """The pauldron's steel cap: a raised crest down the middle (the outer side), a dark groove each side of it,
    a rolled rim line near the edge and brass rivets along the rim."""
    def f(cv):
        c, hl, sh = P.rgb8(P.hexf(col)), P.rgb8(P.hexf("#E4E8EC")), P.rgb8(P.hexf("#22252A"))
        b, bl = P.rgb8(P.hexf(BRASS_L)), P.rgb8(P.hexf("#FFF0C4"))

        def draw(d):
            for yy in range(0, cv.h, 2):
                x, _ = cv.px(0, 0)
                w = 0.03 * cv.ppu
                d.line((x - w, yy, x - w, yy + 2), fill=sh, width=max(1, int(0.01 * cv.ppu)))
                d.line((x + w, yy, x + w, yy + 2), fill=sh, width=max(1, int(0.01 * cv.ppu)))
                d.line((x - w * 0.3, yy, x - w * 0.3, yy + 2), fill=hl, width=max(1, int(0.012 * cv.ppu)))
            _, y = cv.px(0, rivet_v * cv.H * 0.5)
            d.line((0, y, cv.w, y), fill=c, width=max(1, int(0.01 * cv.ppu)))
            for k in range(n_rivets):
                sv = rivet_v * cv.H
                x, y = cv.px((-1 + 2 * (k + 0.5) / n_rivets) * cv.half_at(sv) * 0.92, sv)
                e = 0.02 * cv.ppu
                d.ellipse((x - e + 1, y - e + 1, x + e + 1, y + e + 1), fill=sh)
                d.ellipse((x - e, y - e, x + e, y + e), fill=b)
                d.ellipse((x - e * 0.5, y - e * 0.6, x, y - e * 0.1), fill=bl)
        cv.overlay(draw, relief=0.7)
        P.edge_light(cv, 0.28, 0.03)
    return f


def engrave_lame(col="#3C4046"):
    def f(cv):
        c = P.rgb8(P.hexf(col))
        b, bl = P.rgb8(P.hexf(BRASS_L)), P.rgb8(P.hexf("#FFF0C4"))

        def draw(d):
            for sv in (0.18 * cv.H, 0.82 * cv.H):
                _, y = cv.px(0, sv)
                d.line((0, y, cv.w, y), fill=c, width=max(1, int(0.008 * cv.ppu)))
            for k in range(5):
                sv = 0.5 * cv.H
                x, y = cv.px((-1 + 2 * (k + 0.5) / 5) * cv.half_at(sv) * 0.9, sv)
                e = 0.017 * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=b)
                d.ellipse((x - e * 0.5, y - e * 0.6, x, y - e * 0.1), fill=bl)
        cv.overlay(draw, relief=0.6)
    return f


def engrave_vents(col="#2A1C0C"):
    """The lantern roof: a ring of pierced vent holes (dark) with a lit lip, and vertical seams."""
    def f(cv):
        c, lip = P.rgb8(P.hexf(col)), P.rgb8(P.hexf("#F2D69A"))

        def draw(d):
            n = 12
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                for j, yv in enumerate((0.42, 0.62)):
                    y = cv.h * yv
                    e = 0.012 * cv.ppu * (1.2 - 0.3 * j)
                    d.ellipse((x - e, y - e + 1, x + e, y + e + 1), fill=lip)
                    d.ellipse((x - e, y - e, x + e, y + e), fill=c)
            for k in range(6):
                x = k * cv.w / 6
                d.line((x, 0, x, cv.h), fill=c, width=max(1, int(0.006 * cv.ppu)))
        cv.overlay(draw, relief=-0.6)
    return f


def lay_lantern_glass(frames=6):
    """Amber glass panes that read as lit without emission: a pale gold core with a flame in the middle of each
    pane, deepening to orange at the frame, dark brass frame bars at the pane borders and a cross bar."""
    def f(cv):
        fu = cv.U * frames - np.floor(cv.U * frames)
        cx = np.abs(fu - 0.5) * 2
        cy = np.abs(cv.V - 0.48) * 2
        r = np.clip(np.sqrt(cx ** 2 * 0.8 + cy ** 2), 0, 1)
        deep, amber, pale, core = (P.hexf(h) for h in ("#B8501A", AMBER, "#FFD99A", "#FFF2D2"))
        t = 1 - r
        col = np.where((t < 0.45)[..., None], deep * (1 - t[..., None] / 0.45) + amber * (t[..., None] / 0.45),
                       np.where((t < 0.8)[..., None], amber * (1 - (t[..., None] - 0.45) / 0.35)
                                + pale * ((t[..., None] - 0.45) / 0.35),
                                pale * (1 - (t[..., None] - 0.8) / 0.2) + core * ((t[..., None] - 0.8) / 0.2)))
        cv.img = col.astype(np.float32)
        if v4():  # 15 % brighter panes (the lit read from the camera without emission)
            cv.img = np.clip(cv.img * 1.15 + 0.03, 0, 1).astype(np.float32)
        fl = P.rgb8(P.hexf("#FFF8E6"))
        fo = P.rgb8(P.hexf(FLAME))

        def draw(d):
            for k in range(frames):
                x = (k + 0.5) * cv.w / frames
                y = cv.h * 0.55
                P.flame_glyph(d, x, y, cv.h * 0.22, fo, inner=fl)
        cv.overlay(draw)
        bar = (np.minimum(fu, 1 - fu) < 0.07) | (np.abs(cv.V - 0.12) < 0.03) | (np.abs(cv.V - 0.9) < 0.03)
        cv.img = np.where(bar[..., None], P.hexf("#5A4220")[None, None, :] * (0.8 + 0.4 * cv.V[..., None]), cv.img)
        cv.hgt = np.where(bar, 0.6, cv.hgt)
    return f


def lay_seal_face(col=WAX_D):
    """The wax seal's face (lathe UV: V from the rim to the centre): a raised rim, a ring of dots and a stamped
    flame in the middle (darker, pressed in), small lighter lumps where the wax ran."""
    def f(cv):
        rim = np.exp(-((cv.V - 0.25) / 0.08) ** 2)
        cv.mul(1 + 0.25 * rim)
        dots = (np.cos(cv.U * 2 * math.pi * 12) > 0.6) & (np.abs(cv.V - 0.55) < 0.05)
        cv.img = np.where(dots[..., None], cv.img * 0.6, cv.img)
        cen = cv.V > 0.8
        cv.img = np.where(cen[..., None], cv.img * 0.72, cv.img)
        lumps = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.02), cv.rng)
        cv.mul(1 + 0.08 * lumps)
        cv.hgt = 0.6 * rim - 0.4 * cen - 0.3 * dots
    return f


def lay_ribbon_ends():
    """Parchment ribbons: a darker edge each side, a red-brown middle line (wax-stained), a shadow at the root."""
    def f(cv):
        cv.mul(1 - 0.25 * np.exp(-((cv.H - cv.sv) / 0.03) ** 2))
        e = np.abs(cv.U - 0.5) * 2
        cv.mul(1 - 0.28 * (e > 0.72))
        mid = np.abs(cv.U - 0.5) < 0.09
        cv.img = np.where(mid[..., None], cv.img * 0.55 + P.hexf(WAX_D)[None, None, :] * 0.45, cv.img)
    return f


def lay_medal(col=BRASS_L):
    """The shield-medallion (lathe UV, V from the rim to the centre): a steel field, an engraved ring, brass rays
    and the lantern sign is the separate brass relief piece; here: concentric steel rings and 8 brass rivets."""
    def f(cv):
        rings_ = np.exp(-((cv.V - 0.22) / 0.03) ** 2) + np.exp(-((cv.V - 0.52) / 0.025) ** 2)
        cv.mul(1 - 0.35 * np.clip(rings_, 0, 1))
        riv = (np.cos(cv.U * 2 * math.pi * 8) > 0.92) & (np.abs(cv.V - 0.36) < 0.05)
        cv.img = np.where(riv[..., None], P.hexf(col)[None, None, :], cv.img)
        cv.hgt = -0.4 * np.clip(rings_, 0, 1) + 0.6 * riv
    return f


def styles():
    st = {}
    emb = 0.7
    hem = [lay_band("bottom", 0.15, NAVY, THREAD, motif="lamp", motif_col=THREAD, spacing=0.17, motif_size=0.40,
                    offset=0.025),
           lay_band("bottom", 0.025, BRASS, BRASS, motif="dots", motif_col="#6E5226", lines=0, spacing=0.05)]
    st["komza_skirt"] = dict(col=KOMZA, weave=0.03, weave_period=0.03, slub=0.05, mottle=0.06, fold_amount=0.32,
                             relief=emb, layers=[lay_linen_folds(0.34, 0.07), lay_sewn_seams((-0.6, -0.2, 0.2, 0.6)),
                                                 lay_creases(9, 0.5, 3), lay_wear(0.18, 0.3)] + hem + [
        lay_band("edges", 0.05, NAVY, THREAD, motif="dots", motif_col=THREAD, spacing=0.07, motif_size=0.3),
        lay_band_shadows([(0.0, 0.175)], edges=0.05)])
    if v4():  # worn: the hem rubbed dark, dirt, sewn patches (v5: lighter, no dirty blotches)
        gk = 0.55 if v5() else 1.0
        st["komza_skirt"]["layers"] = st["komza_skirt"]["layers"][:-1] + [
            lay_hem_grime(0.30 if v5() else 0.36, 0.24 * (0.7 if v5() else 1.0)),
            lay_grime([(-0.85, 0.25, 0.22), (0.8, 0.3, 0.2), (0.05, 0.2, 0.3), (-0.4, 0.15, 0.25)], 0.14 * gk),
            lay_patches([(-0.62, 0.48, 0.13, 0.11, 0.86), (0.66, 0.36, 0.11, 0.13, 1.09), (0.12, 0.55, 0.15, 0.12, 0.88)]),
            st["komza_skirt"]["layers"][-1]]
    st["tabard"] = dict(st["komza_skirt"])
    st["tabard"]["layers"] = [lay_linen_folds(0.34, 0.07), lay_sewn_seams((-0.5, 0.5)), lay_creases(6, 0.5, 4),
                              lay_wear(0.18, 0.3)] + hem + [
        lay_band("edges", 0.06, NAVY, THREAD, motif="flame", motif_col=THREAD, spacing=0.12, motif_size=0.36),
        lay_band_shadows([(0.0, 0.175)], edges=0.06)]
    emblem = (lay_lamp_emblem(0.30, 0.26) if v5() else lay_lamp_emblem(0.36, 0.26) if v3() else lay_lamp_emblem(0.40, 0.22) if v2() else
              lay_lamp_emblem(0.42, 0.23)) if feat("hood") else \
        lay_lamp_emblem(0.52, 0.22, rays=False)
    st["komza_torso"] = dict(col=KOMZA, weave=0.03, weave_period=0.03, slub=0.05, mottle=0.06, fold_amount=0.2,
                             relief=emb, layers=[
        lay_linen_folds(0.36, 0.05), lay_sewn_seams((-0.42, 0.42)),
        lay_band("edges", 0.07, NAVY, THREAD, motif="flame", motif_col=THREAD, spacing=0.12, motif_size=0.38),
        lay_band_shadows([], edges=0.07)] + ([emblem] if not feat("scapular") else []))
    if v4():
        st["komza_torso"]["layers"] = st["komza_torso"]["layers"] + [
            lay_grime([(-0.5, 1.02, 0.22), (0.5, 1.02, 0.22), (-0.46, 0.75, 0.14), (0.46, 0.75, 0.14)],
                      0.09 if v5() else 0.20),
            lay_patches([(0.42, 0.42, 0.12, 0.10, 0.87), (-0.78, 0.30, 0.10, 0.09, 1.08)])]
    st["komza_sleeve"] = dict(col=KOMZA, weave=0.03, weave_period=0.03, slub=0.05, mottle=0.06, fold_amount=0.34,
                              relief=emb, layers=[
        lay_linen_folds(0.28, 0.06), lay_sewn_seams((0.0,)), lay_creases(5, 0.4, 11, 0.1),
        lay_band("bottom", 0.10, NAVY, THREAD, motif="lamp", motif_col=THREAD, spacing=0.13, motif_size=0.40,
                 offset=0.0),
        lay_band("bottom", 0.02, BRASS, BRASS, motif="dots", motif_col="#6E5226", lines=0, spacing=1, offset=0.10),
        lay_band_shadows([(0.0, 0.12)])])
    if v5():  # a wider embroidered cuff: navy, thread lamps, a brass line and a thread border at the top
        st["komza_sleeve"]["layers"] = st["komza_sleeve"]["layers"][:3] + [
            lay_band("bottom", 0.16, NAVY, THREAD, motif="lamp", motif_col=THREAD, spacing=0.15, motif_size=0.46,
                     offset=0.0),
            lay_band("bottom", 0.022, BRASS_L, BRASS_L, motif="dots", motif_col="#6E5226", lines=0, spacing=1,
                     offset=0.16),
            lay_band("bottom", 0.014, THREAD, THREAD, motif="dots", motif_col=THREAD, lines=0, spacing=1,
                     offset=0.20),
            lay_band_shadows([(0.0, 0.18)])]
        # the skirt panels' edges (front split and the side slits): a wider navy binding with thread flames
        st["komza_skirt"]["layers"] = [l_ for l_ in st["komza_skirt"]["layers"]] + [
            lay_band("edges", 0.065, NAVY, THREAD, motif="flame", motif_col=THREAD, spacing=0.11, motif_size=0.34)]
    st["komza_in"] = dict(col=KOMZA_IN, weave=0.03, weave_period=0.03, slub=0.05, mottle=0.06, fold_amount=0.25,
                          density=0.5, edge_light=0.0, layers=[lay_linen_folds(0.34, 0.06)])
    st["gamb"] = dict(col=GAMB, weave=0.0, mottle=0.06, fold_amount=0.12, relief=0.5, layers=[lay_quilt(0.13)])
    st["gamb_sleeve"] = dict(col=GAMB, weave=0.0, mottle=0.06, fold_amount=0.2, relief=0.5, layers=[
        lay_quilt(0.11), lay_band("bottom", 0.04, LEATHER_D, LEATHER_D, motif="dots", motif_col=LEATHER, lines=0,
                                  spacing=1)])
    st["gamb_skirt"] = dict(col=GAMB, weave=0.0, mottle=0.06, fold_amount=0.24, relief=0.5, layers=[
        lay_quilt(0.13), lay_band("bottom", 0.035, LEATHER_D, LEATHER_D, motif="dots", motif_col=LEATHER, lines=0,
                                  spacing=1)])
    st["trousers"] = dict(col=TROUSERS, weave=0.04, weave_period=0.03, diag=True, mottle=0.08, layers=[
        lay_sewn_seams((-0.9, 0.0), 0.8, 1.04)])
    st["mail"] = dict(col=MAIL, weave=0.0, mottle=0.07, fold_amount=0.18, relief=0.0, edge_light=0.05,
                      layers=[lay_mail(), lay_mail_hem(BRASS, 0.07)])
    st["mail_torso"] = dict(col=MAIL, weave=0.0, mottle=0.07, fold_amount=0.1, edge_light=0.05, layers=[lay_mail()])
    st["mail_in"] = dict(col="#6C737A", weave=0.0, mottle=0.06, fold_amount=0.1, density=0.35, edge_light=0.0,
                         layers=[lay_mail(0.06)])
    st["hood"] = dict(col=NAVY_L, weave=0.04, weave_period=0.028, diag=True, mottle=0.08, fold_amount=0.55,
                      relief=emb, layers=[
        lay_linen_folds(0.3, 0.06),
        lay_band("bottom", 0.075, THREAD, "#6E5226", motif="flame", motif_col="#5A4020", spacing=0.11,
                 motif_size=0.42),
        lay_band("edges", 0.05, THREAD, "#6E5226", motif="dots", motif_col="#5A4020", spacing=0.07, motif_size=0.3),
        lay_band_shadows([(0.0, 0.075)], edges=0.05)])
    st["hood_in"] = dict(col=KOMZA_IN, weave=0.0, mottle=0.06, fold_amount=0.2, density=0.5, edge_light=0.0)
    st["scap_front"] = dict(col=NAVY_L, weave=0.04, weave_period=0.028, diag=True, mottle=0.08, fold_amount=0.2,
                            relief=emb, layers=[
        lay_band("edges", 0.05, THREAD, "#6E5226", motif="dots", motif_col="#5A4020", spacing=0.07, motif_size=0.3),
        lay_band("bottom", 0.11, THREAD, "#6E5226", motif="lamp", motif_col="#4A3418", spacing=0.13,
                 motif_size=0.40),
        lay_wear(0.15, 0.3)])
    st["hood_bag"] = dict(col=NAVY_L, weave=0.04, weave_period=0.028, diag=True, mottle=0.08, fold_amount=0.6,
                          relief=emb, layers=[
        lay_linen_folds(0.26, 0.08), lay_creases(5, 0.6, 21, 0.16),
        lay_band("edges", 0.05, THREAD, "#6E5226", motif="dots", motif_col="#5A4020", spacing=0.07, motif_size=0.3),
        lay_band_shadows([], edges=0.05)])
    st["hood_roll"] = dict(col=NAVY_L, weave=0.04, weave_period=0.028, diag=True, mottle=0.08, fold_amount=0.3,
                           relief=emb, layers=[lay_linen_folds(0.12, 0.10), lay_lines_v(0.17, "#8A7240", 0.008)])
    st["scap4"] = dict(col=NAVY_L, weave=0.04, weave_period=0.028, diag=True, mottle=0.08, fold_amount=0.2,
                       relief=emb, layers=[
        lay_band("edges", 0.045, THREAD, "#6E5226", motif="dots", motif_col="#5A4020", spacing=0.07, motif_size=0.3),
        lay_band("bottom", 0.09, THREAD, "#6E5226", motif="flame", motif_col="#4A3418", spacing=0.10,
                 motif_size=0.42),
        lay_scap_glyphs([(2.12, "lamp", 0.12), (1.50, "flame", 0.075), (1.07, "flame", 0.075), (0.50, "lamp", 0.12),
                         (0.22, "flame", 0.065)]),
        lay_wear(0.15, 0.3)])
    st["underlap"] = dict(col="#1A2234", weave=0.03, mottle=0.05, density=0.3, edge_light=0.0)
    st["scap_back"] = dict(st["scap_front"])
    st["scap_back"]["layers"] = st["scap_front"]["layers"] + [lay_lamp_emblem(-0.62, 0.20, rays=False)]
    st["scap_in"] = dict(col=NAVY, weave=0.0, mottle=0.06, density=0.4, edge_light=0.0)
    st["collar_out"] = dict(col=NAVY_L, weave=0.04, diag=True, mottle=0.07, relief=emb, layers=[
        lay_band("top", 0.06, THREAD, "#6E5226", motif="flame", motif_col="#5A4020", spacing=0.1, motif_size=0.4)])
    st["collar_in"] = dict(col=KOMZA_IN, weave=0.0, mottle=0.06)
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[lay_stitch_edges()])
    st["strap"] = dict(kind="leather", col=LEATHER_L, stitch_rows=None, density=1.1, layers=[
        lay_stitch_edges(), lay_rivets([0.35, 0.75, 1.15, 1.55, -0.9, -0.5], 1, r=0.016, us=[0.0])])
    st["strap_in"] = dict(kind="leather", col=LEATHER_D, density=0.3)
    st["pouch"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[lay_stitch_edges()])
    st["boot"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["boot_shaft"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[
        lay_stitch_edges(), lay_band("top", 0.075, LEATHER_D, LEATHER_D, motif="dots", motif_col="#2A1E14",
                                     lines=0, spacing=1)])
    st["bracer"] = dict(kind="leather", col=LEATHER_L, stitch_rows=None, layers=[
        lay_stitch_edges(), lay_band("top", 0.04, LEATHER_D, LEATHER_D, motif="dots", motif_col=BRASS_L, lines=0,
                                     spacing=0.06, motif_size=0.4),
        lay_band("bottom", 0.04, LEATHER_D, LEATHER_D, motif="dots", motif_col=BRASS_L, lines=0, spacing=0.06,
                 motif_size=0.4)])
    st["bracer_in"] = dict(kind="leather", col=LEATHER_D, density=0.3)
    st["pauld_leather"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[
        lay_dagged(0.045, 0.1), lay_stitch_edges("#B8966A", 0.05)])
    st["pauld_leather_in"] = dict(kind="leather", col=LEATHER_D, density=0.35)
    st["steel_cap"] = dict(kind="brass", col=STEEL, patina=0.0, engrave=engrave_crest())
    st["steel_in"] = dict(kind="brass", col=STEEL_D, patina=0.0, density=0.3)
    st["lame"] = dict(kind="brass", col=STEEL_D, patina=0.0, engrave=engrave_lame())
    st["steel_plate"] = dict(kind="brass", col=STEEL, patina=0.0, engrave=engrave_lame())
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.15)
    st["brass_l"] = dict(kind="brass", col=BRASS_L, patina=0.05)
    st["iron"] = dict(kind="brass", col=IRON, patina=0.0)
    st["lantern_metal"] = dict(kind="brass", col="#A88442", patina=0.3, engrave=engrave_vents())
    st["lantern_plain"] = dict(kind="brass", col="#9C7A3C", patina=0.3)
    st["glass"] = dict(col=AMBER, weave=0.0, mottle=0.0, edge_light=0.0, layers=[lay_lantern_glass()], density=1.4)
    st["medal"] = dict(kind="brass", col=STEEL, patina=0.0, engrave=lay_medal(), density=1.3)
    st["medal_sign"] = dict(kind="brass", col=BRASS_L, patina=0.08, density=1.2)
    st["wax"] = dict(col=WAX, weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.1, layers=[lay_seal_face()],
                     density=1.4)
    st["ribbon"] = dict(col=RIBBON, weave=0.02, mottle=0.06, edge_light=0.0, layers=[lay_ribbon_ends()])
    if v2():  # silk ribbons in dusk navy with thread edges (cream strips read as fangs from the camera)
        st["ribbon"] = dict(col=NAVY_L, weave=0.0, mottle=0.06, edge_light=0.0, layers=[
            lay_band("edges", 0.012, THREAD, THREAD, motif="dots", motif_col=THREAD, lines=0, spacing=1)])
    st["pole_wood"] = dict(kind="leather", col="#6A4A2E", stitch_rows=None, layers=[
        lay_lines_v(0.045, "#4A321E", 0.006),
        lay_band("bottom", 0.05, LEATHER_D, LEATHER_D, motif="dots", motif_col=LEATHER, lines=0, spacing=1)])
    st["tassel"] = dict(col=THREAD, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.03, "#7A5C2C", 0.008)])
    st["crystal"] = dict(kind="crystal4", foot=0.22)
    st["chainlinks"] = dict(kind="brass", col="#8A8F94", patina=0.0, engrave=engrave_links(), density=0.6)
    return st


# ---------------------------------------------------------------------------------------------------------------
# helpers


def arm_cx(z):
    """The fitted sleeves' axis (x of the left arm): the forearm straight at 0.96, the upper arm leaning in."""
    return 0.96 - 0.005 * ss(0.9, 1.3, z) - 0.55 * max(0.0, z - 1.37)


def fitted_sleeve(sx, prof, name, layer, slot, style, out=0.0, cap=True, ncol=12, double=None, weights=None,
                  ya=0.97):
    """A sleeve along the arm: prof [(z, r)] ascending; cap = Kapłan v4's rounded shoulder (an ellipse over the
    armpit, the inner wall under the torso layers), grown by `out` for the outer layers."""
    rows, cs = [], []
    for z, r in prof:
        c = Vector((sx * arm_cx(z), 0.0, z))
        rows.append(G.ring(c, r + out, (r + out) * ya, 2.1, ncol))
        cs.append(c)
    caps = (None, None)
    if cap:
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer = 0.87 + (0.30 + out) * e
            inner = interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71]) - out * 0.3
            cc = Vector((sx * (outer + inner) / 2, 0.0, z + out * 0.6))
            rows.append(G.ring(cc, (outer - inner) / 2, (0.255 + out) * e, 2.1, ncol))
            cs.append(cc)
        caps = (None, Vector((sx * (0.84 + out * 0.3), 0, 1.685 + out)))
    return Piece(name, layer, slot, style, weights or w_arm("Left" if sx > 0 else "Right"), rows=rows, closed=True,
                 caps=caps, double=double, inside=Vector((sx * 0.96, 0, 0.9)))


def chain_tube(p0, p2, sag, name, layer, weights, wire=0.012, seg=10):
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / seg for i in range(seg + 1)]]
    return Piece(name, layer, "metal", "chainlinks", weights, rows=G.tube_rows(pts, wire, 3, closed_path=False),
                 closed=True, uvmode="norm", inside=(p0 + p2) / 2)


def ribbon_rows(cs, ns, widths, sx, twist=0.0, bulge=0.010):
    rows = []
    L = len(cs)
    for k in range(L):
        tg = (cs[min(k + 1, L - 1)] - cs[max(k - 1, 0)]).normalized()
        n = (ns[k] - tg * ns[k].dot(tg)).normalized()
        across = tg.cross(n).normalized() * sx
        if twist:
            q = Matrix.Rotation(math.radians(twist * math.sin(k * 1.3 + sx)), 3, tg)
            across, n = q @ across, q @ n
        w = widths[k]
        c = cs[k]
        rows.append([c - across * (w / 2) - n * 0.004, c - across * (w / 4) + n * bulge * 0.8, c + n * bulge,
                     c + across * (w / 4) + n * bulge * 0.8, c + across * (w / 2) - n * 0.004])
    return rows


# ---------------------------------------------------------------------------------------------------------------
# L1 gambeson, trousers

GAMB_PROF = [(0.36, 0.708, 0.428, 0.0, 2.5), (0.62, 0.664, 0.413, 0.0, 2.45), (0.95, 0.756, 0.438, -0.012, 2.4),
             (1.26, 0.866, 0.454, -0.02, 2.4), (1.47, 0.886, 0.432, -0.01, 2.4), (1.625, 0.802, 0.392, 0.0, 2.35),
             (1.745, 0.632, 0.334, 0.01, 2.25), (1.84, 0.462, 0.292, 0.01, 2.1), (1.90, 0.306, 0.264, 0.01, 2.0)]
SLEEVE_PROF = [(0.07, 0.196), (0.30, 0.205), (0.52, 0.222), (0.70, 0.236), (0.86, 0.242), (1.02, 0.244),
               (1.18, 0.244), (1.30, 0.240)]


def gambeson():
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 12 if v5() else 16) for z, a, b, cy, n in GAMB_PROF]
    pcs.append(Piece("gamb_torso", "L1_Przeszywanica", "wool", "gamb", torso_w, rows=rows, closed=True))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        pcs.append(fitted_sleeve(sx, SLEEVE_PROF, "gamb_sleeve_" + side, "L1_Przeszywanica", "wool", "gamb_sleeve"))
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.288, 0.288, 0.0),
                (-0.78, 0.304, 0.304, 0.0), (-0.52, 0.322, 0.322, 0.0), (-0.24, 0.334, 0.334, 0.0)]
        if v4():  # slimmer inside the slimmer boot shafts
            prof[0] = (-1.66, 0.232, 0.244, 0.02)
            prof[1] = (-1.36, 0.268, 0.280, 0.02)
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Przeszywanica", "linen", "trousers", w_leg(side), rows=rows,
                         closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 mail hauberk


def mail():
    pcs = []
    prof = [(z, a + 0.032, b + 0.032, cy, n) for z, a, b, cy, n in GAMB_PROF[:-1]]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16 if v5() else 20) for z, a, b, cy, n in prof]
    pcs.append(Piece("mail_torso", "L2_Kolczuga", "mail", "mail_torso", torso_w, rows=rows, closed=True))
    zs = [0.56, 0.20, -0.10, -0.42, -0.76, -1.13] if v5() else [0.56, 0.20, -0.10, -0.40, -0.70, -0.98]
    gaps = [1.0, 2.0, 3.0, 4.5, 6.0, 8.0] if v2() else [1.5, 3.0, 5.0, 8.0, 11.0, 14.0]
    C = 27
    rows, cents, amps = [], [], []
    for z, g in zip(zs[::-1], gaps[::-1]):
        a, b, cy, amp = skirt_at(z)
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, C, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp * 0.7)
    rows, F = fold_rows(rows, cents, amps, 11, phase=0.7, edge_fade=0.08, closed=False)
    clamp_hands(rows, 0.775)
    if v4():  # 0.05 more room at the left thigh's front (the run's raised knee)
        for row in rows:
            for q in row:
                t = math.degrees(math.atan2(q.y, q.x))
                k = 0.05 * math.exp(-((t + 78.0) / 24.0) ** 2) * ss(-0.28, -0.50, q.z)
                if k > 1e-4:
                    o = Vector((q.x, q.y, 0)).normalized()
                    q.x += o.x * k
                    q.y += o.y * k
    for i, p in enumerate(rows[0]):  # the dagged hem: alternate points 0.05 lower
        p.z -= 0.05 * (i % 2)
        if v5():  # the longer hem a little shorter right behind the calves (the run's kicked-back shin)
            t = math.atan2(p.y, p.x)
            p.z += 0.06 * max(0.0, math.sin(t)) ** 4
    pcs.append(Piece("mail_skirt", "L2_Kolczuga", "mail", "mail", lambda p: w_skirt(p, 0.42, LOWER), rows=rows,
                     closed=False, fold=F, double={"thick": 0.02, "style": "mail_in", "slot": "mail", "density": 0.35},
                     inside=Vector((0, 0, -0.3))))
    z_end = 0.50 if feat("mail_long") else 0.76
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(z_end, interp(z_end, [z for z, _ in SLEEVE_PROF], [r for _, r in SLEEVE_PROF]) + 0.012)] + \
            [(z, r) for z, r in SLEEVE_PROF if z > z_end + 0.06]
        p = fitted_sleeve(sx, prof, "mail_sleeve_" + side, "L2_Kolczuga", "mail", "mail", out=0.036,
                          double={"thick": 0.018, "style": "mail_in", "slot": "mail", "density": 0.35})
        for i, q in enumerate(p.rows[0]):  # dagged sleeve hem
            q.z -= 0.04 * (i % 2)
        p.measure()
        pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 surplice (komza), hood / scapular + collar


KOMZA_OUT = 0.072
KOMZA_PROXY = None
KOMZA_CAP = None
PIECES = []


def komza():
    pcs = []
    # torso: the gambeson + 0.072, a V neck opening in front (the mail shows in it)
    gaps = [1.5, 1.5, 1.5, 1.5, 4.0, 11.0, 20.0, 28.0]
    prof = [(z, a + KOMZA_OUT, b + KOMZA_OUT, cy, n) for z, a, b, cy, n in GAMB_PROF[:-1]]
    if v5():  # cinched at the belt (the bell of the skirt starts under it)
        prof = [(z, a - (0.022 if z < 0.7 else 0.0), b - (0.012 if z < 0.7 else 0.0), cy, n)
                for z, a, b, cy, n in prof]
    if not feat("sleeves"):  # the tabard's shoulders reach the arm's top
        prof = [(z, a + (0.02 if 1.4 < z < 1.7 else 0.0), b, cy, n) for z, a, b, cy, n in prof]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for (z, a, b, cy, n), g in zip(prof, gaps)]
    pcs.append(Piece("komza_torso", "L3_Komza", "linen", "komza_torso", torso_w, rows=rows, closed=False,
                     inside=Vector((0, 0, 1.1))))
    global KOMZA_PROXY  # a closed copy for fitting the straps / hood (bridges the V opening)
    KOMZA_PROXY = Piece("komza_proxy", "L3_Komza", "linen", "komza_torso", torso_w, closed=True,
                        rows=[G.ring(Vector((0, cy, z)), a, b, n, 29) for z, a, b, cy, n in prof])
    global KOMZA_CAP  # v4: the proxy closed over the shoulders (the straps and the hood's roll rest on it)
    top = GAMB_PROF[-1]
    KOMZA_CAP = Piece("komza_cap", "L3_Komza", "linen", "komza_torso", torso_w, closed=True,
                      rows=KOMZA_PROXY.rows + [G.ring(Vector((0, top[3], top[0] + 0.03)), top[1] + KOMZA_OUT,
                                                      top[2] + KOMZA_OUT, top[4], 29),
                                               G.ring(Vector((0, 0.01, 1.95)), 0.08, 0.07, 2.0, 29)])
    if feat("tabard"):
        # two panels, front and back, open at the sides (the mail shows there)
        zs = [0.56, 0.25, -0.05, -0.32, -0.58]
        for nm, t0, t1, wsoft in (("front", -148.0, -32.0, 0.3), ("back", 32.0, 148.0, 0.3)):
            rows, cents, amps = [], [], []
            for z in zs[::-1]:
                a, b, cy, amp = skirt_at(z, 0.07)
                rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 15, t0, t1))
                cents.append(Vector((0, cy, z)))
                amps.append(amp * 0.6)
            rows, F = fold_rows(rows, cents, amps, 9, phase=0.3, edge_fade=0.1, closed=False)
            pcs.append(Piece("tabard_" + nm, "L3_Komza", "linen", "tabard", lambda p: w_skirt(p, 0.42, LOWER),
                             rows=rows, closed=False, fold=F,
                             double={"thick": 0.018, "style": "komza_in", "slot": "linen", "density": 0.4},
                             inside=Vector((0, 0, 0.0))))
    elif v5():
        pcs += komza_skirt5()
    else:
        zs = [0.56, 0.26, -0.02, -0.28, -0.48]
        gaps = [0.8, 1.0, 1.5, 2.0, 3.0] if v3() else [1.5, 2.0, 3.0, 4.5, 6.0]
        rows, cents, amps = [], [], []
        for z, g in zip(zs[::-1], gaps[::-1]):
            a, b, cy, amp = skirt_at(z, 0.07)
            rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 29, -90 + g, 270 - g))
            cents.append(Vector((0, cy, z)))
            amps.append(amp * 0.6)
        rows, F = fold_rows(rows, cents, amps, 12, phase=0.4, edge_fade=0.08, closed=False)
        clamp_hands(rows, 0.825)
        for i, p in enumerate(rows[0]):  # the back hangs 0.08 longer
            t = math.atan2(p.y, p.x)
            p.z -= 0.08 * max(0.0, math.sin(t)) ** 2
            p.z += 0.02 * F[0][i]
        pcs.append(Piece("komza_skirt", "L3_Komza", "linen", "komza_skirt", lambda p: w_skirt(p, 0.42, LOWER),
                         rows=rows, closed=False, fold=F,
                         double={"thick": 0.018, "style": "komza_in", "slot": "linen", "density": 0.4},
                         inside=Vector((0, 0, 0.0))))
    if feat("sleeves"):
        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            # wide sleeves to above the elbow: the mouth flares front-back (not into the hips)
            prof = [(0.94, 0.345), (1.04, 0.318), (1.16, 0.298), (1.30, 0.29)]
            rows, cs = [], []
            for z, r in prof:
                c = Vector((sx * (arm_cx(z) + 0.02 * ss(1.1, 0.94, z)), 0.0, z))
                rows.append(G.ring(c, min(r, 0.268 + 0.03 * ss(1.1, 0.94, z)), r, 2.1, 12))
                cs.append(c)
            out = KOMZA_OUT
            for z in (1.43, 1.53, 1.60, 1.645):
                e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
                outer = 0.87 + (0.30 + out) * e
                inner = interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71]) - out * 0.3
                cc = Vector((sx * (outer + inner) / 2, 0.0, z + out * 0.6))
                rows.append(G.ring(cc, (outer - inner) / 2, (0.255 + out) * e, 2.1, 12))
                cs.append(cc)
            rows[0] = [q + Vector((0, 0, -0.03 * math.sin(3 * k))) for k, q in enumerate(rows[0])]
            rows, F = fold_rows(rows, cs, [0.016, 0.012, 0.006, 0.0, 0, 0, 0, 0], 5, phase=sx)
            pcs.append(Piece("komza_sleeve_" + side, "L3_Komza", "linen", "komza_sleeve",
                             w_arm(side), rows=rows, closed=True, fold=F,
                             caps=(None, Vector((sx * (0.84 + out * 0.3), 0, 1.685 + out))),
                             double={"thick": 0.016, "style": "komza_in", "slot": "linen", "density": 0.4},
                             inside=Vector((sx * 0.96, 0, 1.1))))
    return pcs


KOMZA5_ZS = [0.56, 0.26, -0.02, -0.28, -0.48]
KOMZA5_SLIT = [-1.5, -1.5, 3.5, 9.0, 14.0]  # the side slits' half angle per row (deg; < 0 = the panels overlap)


def komza5_flare(z):
    """v5: the surplice's skirt flares 18 % at the hem (a bell, not a tube)."""
    return 1.0 + 0.18 * ss(0.26, -0.48, z)


def komza_skirt5():
    """v5: the surplice's skirt in three panels (back, front left, front right): side slits opening from the hip to
    the hem (the mail shows in them, the hands swing through them), the hem flared 18 %, the back 0.08 longer."""
    pcs = []
    gf = [0.8, 1.0, 1.5, 2.0, 3.0]
    spec = (("komza_skirt", 13, 0.006, lambda g, f: (g, 180.0 - g)),
            ("komza_skirt_fl", 7, 0.0, lambda g, f: (-90.0 + f, -g)),
            ("komza_skirt_fr", 7, 0.0, lambda g, f: (180.0 + g, 270.0 - f)))
    for name, C, dr, span in spec:
        rows, cents, amps = [], [], []
        for z, g, f in zip(KOMZA5_ZS[::-1], KOMZA5_SLIT[::-1], gf[::-1]):
            a, b, cy, amp = skirt_at(z, 0.07 + dr)
            k = komza5_flare(z)
            t0, t1 = span(g, f)
            rows.append(G.ring(Vector((0, cy, z)), a * k, b * k, SK_N, C, t0, t1))
            cents.append(Vector((0, cy, z)))
            amps.append(amp * 0.7)
        rows, F = fold_rows(rows, cents, amps, 12, phase=0.4, edge_fade=0.1, closed=False)
        clamp_hands(rows, 0.825)
        for i, p in enumerate(rows[0]):  # the back hangs 0.08 longer
            t = math.atan2(p.y, p.x)
            p.z -= 0.08 * max(0.0, math.sin(t)) ** 2
            p.z += 0.02 * F[0][i]
        pcs.append(Piece(name, "L3_Komza", "linen", "komza_skirt", lambda p: w_skirt(p, 0.42, LOWER),
                         rows=rows, closed=False, fold=F,
                         double={"thick": 0.018, "style": "komza_in", "slot": "linen", "density": 0.4},
                         inside=Vector((0, 0, 0.0))))
    return pcs


def hood(under):
    """A monk's hood lying down: a thick roll round the neck (its rim under the head's block, z <= 1.92) turning
    out at the top so the olive lining shows, open in front, and the hood's bag hanging as a pointed lobe down the
    back to z ~1.0, standing off the back with deep folds; navy wool with a thread border."""
    bvh = grid_bvh(under)
    C, R = 27, 8
    t0, t1 = -62.0, 242.0
    S = [0.0, 0.16, 0.32, 0.48, 0.64, 0.80, 0.92, 1.0]
    rows = []
    for s in S:
        row = []
        for i in range(C):
            f = i / (C - 1)
            t = t0 + (t1 - t0) * f
            tr = math.radians(t)
            bk = max(0.0, math.sin(tr))
            fr = max(0.0, -math.sin(tr))
            z_bot = (1.72 - 0.64 * bk ** 7 + 0.04 * fr) if v3() else \
                (1.72 - (0.62 if v2() else 0.80) * bk ** 2.4 + 0.04 * fr)
            z = lerp(z_bot, 1.90, s ** 0.8)
            if s == 1.0:
                z = 1.86  # the rim turns out and down
            rr = hull_r(bvh, min(z, 1.84), tr) + 0.035
            ra, rb = 0.42, 0.37
            ring_r = 1.0 / math.sqrt((math.cos(tr) / ra) ** 2 + (math.sin(tr) / rb) ** 2)
            r = lerp(rr, ring_r, ss(0.62, 0.92, s))
            # the bag (the hood's crown) bunched on the back, the roll thickest just under the rim
            r += 0.10 * math.sin(math.pi * min(1.0, s / 0.75)) * bk ** 1.2
            r += 0.13 * math.exp(-((s - 0.8) / 0.14) ** 2) * (0.55 + 0.45 * bk) * (1 - 0.5 * fr)
            if s == 1.0:
                r += 0.07
            row.append(Vector((r * math.cos(tr), r * math.sin(tr), z)))
        rows.append(row)
    cents = [Vector((0, 0, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    rows, F = fold_rows(rows, cents, [0.08, 0.07, 0.055, 0.035, 0.015, 0.0, 0.0, 0.0], 7, phase=0.6,
                        edge_fade=0.12, closed=False)
    wt = lambda p: {"UpperTorso": 1.0}  # noqa: E731
    pcs = [Piece("hood", "L3_Komza", "wool", "hood", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.03, "style": "hood_in", "slot": "linen", "density": 0.45},
                 inside=Vector((0, 0.0, 1.6)))]
    if v2():  # a thread tassel on a short cord at the lobe's point (reads as a hood's tip from behind)
        tip = rows[0][C // 2]
        top = tip + Vector((0, 0.035, -0.01))
        rows_t = G.lathe(top, Z, [(0.05, -0.16), (0.044, -0.09), (0.022, -0.04), (0.032, -0.03), (0.032, -0.005),
                                  (0.014, 0.0)], 8)
        pcs.append(Piece("hood_tassel", "L3_Komza", "thread", "tassel", wt, rows=rows_t, closed=True,
                         caps=(top - Z * 0.165, top + Z * 0.01), uvmode="norm"))
    return pcs


HOOD_MEAS = {}


def hood4(under, hb):
    """v4: a hood lying down with body. A thick rolled rim round the neck (fattest at the nape) and the hood's bag
    on the back as a full pointed pocket: it rises from under the roll, stands up to ~0.3 off the back over the
    shoulder blades (it reads from the side) and ends in a point with a thread tassel, above the back's lamp sign."""
    bvh = grid_bvh(under)
    wt = lambda p: {"UpperTorso": 1.0}  # noqa: E731
    pcs = []
    # the roll: a tube round the neck, open in front (its ends taper into the surplice's neckline)
    n, sides = 19, 7
    z_roll = 1.845
    path, rads = [], []
    for i in range(n):
        f = i / (n - 1)
        t = -58.0 + 296.0 * f
        tr = math.radians(t)
        bk = max(0.0, math.sin(tr))
        end = ss(0.0, 0.14, f) * ss(1.0, 0.86, f)
        if v5():  # a fatter roll (r 0.16 at the nape): it reads as a hood's rim from the camera
            rr = (0.088 + 0.072 * bk) * (0.45 + 0.55 * end)
            rz = (0.076 + 0.052 * bk) * (0.45 + 0.55 * end)
        else:
            rr = (0.062 + 0.050 * bk) * (0.45 + 0.55 * end)
            rz = (0.058 + 0.034 * bk) * (0.45 + 0.55 * end)
        r0 = hull_r(bvh, 1.83, tr) + rr * 0.55
        path.append(Vector((r0 * math.cos(tr), r0 * math.sin(tr), z_roll + rz * 0.45 - 0.03 * (1 - bk))))
        rads.append((rr, rz))
    rows = []
    for i, c in enumerate(path):
        tg = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        o = Vector((c.x, c.y, 0)).normalized()
        o = (o - tg * o.dot(tg)).normalized()
        up = tg.cross(o).normalized()
        if up.z < 0:
            up = -up
        rr, rz = rads[i]
        row = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + 0.3 * math.sin(i * 1.7)  # a twisted roll of cloth
            wob = 1 + 0.08 * math.sin(3 * a + i)
            row.append(c + o * (math.cos(a) * rr * wob) + up * (math.sin(a) * rz * wob))
        rows.append(row)
    push_out_head(rows, hb, 0.025)
    t0 = (path[1] - path[0]).normalized()
    t1 = (path[-1] - path[-2]).normalized()
    pcs.append(Piece("hood_roll", "L3_Komza", "wool", "hood_roll", wt, rows=rows, closed=True,
                     caps=(path[0] - t0 * 0.03, path[-1] + t1 * 0.03), inside=Vector((0, 0, 1.79))))
    # the bag: rows from the point (bottom) up to under the roll
    nj, nk = 9, 9
    z_top, z_tip = (1.80, 1.06) if v5() else (1.80, 1.17)
    hw0 = 0.47 if v5() else 0.42
    rows, F = [], []
    for j in range(nj):
        f = j / (nj - 1)  # 0 at the top, 1 at the point
        hw = hw0 * (1 - f ** 1.5) * (0.92 + 0.3 * math.sin(math.pi * f)) + 0.012
        z = lerp(z_top, z_tip, f)
        centre = interp(f, [0.0, 0.3, 0.75, 1.0], [0.22, 0.38, 0.47, 0.50] if v5() else [0.19, 0.30, 0.31, 0.29])
        edge = 0.055 + 0.05 * ss(0.10, 0.0, f) + (centre - 0.055) * ss(0.70, 1.0, f) ** 1.5
        row, frow = [], []
        for k in range(nk):
            sx = 2 * k / (nk - 1) - 1
            x = sx * hw
            zz = z - 0.05 * (1 - sx * sx) * 4 * f * (1 - f)  # the middle sags under the cloth's weight
            p, nn = ray_front(bvh, x, min(zz, 1.74), 1.0)
            if zz > 1.74:
                p = p + Z * (zz - 1.74)
            env = max(0.0, math.cos(sx * math.pi / 2)) ** 0.7
            off = edge + (centre - edge) * env
            fold = 0.025 * math.sin(sx * 7.0 + 1.1) * math.sin(math.pi * min(1.0, f * 1.3))
            row.append(p + Vector((0, 1, 0)) * (off + fold) + Vector((sx * 0.02 * f, 0, 0)))
            frow.append(math.sin(sx * 7.0 + 1.1))
        rows.append(row)
        F.append(frow)
    rows.reverse()
    F.reverse()
    pcs.append(Piece("hood", "L3_Komza", "wool", "hood_bag", wt, rows=rows, closed=False, fold=F,
                     double={"thick": 0.024, "style": "hood_in", "slot": "linen", "density": 0.45},
                     inside=Vector((0, 0.0, 1.5))))
    tip = rows[0][nk // 2]
    back_y = ray_front(bvh, 0.0, 1.45, 1.0)[0].y
    HOOD_MEAS.update({"czubek_z": round(tip.z, 3), "czubek_poza_plecami": round(tip.y - ray_front(bvh, 0.0, tip.z,
                                                                                                    1.0)[0].y, 3),
                      "max_poza_lopatkami": round(max(q.y for r_ in rows for q in r_) - back_y, 3),
                      "walek_promien_max": round(max(max(a, b) for a, b in rads), 3)})
    top = tip + Vector((0, 0.01, -0.005))
    rows_t = G.lathe(top, Z, [(0.05, -0.17), (0.046, -0.10), (0.024, -0.045), (0.034, -0.035), (0.034, -0.008),
                              (0.014, 0.0)], 8)
    pcs.append(Piece("hood_tassel", "L3_Komza", "thread", "tassel", wt, rows=rows_t, closed=True,
                     caps=(top - Z * 0.175, top + Z * 0.01), uvmode="norm"))
    return pcs


def scapular(under):
    """v1b: the monk's scapular: a navy strip down the front to the knee and one down the back, under the collar."""
    bvh = grid_bvh(under)
    pcs = []
    for nm, dy, z_end, w0, w1 in (("front", -1.0, -0.95, 0.50, 0.58), ("back", 1.0, -1.05, 0.56, 0.64)):
        cs, ns = [], []
        y_ext = None
        for z in [1.80, 1.62, 1.40, 1.15, 0.90, 0.62, 0.40, 0.15, -0.10, -0.35, -0.60, -0.82, z_end]:
            p, n = ray_front(bvh, 0.0, z, dy)
            if z < 1.3:
                y_ext = p.y if y_ext is None else (min(y_ext, p.y) if dy < 0 else max(y_ext, p.y))
                p = Vector((0.0, y_ext, z))
                n = (n * 0.3 + Vector((0, dy, 0))).normalized()
            hang = 0.015 * ss(0.4, -0.8, z)
            cs.append(p + Vector((0, dy * (0.03 + hang), 0)))
            ns.append(n)
        cs, ns = cs[::-1], ns[::-1]
        widths = [interp(c.z, [-1.0, 0.4, 1.8], [w1, w0 + 0.02, w0]) for c in cs]
        rows = ribbon_rows(cs, ns, widths, 1.0 if dy < 0 else -1.0, bulge=0.012)
        pcs.append(Piece("scap_" + nm, "L3_Komza", "wool", "scap_" + nm, lambda p: w_skirt(p, 0.42, 0.5),
                         rows=rows, closed=False,
                         double={"thick": 0.02, "style": "scap_in", "slot": "wool", "density": 0.4},
                         inside=Vector((0, 0, 0.5))))
    return pcs


SCAP4_Z = (1.86, -0.62)


def scapular4(under):
    """v4: a navy scapular strip down the surplice's front (0.35 wide), from the neckline to below the surplice's
    hem; under the straps and the medallion, hanging free over the belt (as an order's habit); it covers the front
    split. Painted lamps and flames."""
    bvh = grid_bvh(under)
    cs, ns = [], []
    y_ext = None
    zs = [1.86, 1.66, 1.42, 1.18, 0.94, 0.70, 0.50, 0.32, 0.12, -0.10, -0.32, -0.48, -0.56]
    for z in zs:
        hits = [ray_front(bvh, x, min(z, 1.80), -1.0, default=-0.6) for x in (-0.12, 0.0, 0.12)]
        p, n = min(hits, key=lambda h: h[0].y)
        p = Vector((0.0, p.y, z))
        if z < 1.40:
            y_ext = p.y if y_ext is None else min(y_ext, p.y)
            if z < 1.25:  # hangs free over the belt (belt front face y -0.545)
                y_ext = min(y_ext, -0.556)
            p = Vector((0.0, y_ext, z))
            n = (n * 0.25 + Vector((0, -1, 0))).normalized()
        else:
            n = (n * 0.6 + Vector((0, -1, 0.25))).normalized()
        hang = 0.012 * ss(0.5, -0.5, z)
        cs.append(p + Vector((0, -(0.024 + hang), 0)))
        ns.append(n)
    cs, ns = cs[::-1], ns[::-1]
    widths = [interp(c.z, [-0.7, 0.4, 1.6, 1.9], [0.37, 0.35, 0.33, 0.30]) for c in cs]
    rows = ribbon_rows(cs, ns, widths, 1.0, bulge=0.010)
    for i, row in enumerate(rows):  # a soft sway at the bottom (cloth, not a board)
        if cs[i].z < 0.0:
            for k, q in enumerate(row):
                q.x += 0.012 * math.sin(2.2 * cs[i].z + k * 0.4)
    return [Piece("scap_front", "L3_Komza", "wool", "scap4", lambda p: w_skirt(p, 0.42, 0.5), rows=rows,
                  closed=False, double={"thick": 0.016, "style": "scap_in", "slot": "wool", "density": 0.4},
                  inside=Vector((0, 0, 0.5)))]


def komza_underlap(skirt):
    """v4: a dark lining panel behind the surplice's front split (no light gap at the crotch from the front)."""
    rows = []
    R = len(skirt.rows)
    C = len(skirt.rows[0])
    for j in range(R):
        row = skirt.rows[j]
        c = Vector((0, sum(q.y for q in row) / C, row[0].z))
        a_, b_, cy, _ = skirt_at(row[C // 2].z, 0.07)
        if v5():
            k5 = komza5_flare(row[C // 2].z)
            a_, b_ = a_ * k5, b_ * k5
        out = []
        for t in (-104.0, -97.0, -90.0, -83.0, -76.0):
            x, y = G.se(math.radians(t), a_ - 0.026, b_ - 0.026, SK_N)
            z = min(q.z for q in (row[0], row[-1])) + (0.0 if j else 0.03)
            out.append(Vector((x, y + cy, z)))
        rows.append(out)
    return Piece("komza_underlap", "L3_Komza", "wool", "underlap", lambda p: w_skirt(p, 0.42, LOWER), rows=rows,
                 closed=False, double={"thick": 0.008, "style": "underlap", "slot": "wool", "density": 0.3},
                 inside=Vector((0, 0, 0.0)))


def stand_collar(hbvh, z_top=2.10, flare_a=0.60, flare_b=0.52, lean=0.06, t0=-40.0, t1=220.0, rim=0.03):
    """v1b: a standing monk's collar rising from the neckline, open in front: navy outside with a flame border,
    olive inside, a brass binding."""
    S = [0.0, 0.33, 0.66, 1.0]
    C = 23
    rows = []
    for s in S:
        a = lerp(0.50, flare_a, s ** 0.85)
        b = lerp(0.42, flare_b, s ** 0.85)
        cy = lerp(0.03, lean, s ** 1.3)
        row = []
        for i in range(C):
            f = i / (C - 1)
            t = t0 + (t1 - t0) * f
            e = min(f, 1 - f) * 2
            ztop = 1.97 + (z_top - 1.97) * ss(0.0, 0.55, e)
            z = 1.82 + (ztop - 1.82) * s
            x, y = G.se(math.radians(t), a, b, 2.2)
            row.append(Vector((x, y + cy, z)))
        rows.append(row)
    push_out_head(rows, hbvh, 0.06)
    pcs = [Piece("collar", "L3_Komza", "wool", "collar_out", "UpperTorso", rows=rows, closed=False,
                 double={"thick": rim, "style": "collar_in", "slot": "linen", "density": 0.8},
                 inside=Vector((0, 0.0, 2.3)))]
    path = [rows[j][0] for j in range(1, len(rows))] + rows[-1][1:-1] + [rows[j][-1] for j in range(len(rows) - 1, 0,
                                                                                                    -1)]
    pcs.append(Piece("collar_binding", "L3_Komza", "metal", "brass", "UpperTorso",
                     rows=G.tube_rows(path, rim * 0.5 + 0.01, 4, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0.1, 2.2))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 belt, straps, pouch, lantern hook

BELT_Z, BELT_A, BELT_B = 0.40, 0.805, 0.555


def belt_pt(t, out=0.0, dz=0.0):
    x, y = G.se(math.radians(t), BELT_A + out, BELT_B + out, 2.4)
    return Vector((x, y + 0.01, BELT_Z + dz))


def belt_and_pouch():
    pcs = []
    C = 30
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.016, -0.066), (0.0, -0.07), (0.0, 0.07), (-0.016, 0.066))):
            rows[k].append(belt_pt(t, dr, dz))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows, closed=True,
                     inside=Vector((0, 0, BELT_Z))))
    # the buckle: a brass frame (rounded rectangle tube) with a tongue, a little right of centre
    tb = -96.0
    c = belt_pt(tb, 0.03)
    o = outward(tb)
    side = Vector((-o.y, o.x, 0)).normalized()
    path = []
    for k in range(12):
        a = 2 * math.pi * k / 12
        path.append(c + side * (math.cos(a) * 0.105) + Z * (math.sin(a) * 0.092))
    pcs.append(Piece("buckle", "L4_Pas", "metal", "brass_l", "LowerTorso", rows=G.tube_rows(path, 0.02, 4),
                     closed=True, uvmode="norm", inside=c))
    v, f = G.rounded_box(c + o * 0.012, (0.03, 0.02, 0.17), 0.006, rot=G.mat_look(o))
    pcs.append(Piece("buckle_tongue", "L4_Pas", "metal", "brass_l", "LowerTorso", verts=v, faces=f, inside=c))
    # the belt's free end hanging past the buckle
    end = [belt_pt(tb - 8 - 3 * k, 0.012, -0.0) - Z * (0.06 * k * k) for k in range(5)]
    cs = [q for q in end]
    ns = [outward(tb - 8 - 3 * k) for k in range(5)]
    rows = ribbon_rows(cs[::-1], ns[::-1], [0.11] * 5, 1.0, bulge=0.004)
    pcs.append(Piece("belt_end", "L4_Pas", "leather", "belt", lambda p: w_skirt(p, 0.42, 0.3), rows=rows,
                     closed=False, double={"thick": 0.012, "style": "strap_in", "slot": "leather", "density": 0.3},
                     inside=c - o * 0.3))
    # the pouch on the left front hip: body, a flap, a brass stud
    tp = -22.0
    o = outward(tp)
    pc = belt_pt(tp, 0.11, -0.16)
    rot = G.mat_look(o)
    v, f = G.rounded_box(pc, (0.26, 0.14, 0.24), 0.04, rot=rot, segs=2)
    pcs.append(Piece("pouch", "L4_Pas", "leather", "pouch", "LowerTorso", verts=v, faces=f, inside=pc))
    v, f = G.rounded_box(pc + o * 0.05 + Z * 0.07, (0.28, 0.06, 0.15), 0.025, rot=rot)
    pcs.append(Piece("pouch_flap", "L4_Pas", "leather", "pouch", "LowerTorso", verts=v, faces=f, inside=pc))
    rows = G.lathe(pc + o * 0.085 + Z * 0.02, o, [(0.028, 0.0), (0.022, 0.014)], 8)
    pcs.append(Piece("pouch_stud", "L4_Pas", "metal", "brass_l", "LowerTorso", rows=rows, closed=True,
                     uvmode="norm", caps=(None, pc + o * 0.11 + Z * 0.02), share="studs"))
    return pcs


def cross_straps(under):
    """Two leather straps crossed over the chest (each from the shoulder to the opposite hip at the belt), over the
    shoulder and straight down the back to the belt; the right lies over the left where they cross."""
    bvh = grid_bvh(under)
    pcs = []
    tops = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        lift = 0.0 if sx > 0 else 0.028
        pts = []
        y_ext = None
        for z in (0.50, 0.62, 0.76, 0.90, 1.04, 1.18, 1.32, 1.46, 1.58):
            x = sx * interp(z, [0.50, 1.58], [-0.44, 0.46])
            p, n = ray_front(bvh, x, z, -1.0)
            if z < 1.1:
                n = (n * 0.5 + Vector((0, -1, 0))).normalized()
            lz = lift * ss(0.72, 0.86, z) * ss(1.2, 1.06, z)
            pts.append((p + n * (0.018 + lz), n))
        for y in (-0.26, -0.08, 0.10, 0.27):
            p, n = ray_down(bvh, sx * interp(y, [-0.26, 0.27], [0.49, 0.47]), y)
            pts.append((p + n * 0.02, n))
        for z in (1.56, 1.40, 1.20, 0.98, 0.76, 0.56):
            p, n = ray_front(bvh, sx * 0.45, z, 1.0)
            if z < 1.3:
                n = (n * 0.5 + Vector((0, 1, 0))).normalized()
            pts.append((p + n * 0.018, n))
        cs = [p for p, _ in pts]
        ns = [n for _, n in pts]
        rows = ribbon_rows(cs, ns, [0.115] * len(cs), sx, bulge=0.006)
        tops.append(cs)
        pcs.append(Piece("strap_" + side, "L4_Pas", "leather", "strap",
                         lambda p: torso_w(p) if p.z > 0.5 else {"LowerTorso": 1.0}, rows=rows, closed=False,
                         double={"thick": 0.014, "style": "strap_in", "slot": "leather", "density": 0.3},
                         inside=Vector((0, 0, 1.0))))
    return pcs, tops


def lantern_hook():
    """The lantern's iron hook: a bar out of the belt at the back left, curling up at its end (the lantern's bone
    pivot is the hook's tip)."""
    t = LANTERN_T
    o = outward(t)
    p0 = belt_pt(t, 0.0, 0.02)
    tip = LANTERN_PIVOT
    path = [p0 - o * 0.02, p0 + o * 0.08 + Z * 0.03, tip + Vector((0, 0, 0.09)) - o * 0.05, tip + Z * 0.06,
            tip + Z * 0.015 + o * 0.03]
    pcs = [Piece("lantern_hook", "L4_Pas", "metal", "iron", "LowerTorso",
                 rows=G.tube_rows(path, 0.024, 5, closed_path=False), closed=True, uvmode="norm",
                 caps=(path[0], path[-1]))]
    v, f = G.rounded_box(p0 + o * 0.015, (0.12, 0.03, 0.13), 0.012, rot=G.mat_look(o))
    pcs.append(Piece("lantern_hook_plate", "L4_Pas", "metal", "iron", "LowerTorso", verts=v, faces=f, inside=p0))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 armour: pauldrons, bracers

PAULD_C = (0.92, 0.0, 1.43)


def dome_rows(sx, ax, ay, az, phis, thetas, c=None, lift=0.0):
    C = Vector((sx * PAULD_C[0], PAULD_C[1], PAULD_C[2] + lift)) if c is None else c
    rows = []
    for ph in phis:
        row = []
        for th in thetas:
            p, t = math.radians(ph), math.radians(th)
            row.append(C + Vector((sx * ax * math.sin(p) * math.cos(t), ay * math.sin(p) * math.sin(t),
                                   az * math.cos(p))))
        rows.append(row)
    return rows[::-1]  # rows ascending (bottom first)


def pauldron_w(side):
    def f(p):
        k = 0.62 * ss(0.72, 1.12, abs(p.x)) * (0.6 + 0.4 * ss(1.75, 1.40, p.z))
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    return f


def pauldrons():
    pcs = []
    th = [-104 + 208 * i / 10 for i in range(11)]
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = pauldron_w(side)
        # leather under-cap, cut in scallops at the bottom
        rows = dome_rows(sx, 0.415, 0.40, 0.40, [10, 30, 52, 74, 92, 106], th)
        pcs.append(Piece("pauld_leather_" + side, "L5_Zbroja", "leather", "pauld_leather", wt, rows=rows,
                         closed=False, caps=(None, Vector((sx * PAULD_C[0], 0, PAULD_C[2] + 0.405))),
                         double={"thick": 0.02, "style": "pauld_leather_in", "slot": "leather", "density": 0.35},
                         inside=Vector((sx * 0.92, 0, 1.40))))
        # the steel cap with a crest (the top rows a little higher in the middle)
        rows = dome_rows(sx, 0.445, 0.43, 0.435, [6, 22, 40, 58, 70], [t * 0.92 for t in th])
        for row in rows:
            for k, q in enumerate(row):
                tt = math.radians(th[k] * 0.92)
                q.z += 0.03 * math.exp(-(tt / 0.25) ** 2) * ss(0.8, 1.0, (q.z - 1.43) / 0.44)
        pcs.append(Piece("pauld_steel_" + side, "L5_Zbroja", "steel", "steel_cap", wt, rows=rows, closed=False,
                         caps=(None, Vector((sx * PAULD_C[0], 0, PAULD_C[2] + 0.468))),
                         double={"thick": 0.022, "style": "steel_in", "slot": "steel", "density": 0.3},
                         inside=Vector((sx * 0.92, 0, 1.42))))
        # two lames under the cap (each overlaps the one below)
        for m, (p0, p1, grow) in enumerate(((66, 82, 0.465), (80, 96, 0.47))):
            rows = dome_rows(sx, grow - 0.01 * m, grow * 0.965, grow * 0.97, [p0, p1],
                             [t * 0.86 for t in th], lift=-0.02 * m)
            pcs.append(Piece(f"pauld_lame{m}_{side}", "L5_Zbroja", "steel", "lame", wt, rows=rows, closed=False,
                             double={"thick": 0.016, "style": "steel_in", "slot": "steel", "density": 0.3},
                             inside=Vector((sx * 0.92, 0, 1.40))))
    return pcs


def bracers():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * 0.96
        prof = [(0.11, 0.222), (0.15, 0.234), (0.32, 0.244), (0.50, 0.258), (0.60, 0.272), (0.64, 0.262)]
        rows = [G.ring(Vector((cx, -0.005, z)), r, r * 0.97, 2.2, 12) for z, r in prof]
        pcs.append(Piece("bracer_" + side, "L5_Zbroja", "leather", "bracer", side + "LowerArm", rows=rows,
                         closed=True, double={"thick": 0.018, "style": "bracer_in", "slot": "leather",
                                              "density": 0.3},
                         inside=Vector((cx, 0, 0.4))))
        # a curved steel plate over the outer side
        rows = []
        for z, r in ((0.18, 0.254), (0.30, 0.262), (0.42, 0.27), (0.54, 0.282)):
            row = []
            for k in range(7):
                t = math.radians(-62 + 124 * k / 6)
                row.append(Vector((cx + sx * (r + 0.012) * math.cos(t), -0.005 + (r + 0.012) * math.sin(t), z)))
            rows.append(row)
        pcs.append(Piece("bracer_plate_" + side, "L5_Zbroja", "steel", "steel_plate", side + "LowerArm", rows=rows,
                         closed=False, double={"thick": 0.014, "style": "steel_in", "slot": "steel",
                                               "density": 0.3},
                         inside=Vector((cx, 0, 0.36))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 ornaments: medallion, wax seals


def medallion(c, nrm):
    """The round shield-medallion: a convex steel boss, a brass rim, a raised brass lantern sign with an amber
    stone in its window."""
    pcs = []
    km = 1.2 if v4() else 1.0  # v4: 20 % bigger (it reads from the player camera)
    prof = [(0.185 * km, 0.0), (0.19 * km, 0.018 * km), (0.172 * km, 0.04 * km), (0.135 * km, 0.062 * km),
            (0.075 * km, 0.078 * km), (0.02 * km, 0.084 * km)]
    rows = G.lathe(c, nrm, prof, 18)
    pcs.append(Piece("medal_field", "L5_Ozdoby", "steel", "medal", "UpperTorso", rows=rows, closed=True,
                     uvmode="norm", caps=(c - nrm * 0.004, c + nrm * 0.086 * km)))
    path = [c + nrm * 0.012 + (G.frame(nrm)[0] * math.cos(2 * math.pi * k / 18) +
                               G.frame(nrm)[1] * math.sin(2 * math.pi * k / 18)) * 0.19 * km for k in range(18)]
    pcs.append(Piece("medal_rim", "L5_Ozdoby", "metal", "brass_l", "UpperTorso", rows=G.tube_rows(path, 0.024 * km, 4),
                     closed=True, uvmode="norm", inside=c))
    # the lantern sign: an outline prism lying on the boss
    w = 0.062
    outl = [(-w * 0.9, 0.035), (0.0, 0.10), (w * 0.9, 0.035), (w, 0.03), (w * 0.8, 0.02), (w * 0.8, -0.085),
            (w, -0.09), (w * 0.65, -0.115), (-w * 0.65, -0.115), (-w, -0.09), (-w * 0.8, -0.085), (-w * 0.8, 0.02),
            (-w, 0.03)]
    area = sum(outl[i][0] * outl[(i + 1) % len(outl)][1] - outl[(i + 1) % len(outl)][0] * outl[i][1]
               for i in range(len(outl)))
    if area < 0:
        outl = outl[::-1]
    rot = G.mat_look(nrm)
    sc = 1.25 * km
    outl = [(x * sc, z * sc) for x, z in outl]
    v, f = G.prism(outl, 0.03, c + nrm * 0.09 * km, rot)
    pcs.append(Piece("medal_sign", "L5_Ozdoby", "metal", "medal_sign", "UpperTorso", verts=v, faces=f,
                     inside=c + nrm * 0.09 * km))
    pcs.append(gem(c + nrm * 0.10 * km + rot @ Vector((0, 0, -0.035 * km)), nrm, 0.038 * km, "medal_stone", "L5_Ozdoby",
                   "UpperTorso"))
    pcs[-1].style = "crystal"
    return pcs


def wax_seal(c, nrm, name, weights, r=0.07, ribbon_len=0.24, down=None):
    """A red wax seal (a lumpy disc with a stamped face) and two parchment ribbons hanging from under it."""
    pcs = []
    ks = 1.5 if v5() else 1.0  # v5: 1.5x (the seals read as red dots from the player camera)
    r, ribbon_len = r * ks, ribbon_len * ks
    prof = [(r * 0.92, 0.0), (r, 0.012 * ks), (r * 0.96, 0.028 * ks), (r * 0.78, 0.04 * ks), (r * 0.4, 0.046 * ks)]
    rows = G.lathe(c, nrm, prof, 10)
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            row[k] = c + (q - c) * (1 + 0.06 * math.sin(3 * k + j))
    pcs.append(Piece(name, "L5_Ozdoby", "wax", "wax", weights, rows=rows, closed=True, uvmode="norm",
                     caps=(c - nrm * 0.003, c + nrm * 0.048 * ks), share="wax"))
    dn = down if down is not None else Vector((0, 0, -1))
    side = nrm.cross(dn).normalized()
    for m, (dx, sw) in enumerate(((-0.03, -0.05), (0.03, 0.06))):
        top = c - nrm * 0.008 + side * dx * ks + dn * (r * 0.3)
        pts = [top + dn * (ribbon_len * t) + side * (sw * ks * t) - nrm * (0.01 * t) for t in (0.0, 0.33, 0.66, 1.0)]
        rows = []
        for q in pts:
            rows.append([q - side * 0.032 * ks, q + nrm * 0.004, q + side * 0.032 * ks])
        # a notched (swallow-tail) end
        rows[-1][1] = rows[-1][1] - dn * 0.03 * ks
        pcs.append(Piece(f"{name}_ribbon{m}", "L5_Ozdoby", "linen", "ribbon", weights, rows=rows[::-1],
                         closed=False, double={"thick": 0.006, "style": "ribbon", "slot": "linen", "density": 0.3},
                         inside=c + nrm * 0.2, share="ribbon"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 lantern (rigid, own bone)

LANTERN_T = 64.0  # belt angle of the hook (back left)
LANTERN4 = (50.0, 0.30, 0.48)
LANTERN4_XY = (0.85, 0.84)  # the hook's tip: 0.31 further out than v3 (x 0.54); not forward: the hand's back swing
if os.environ.get("ZL_LP"):
    _lp = [float(v) for v in os.environ["ZL_LP"].split(",")]
    LANTERN4 = (LANTERN4[0], LANTERN4[1], _lp[2])
    LANTERN4_XY = (_lp[0], _lp[1])  # v4: belt angle, hook reach, extra chain (the lantern hangs below the swinging hand)
LANTERN_PIVOT = None
LANTERN_GLOW = None
LANTERN_SCALE = 1.5
# v5: the lantern on a short crook staff strapped up the back (right side), hanging beside the head over the
# shoulder: a bright plate apart from the body's outline from both player cameras (like the Dawn Priest's halo)
POLE5 = {"bottom": Vector((-0.47, 0.60, 0.74)), "top": Vector((-0.60, 0.82, 3.56)),
         "pivot": Vector((-1.08, 0.82, 3.585)), "r": 0.036}
LANTERN5_S = (2.0, 1.72)  # radial, height scale (v4 1.5 / 1.5: the body ~35 % bigger, not as tall)
LANTERN_SIDE = 1.0  # +1 left (v1-v4, at the belt), -1 right (v5, the staff)


def lantern_pole():
    """v5: an ash staff strapped up the back on the right (two leather bands round it and the back strap), an
    iron crook at its top reaching out over the right shoulder and curling down into a hook (the lantern's pivot),
    an iron ferrule at the foot and a brass collar under the crook."""
    wt = "UpperTorso"
    L = "L5_Drzewce"
    b, t, pv, r = POLE5["bottom"], POLE5["top"], POLE5["pivot"], POLE5["r"]
    pcs = []
    ax = (t - b).normalized()
    path = [b + (t - b) * f for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
    pcs.append(Piece("pole_shaft", L, "leather", "pole_wood", wt,
                     rows=G.tube_rows(path, lambda f: r * (1.0 - 0.12 * f), 6, closed_path=False), closed=True,
                     caps=(b - ax * 0.01, t + ax * 0.01)))
    out = Vector((-1.0, 0.0, 0.0))
    crook = [t - ax * 0.05, t + ax * 0.06, t + ax * 0.12 + out * 0.08, t + Vector((0, 0, 0.16)) + out * 0.22,
             pv + Vector((0.10, 0, 0.16)), pv + Vector((-0.01, 0, 0.13)), pv + Vector((-0.04, 0, 0.06)),
             pv + Vector((-0.015, 0, 0.0)), pv + Vector((0.025, 0, 0.01))]
    pcs.append(Piece("pole_crook", L, "metal", "iron", wt, rows=G.tube_rows(crook, 0.022, 5, closed_path=False),
                     closed=True, uvmode="norm", caps=(crook[0], crook[-1])))
    rows = G.lathe(t - ax * 0.10, ax, [(r * 1.05, 0.0), (r * 1.35, 0.015), (r * 1.35, 0.06), (r * 1.05, 0.075)], 6)
    pcs.append(Piece("pole_collar", L, "metal", "brass", wt, rows=rows, closed=True, uvmode="norm"))
    rows = G.lathe(b, ax, [(r * 0.55, -0.06), (r * 1.15, -0.01), (r * 1.15, 0.09), (r * 1.0, 0.11)], 6)
    pcs.append(Piece("pole_ferrule", L, "metal", "iron", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(b - ax * 0.065, None)))
    for m, f in enumerate((0.13, 0.30)):  # leather bands round the staff (over the back strap)
        c = b + (t - b) * f
        u, v = G.frame(ax)
        ring = [c + (u * math.cos(2 * math.pi * k / 6) + v * math.sin(2 * math.pi * k / 6)) * (r + 0.014)
                for k in range(6)]
        pcs.append(Piece(f"pole_band{m}", L, "leather", "strap", wt, rows=G.tube_rows(ring, 0.02, 3), closed=True,
                         uvmode="norm", inside=c, share="pole_band"))
    return pcs


def lantern():
    """A six-sided brass lantern under the hook: base plate and foot, amber glass panes between corner posts, a
    roof with vents, a finial and a ring, a short chain up to the hook. All on the bone "Lantern"."""
    global LANTERN_GLOW
    s = LANTERN_SCALE if v2() else 1.3
    sr, sh = LANTERN5_S if v5() else (s, s)
    top = LANTERN_PIVOT - Z * 0.02
    ring_c = top - Z * (0.08 if v5() else 0.10 + (LANTERN4[2] if v4() else 0.0))
    L0 = ring_c - Z * (0.80 * sh)  # the lantern's bottom
    wt = "Lantern"
    pcs = []
    pcs.append(chain_tube(top, ring_c + Z * 0.04, Vector((0, 0, 0)), "chain_lantern", "L5_Latarnia", wt,
                          0.014 if v4() else 0.012, 4))
    # ring
    path = [ring_c + Vector((math.cos(2 * math.pi * k / 10) * 0.05, 0, math.sin(2 * math.pi * k / 10) * 0.05))
            for k in range(10)]
    pcs.append(Piece("lantern_ring", "L5_Latarnia", "metal", "lantern_plain", wt, rows=G.tube_rows(path, 0.013, 4),
                     closed=True, uvmode="norm", inside=ring_c))

    def S(r, h):
        return (r * sr, h * sh)
    base = [S(0.11, 0.0), S(0.15, 0.012), S(0.165, 0.035), S(0.165, 0.06), S(0.142, 0.078)]
    rows = G.lathe(L0, Z, base, 6, phase=30.0)
    pcs.append(Piece("lantern_base", "L5_Latarnia", "metal", "lantern_plain", wt, rows=rows, closed=True,
                     uvmode="norm", caps=(L0 - Z * 0.002, None)))
    glass = [S(0.132, 0.075), S(0.132, 0.24), S(0.132, 0.41)]
    rows = G.lathe(L0, Z, glass, 6, phase=30.0)
    pcs.append(Piece("lantern_glass", "L5_Latarnia", "glass", "glass", wt, rows=rows, closed=True, uvmode="norm",
                     inside=L0 + Z * 0.24 * sh))
    roof = [S(0.135, 0.405), S(0.172, 0.42), S(0.176, 0.452), S(0.15, 0.47), S(0.10, 0.54), S(0.05, 0.60),
            S(0.032, 0.63)]
    rows = G.lathe(L0, Z, roof, 6, phase=30.0)
    pcs.append(Piece("lantern_roof", "L5_Latarnia", "metal", "lantern_metal", wt, rows=rows, closed=True,
                     uvmode="norm", caps=(None, L0 + Z * 0.635 * sh)))
    fin = [S(0.03, 0.625), S(0.048, 0.655), S(0.04, 0.685), S(0.014, 0.70)]
    rows = G.lathe(L0, Z, fin, 6)
    pcs.append(Piece("lantern_finial", "L5_Latarnia", "metal", "lantern_plain", wt, rows=rows, closed=True,
                     uvmode="norm", caps=(None, ring_c - Z * 0.03)))
    for k in range(6):  # corner posts
        a = math.radians(30 + 60 * k)
        p = L0 + Vector((math.cos(a) * 0.146 * sr, math.sin(a) * 0.146 * sr, 0.245 * sh))
        v, f = G.rounded_box(p, (0.03 * sr, 0.03 * sr, 0.36 * sh), 0.008)
        pcs.append(Piece(f"lantern_post{k}", "L5_Latarnia", "metal", "lantern_plain", wt, verts=v, faces=f,
                         inside=p, share="lantern_post"))
    # the handle bail over the roof (an arc from two roof corners up to the finial ring)
    arc = [L0 + Vector((math.cos(math.radians(a)) * 0.17 * sr, 0, 0.44 * sh + math.sin(math.radians(a)) * 0.20 * sh))
           for a in range(0, 181, 20)]
    pcs.append(Piece("lantern_bail", "L5_Latarnia", "metal", "lantern_plain", wt,
                     rows=G.tube_rows(arc, 0.011, 4, closed_path=False), closed=True, uvmode="norm",
                     inside=L0 + Z * 0.5))
    LANTERN_GLOW = L0 + Z * 0.24 * sh
    return pcs


def add_lantern_bone(body):
    arm = body.arm
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones.new("Lantern")
    eb.head = LANTERN_PIVOT
    eb.tail = LANTERN_PIVOT + Vector((0, 0, 0.4))
    eb.parent = arm.data.edit_bones["UpperTorso" if v5() else "LowerTorso"]
    bpy.ops.object.mode_set(mode="OBJECT")


SWAY = {"rest": (0.0, 0.0), "walk": (14.0, -4.0), "run": (30.0, -8.0)}
_base_set_pose = K.set_pose


def set_pose(body, name):
    """The kit's poses + the lantern's sway: it trails back in the walk (14 deg) and the run (30 deg), a little
    out from the leg."""
    _base_set_pose(body, name)
    arm = body.arm
    if "Lantern" not in arm.pose.bones:
        return
    back, outw = SWAY.get(name, (0.0, 0.0))
    outw *= LANTERN_SIDE  # outward from the body on either side
    b = arm.data.bones["Lantern"]
    m = Matrix.Identity(4)
    for axis, deg in (((1, 0, 0), back), ((0, 1, 0), outw)):
        if deg:
            ax = (b.matrix_local.to_3x3().inverted() @ Vector(axis)).normalized()
            m = Matrix.Rotation(math.radians(deg), 4, ax) @ m
    arm.pose.bones["Lantern"].matrix_basis = m
    bpy.context.view_layer.update()


K.set_pose = set_pose


# ---------------------------------------------------------------------------------------------------------------
# L6 boots


def boots():
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * (a.x + 0.01)
        rows = []
        for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.024, w + 0.022)
            row = [Vector((cx + q.x, q.y, q.z)) for q in sec]
            for q in row:
                dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                dd = math.hypot(dx, dy)
                rb = interp(q.z, [g + 0.2, a.z + 0.12, a.z + 0.135, a.z + 0.235], [0.215, 0.25, 0.28, 0.287]) + 0.016
                if q.z > g + 0.17 and dd < rb:
                    k = rb / max(dd, 1e-3)
                    q.x, q.y = sx * a.x + dx * k, a.y + 0.025 + dy * k
            rows.append(row)
        tip = Vector((cx, a.y + cialo_b.BOOT_TIP[0] - 0.024, g + cialo_b.BOOT_TIP[1] + 0.01))
        heel = Vector((cx, a.y + 0.275 + 0.024, g + 0.13))
        pcs.append(Piece("boot_" + side, "L6_Buty", "leather", "boot", w_foot(side), rows=rows, closed=True,
                         caps=(heel, tip), inside=Vector((cx, a.y - 0.1, g + 0.15))))
        # the tall shaft over the trousers to under the knee, a turned-down cuff
        sc = Vector((sx * a.x, a.y + 0.02, 0))
        prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.20, 0.300, 0.306), (-1.50, 0.318, 0.322), (-1.30, 0.322, 0.326),
                (-1.22, 0.330, 0.334), (-1.21, 0.352, 0.356), (-1.10, 0.356, 0.36), (-1.07, 0.33, 0.334)]
        if v4():  # ~15 % slimmer (narrowest in front view), tapering to the ankle, the cuff 0.1 lower than v3
            prof = [(g + 0.26, 0.262, 0.272), (-1.70, 0.292, 0.314), (-1.62, 0.272, 0.292), (-1.50, 0.272, 0.292),
                    (-1.42, 0.284, 0.302), (-1.385, 0.290, 0.306), (-1.375, 0.306, 0.320), (-1.28, 0.312, 0.326),
                    (-1.24, 0.292, 0.304)]
        elif v3():  # the cuff 0.07 lower: the bent knee's thigh no longer dips into it in the run
            prof = [(z - 0.07 * ss(-1.35, -1.2, z), hx, hy) for z, hx, hy in prof]
        rows = [G.ring(Vector((sc.x, sc.y + (0.01 if z > -1.4 else 0.0), z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("boot_shaft_" + side, "L6_Buty", "leather", "boot_shaft", w_foot(side), rows=rows,
                         closed=True, inside=Vector((sc.x, sc.y, -1.5))))
        # a strap with a brass buckle round the shaft
        z = a.z + 0.36
        r0 = 0.276 if v4() else 0.31
        dy4 = 0.018 if v4() else 0.006
        rows = [G.ring(Vector((sc.x, sc.y, zz)), rr, rr + dy4, 2.0, 12) for zz, rr in
                ((z - 0.035, r0), (z - 0.03, r0 + 0.016), (z + 0.03, r0 + 0.016), (z + 0.035, r0))]
        pcs.append(Piece(f"boot_strap_{side}", "L6_Buty", "leather", "belt", side + "LowerLeg", rows=rows,
                         closed=True, inside=Vector((sc.x, sc.y, z))))
        o = Vector((sx, -0.35, 0)).normalized()
        bc = Vector((sc.x, sc.y, z)) + o * (r0 + 0.02)
        side_v = Vector((-o.y, o.x, 0))
        path = [bc + side_v * (math.cos(2 * math.pi * k / 8) * 0.05) + Z * (math.sin(2 * math.pi * k / 8) * 0.045)
                for k in range(8)]
        pcs.append(Piece(f"boot_buckle_{side}", "L6_Buty", "metal", "brass_l", side + "LowerLeg",
                         rows=G.tube_rows(path, 0.013, 3), closed=True, uvmode="norm", inside=bc, share="bootbuckle"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(body):
    global LANTERN_PIVOT, LANTERN_T
    LANTERN_T = 64.0
    hb = head_bvh(body)
    pcs = []
    gb = gambeson()
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p in gb:
        if p.name.startswith("gamb_sleeve_"):
            sd = p.name.split("_")[2]
            sx = 1.0 if sd == "Left" else -1.0
            print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
            p.measure()
        elif p.name == "gamb_torso":
            print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                               lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                               reach=0.08, tol=0.01))
            p.measure()
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = next(q for q in gb if q.name == "trousers_" + sd)
        frl = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, frl, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.06,
            tol=0.01))
        p.measure()
    pcs += gb
    ml = mail()
    for p in ml:
        if p.name.startswith("mail_sleeve_"):
            sd = p.name.split("_")[2]
            sx = 1.0 if sd == "Left" else -1.0
            print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
            p.measure()
    for p in ml:
        if p.name == "mail_torso":
            print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                               lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                               reach=0.1, tol=0.01))
            p.measure()
    pcs += ml
    kz = komza()
    p = kz[0]
    print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                       lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                       reach=0.12, tol=0.01))
    p.measure()
    for p in kz:
        if p.name.startswith("komza_sleeve_"):
            sd = p.name.split("_")[2]
            sx = 1.0 if sd == "Left" else -1.0
            print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
            p.measure()
    pcs += kz
    under = [p for p in kz if p.kind == "grid" and p.name != "komza_torso"] + [KOMZA_PROXY]
    if v4():
        under = under + [KOMZA_CAP]
    if feat("hood"):
        hd = hood4(under, hb) if v4() else hood(under)
        pcs += hd
        under = under + (hd if not v4() else [p for p in hd if p.name == "hood_roll"])
    if v4():
        scp = scapular4(under)
        pcs += scp
        under = under + scp
        if v5():  # the underlap reads the front edges of the two front panels
            fl = next(q for q in kz if q.name == "komza_skirt_fl")
            fr = next(q for q in kz if q.name == "komza_skirt_fr")
            pcs.append(komza_underlap(type("S", (), {"rows": [a_ + b_ for a_, b_ in zip(fl.rows, fr.rows)]})()))
        else:
            pcs.append(komza_underlap(next(q for q in kz if q.name == "komza_skirt")))
    if feat("scapular"):
        scp = scapular(under)
        pcs += scp
        pcs += stand_collar(hb)
        under = under + scp
    bl = belt_and_pouch()
    pcs += bl
    straps, paths = cross_straps(under + [bl[0]])
    pcs += straps
    pcs += pauldrons()
    pcs += bracers()
    # the medallion where the straps cross
    sbvh = grid_bvh(straps)
    zc = 0.50 + 0.44 / 0.90 * 1.08
    mp, mn = ray_front(sbvh, 0.0, zc, -1.0)
    mn = (mn * 0.3 + Vector((0, -1, 0.10))).normalized()
    pcs += medallion(mp + mn * 0.012, mn)
    # wax seals: on the right pauldron's front, on the left strap at the chest, on the belt right of the buckle
    pr = Vector((-PAULD_C[0] - 0.1, -0.40, 1.42))
    pn = Vector((-0.35, -1, 0.15)).normalized()
    pcs += wax_seal(pr, pn, "seal_pauld", pauldron_w("Right"), ribbon_len=0.20 if v5() else 0.24,
                    down=(pn * 0.45 - Z).normalized() if v5() else None)
    lp, ln = ray_front(sbvh, 0.30, 1.36, -1.0)
    pcs += wax_seal(lp + ln * 0.012, (ln + Vector((0, -0.4, 0))).normalized(), "seal_strap", "UpperTorso",
                    r=0.065, ribbon_len=0.2)
    bp = belt_pt(-122.0, 0.03, -0.01)
    pcs += wax_seal(bp, outward(-122.0), "seal_belt", lambda p: w_skirt(p, 0.42, 0.4), r=0.068, ribbon_len=0.26,
                    down=(outward(-122.0) * 0.32 - Z).normalized() if v5() else None)
    # the lantern
    global LANTERN_SIDE
    LANTERN_SIDE = -1.0 if v5() else 1.0
    if v5():  # on the crook staff up the back
        pcs += lantern_pole()
        LANTERN_PIVOT = POLE5["pivot"].copy()
        add_lantern_bone(body)
        pcs += lantern()
        pcs += boots()
        return pcs
    if v4():  # forward and out of the hip: the lantern breaks the thigh's outline from the front and the side
        LANTERN_T = LANTERN4[0]
    o = outward(LANTERN_T)
    LANTERN_PIVOT = belt_pt(LANTERN_T, 0.0, 0.02) + o * (LANTERN4[1] if v4() else 0.31) + Z * 0.03
    if v4() and LANTERN4_XY is not None:
        LANTERN_PIVOT = Vector((LANTERN4_XY[0], LANTERN4_XY[1], LANTERN_PIVOT.z))
    pcs += lantern_hook()
    add_lantern_bone(body)
    pcs += lantern()
    pcs += boots()
    return pcs


def lantern_pairs(body, objs, poses=("rest", "walk", "run")):
    """v4: the lantern against the legs and the boots (an outfit-outfit pair the body test does not see): per pose
    the lantern's vertices inside a boot (ray parity, the boots are closed) or a leg, and the smallest gap."""
    from mathutils.bvhtree import BVHTree
    out = {}
    lan = next(ob for ob in objs if ob.name == "L5_Latarnia")
    boots_ob = next(ob for ob in objs if ob.name == "L6_Buty")
    for pose in poses:
        set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for nm, ob in [("buty", boots_ob)] + [(n, body.parts[n]) for n in ("LeftLowerLeg", "LeftFoot", "LeftUpperLeg",
                                                                          "RightLowerLeg", "RightFoot", "LeftHand",
                                                                          "LeftLowerArm")]:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            trees[nm] = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],
                                             [tuple(pl.vertices) for pl in me.polygons])
            ev.to_mesh_clear()
        ev = lan.evaluated_get(dg)
        me = ev.to_mesh()
        pts = [ev.matrix_world @ v.co for v in me.vertices]
        ev.to_mesh_clear()
        inside, gap, gap_arm = 0, 9.0, 9.0
        for p in pts:
            for nm, t in trees.items():
                loc, _, _, dist = t.find_nearest(p, 2.0)
                if loc is None:
                    continue
                if K.depth_inside(t, p) > 0.004:
                    inside += 1
                elif nm.startswith("LeftHand") or nm.startswith("LeftLowerArm"):
                    gap_arm = min(gap_arm, dist)
                else:
                    gap = min(gap, dist)
        out[pose] = {"wewnatrz": inside, "min_odstep_noga_but": round(gap, 3), "min_odstep_dlon": round(gap_arm, 3)}
    set_pose(body, "rest")
    print("  lantern vs legs/boots", out)
    return out


def lantern_pairs5(body, objs, poses=("rest", "walk", "run")):
    """v5: the staff's lantern against the head, the right arm and hand, the pauldrons and the staff itself (minus
    the ring and chain on the hook), and the staff against the head, the right arm and the pauldrons; per pose the
    lantern's vertices inside a body part and the smallest gaps."""
    from mathutils.bvhtree import BVHTree
    out = {}
    lan = next(ob for ob in objs if ob.name == "L5_Latarnia")
    pole = next(ob for ob in objs if ob.name == "L5_Drzewce")
    arm_ob = next(ob for ob in objs if ob.name == "L5_Zbroja")

    def tree(ob, dg):
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        pts = [ev.matrix_world @ v.co for v in me.vertices]
        t = BVHTree.FromPolygons(pts, [tuple(pl.vertices) for pl in me.polygons])
        ev.to_mesh_clear()
        return t, pts

    for pose in poses:
        set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        parts = {n: tree(body.parts[n], dg)[0] for n in ("Head", "RightUpperArm", "RightLowerArm", "RightHand")}
        t_arm, _ = tree(arm_ob, dg)
        t_pole, pole_pts = tree(pole, dg)
        _, lan_pts = tree(lan, dg)
        pv = body.arm.matrix_world @ body.arm.pose.bones["Lantern"].head
        inside, g = 0, {"glowa": 9.0, "ramie_dlon": 9.0, "naramiennik": 9.0, "drzewce": 9.0}
        for p in lan_pts:
            for nm, t in parts.items():
                loc, _, _, dist = t.find_nearest(p, 3.0)
                if loc is None:
                    continue
                if K.depth_inside(t, p) > 0.004:
                    inside += 1
                key = "glowa" if nm == "Head" else "ramie_dlon"
                g[key] = min(g[key], dist)
            loc, _, _, dist = t_arm.find_nearest(p, 3.0)
            if loc is not None:
                g["naramiennik"] = min(g["naramiennik"], dist)
            if (p - pv).length > 0.18:
                loc, _, _, dist = t_pole.find_nearest(p, 3.0)
                if loc is not None:
                    g["drzewce"] = min(g["drzewce"], dist)
        gp = {"glowa": 9.0, "ramie": 9.0, "naramiennik": 9.0}
        for p in pole_pts:
            for nm, t in parts.items():
                loc, _, _, dist = t.find_nearest(p, 3.0)
                if loc is not None:
                    key = "glowa" if nm == "Head" else "ramie"
                    gp[key] = min(gp[key], dist)
            loc, _, _, dist = t_arm.find_nearest(p, 3.0)
            if loc is not None:
                gp["naramiennik"] = min(gp["naramiennik"], dist)
        out[pose] = {"latarnia_wewnatrz": inside, **{"latarnia_min_odstep_" + k: round(v, 3) for k, v in g.items()},
                     **{"drzewce_min_odstep_" + k: round(v, 3) for k, v in gp.items()}}
    set_pose(body, "rest")
    print("  lantern / staff pairs", out)
    return out


def torso_widths(pcs):
    """v5: the outfit's own silhouette without the arms (sleeves, bracers, pauldrons, hands): the width (x) and the
    depth (y) at the waist under the belt (z 0.20-0.34) and at the surplice's hem (z -0.60..-0.40), rest pose."""
    skip = ("sleeve", "bracer", "pauld", "seal_pauld", "lantern", "chain_", "pole_")
    bands = {"talia_pod_pasem": (0.20, 0.34), "dol_komzy": (-0.60, -0.40)}
    res = {}
    for k, (z0, z1) in bands.items():
        xs, ys = [0.0], [0.0]
        for p in pcs:
            if any(s_ in p.name for s_ in skip):
                continue
            pts = [q for r_ in p.rows for q in r_] if p.kind == "grid" else [Vector(v) for v in p.verts]
            for q in pts:
                if z0 <= q.z <= z1:
                    xs.append(abs(q.x))
                    ys.append(q.y)
        res[k] = {"szerokosc": round(2 * max(xs), 3), "glebokosc": round(max(ys) - min(ys), 3)}
    return res


TITLES = {
    "v5": "Zakon Lampy v5 - latarnia na drzewcu nad barkiem, komza z rozcieciami i kloszem, wiekszy kaptur, "
          "pieczecie 1.5x",
    "v4": "Zakon Lampy v4 - kaptur z walkiem i szpicem, szkaplerz z lampkami, latarnia na zewnatrz uda, smuklejsze buty",
    "v1a": "Zakon Lampy v1a - komza z rekawami, kaptur na plecach, kolczuga do kolan, latarnia z tylu u pasa",
    "v1b": "Zakon Lampy v1b - komza-tabard bez rekawow, szkaplerz i kolnierz mnisi, dluga kolczuga, latarnia u pasa",
    "v3": "Zakon Lampy v3 - spiczasty kaptur z chwostem, wiekszy znak lampy na plecach, domknieta komza, nizsza cholewa",
    "v2": "Zakon Lampy v2 - wieksza latarnia, chwost kaptura, granatowe wstazki pieczeci, kolczuga domknieta z przodu",
}

LAYER_NAMES = {"L1_Przeszywanica": "przeszywanica pikowana + spodnie (welna, len)",
               "L2_Kolczuga": "kolczuga: tulow, spodnica do kolan, rekawy (stal)",
               "L3_Komza": "komza z oliwkowego lnu + kaptur / szkaplerz i kolnierz (len, welna)",
               "L4_Pas": "pas, pasy na krzyz, sakwa, hak latarni (skora, mosiadz, zelazo)",
               "L5_Zbroja": "naramienniki (skora + stal) i karwasze (skora + stal)",
               "L5_Ozdoby": "tarcza-medalion, pieczecie woskowe ze wstazkami (stal, mosiadz, wosk, pergamin)",
               "L5_Latarnia": "latarnia na wlasnej kosci (mosiadz, szklo)",
               "L6_Buty": "wysokie buty z wywinieta cholewa (skora, mosiadz)",
               "L5_Drzewce": "drzewce z hakiem na plecach, sztywno na UpperTorso (jesion, zelazo, mosiadz, skora)"}


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    set_variant(variant)
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    global PIECES
    PIECES = pcs
    sty = styles()
    K.CFG.update({"bg": KOMZA, "glow": [(LANTERN_GLOW, 10.4 if v4() else 9.0, "Lantern")], "arm": body.arm,
                  "shadow_prefixes": ("chain_", "seal_", "medal_"), "shadow_rims": (),
                  "receivers": ("L1_Przeszywanica", "L2_Kolczuga", "L3_Komza"),
                  "title_roblox": f"Zakon Lampy {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez "
                                  "sheen, bez swiatla latarni"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.95, (0.95 + (mx - 0.95) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"zl_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"zl_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"zl_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"zl_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    os.makedirs(out, exist_ok=True)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles per layer {tris}  total {total}")
    mr, em = K.property_maps(pcs, objs)
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    empath = os.path.join(out, "_em_black.png")
    Image.new("RGB", (K.PROP_SIZE, K.PROP_SIZE), (0, 0, 0)).save(empath)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath)
                n.image.colorspace_settings.name = "Non-Color"
            elif n.type == "TEX_IMAGE" and n.image is em_img:
                n.image = bpy.data.images.load(empath)
    if os.environ.get("ZL_PROBE"):
        probe(body, objs)
    result_clip = K.check_clipping(body, objs) if check else {}
    lan_pairs = (lantern_pairs5(body, objs) if v5() else lantern_pairs(body, objs)) if (check and v4()) else None
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    soft = np.zeros_like(shade, dtype=bool)
    for p in pcs:  # cloth in the folds: a softer AO (the hood's inside, under the straps)
        if p.slot in ("linen", "wool") and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
    shade = np.where(soft, 0.62 + 0.38 * np.clip(K.blur(aoa, 2.0), 0, 1) ** 0.8, shade)
    ab = np.clip(K.blur(aoa, 3.0), 0, 1)
    for p in pcs:  # linings: a light AO only (a full AO inside reads as black holes where they show)
        if p.double and p.rect_in is not None and p.slot in ("linen", "wool", "leather"):
            x, y, w, h = [int(v) for v in p.rect_in]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.78 + 0.22 * ab[sl]
    if v5():  # the surplice's AO 30 % lighter (v4 read as dirty blotches from the camera)
        for p in pcs:
            if p.style.startswith("komza") and p.rect is not None:
                x, y, w, h = [int(v) for v in p.rect]
                sl = (slice(max(0, y - 2), y + h + 2), slice(max(0, x - 2), x + w + 2))
                shade[sl] = 1.0 - 0.7 * (1.0 - shade[sl])
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"zl_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    glb = os.path.join(out, f"{variant}_zakon_lampy.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        if name != "Head":
            ob.select_set(True)
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    print(f"[{variant}] GLB {glb} {os.path.getsize(glb) / 1024:.0f} KB")
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    used = sum(r_[2] * r_[3] for r_ in rects)
    result = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs],
              "atlas_use": round(used / float(ATLAS * ATLAS), 3), "widths": K.silhouette_widths(objs),
              "torso_widths": torso_widths(pcs)}
    if os.path.exists(empath):
        os.remove(empath)
    if lan_pairs is not None:
        result["lantern_pairs"] = lan_pairs
    if check:
        result["clip"] = sum(result_clip.values())
        result["clip_by_pose"] = {pose: sum(v for k, v in result_clip.items() if k[0] == pose)
                                  for pose in ("rest", "walk", "run")}
        result["clip_groups"] = clip_groups(result_clip)
        print(f"[{variant}] clipping by group", result["clip_groups"])
        result["clip_pieces"] = {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in
                                 sorted(result_clip.items(), key=lambda kv: -kv[1])}
    if render == "debug":
        cam = K.setup_scene((600, 600), 16)
        K.set_pose(body, "walk")
        cam.data.ortho_scale = 2.2
        tmp = os.path.join(out, "_t.png")
        K.shoot(cam, "back", tmp, centre=Vector((-0.2, 0, -0.2))).save(os.path.join(out, "debug.png"))
        return result
    if render == "preview":
        result["sheet"] = K.sheet_render(body, out, f"{variant}_podglad.png", f"Zakon Lampy {variant} podglad")
        return result
    if render and os.environ.get("ZL_PLAYER"):  # a quick check: only the two player cameras
        K.setup_scene((340, 500), 28)
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        return result
    if render:
        title = TITLES.get(variant, f"Zakon Lampy {variant}")
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", title)
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def probe(body, objs):
    """Debug: in the walk pose, which object is hit first from behind on a grid over the back of the skirts."""
    set_pose(body, "walk")
    dg = bpy.context.evaluated_depsgraph_get()
    cands = list(objs) + [ob for n, ob in body.parts.items()]
    from mathutils.bvhtree import BVHTree
    trees = {}
    for ob in objs:
        if ob.name in ("L2_Kolczuga", "L3_Komza"):
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            trees[ob.name] = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],
                                                  [tuple(pl.vertices) for pl in me.polygons])
            ev.to_mesh_clear()
    for z in (0.0, -0.15, -0.3, -0.45):
        print("ys", z, [(x, [round(t.ray_cast(Vector((x, 5, z)), Vector((0, -1, 0)), 9)[0].y, 3)
                             if t.ray_cast(Vector((x, 5, z)), Vector((0, -1, 0)), 9)[0] else None
                             for t in trees.values()]) for x in (-0.7, -0.55, -0.4, -0.25)])
    for ob in objs:
        ranges = [(a, int(b), int(c)) for a, b, c in (r.split(",") for r in ob["piece_ranges"].split(";"))]
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        co = [ev.matrix_world @ v.co for v in me.vertices]
        rest = [v.co.copy() for v in ob.data.vertices]
        pmap = {pp.name: pp for pp in PIECES}
        for nm, b0, b1 in ranges:
            pp = pmap.get(nm)
            if pp is None or not pp.double or pp.kind != "grid":
                continue
            rc = len(pp.rows) * len(pp.rows[0])
            bad = 0
            for k in range(rc):
                o, i = b0 + k, b1 - rc + k
                d0 = rest[o] - rest[i]
                d1 = co[o] - co[i]
                if d0.length > 1e-6 and d0.dot(d1) < 0:
                    bad += 1
            if bad:
                print("POKE", nm, bad, "of", rc)
            if nm in ("komza_skirt", "mail_skirt"):
                nv_out = (b1 - b0) - rc
                outer_f = [tuple(pl.vertices) for pl in me.polygons if all(b0 <= q < b0 + rc for q in pl.vertices)]
                t = BVHTree.FromPolygons(co, outer_f)
                n_out, worst = 0, 0.0
                for k in range(rc):
                    i = b1 - rc + k
                    loc, nrm, fi, dist = t.find_nearest(co[i])
                    if loc is None:
                        continue
                    sd = (co[i] - loc).dot(nrm)
                    # nrm is the outer face's normal (outward)
                    if sd > 0.001:
                        n_out += 1
                        worst = max(worst, sd)
                wsrc = ob.data.vertices
                diff = 0.0
                for k in range(rc):
                    a = {ob.vertex_groups[g.group].name: round(g.weight, 3) for g in wsrc[b0 + k].groups}
                    b = {ob.vertex_groups[g.group].name: round(g.weight, 3) for g in wsrc[b1 - rc + k].groups}
                    if a != b:
                        diff += 1
                outward_n = sum(1 for k in range(rc) if (rest[b1 - rc + k] - rest[b0 + k]).dot(
                    Vector((rest[b0 + k].x, rest[b0 + k].y, 0))) > 0)
                print("LINING-rest-outward", nm, outward_n, "of", rc, "outer faces", len(outer_f), "rows",
                      len(pp.rows), len(pp.rows[0]))
                idx349 = [tuple(pl.vertices) for pl in ob.data.polygons][349]
                print("face349", idx349, "b0", b0, "b1", b1)
                print("LINING", nm, "outside", n_out, "worst", round(worst, 3), "weightdiff", diff, "nv_out", nv_out)
        ev.to_mesh_clear()
    l3 = next(ob for ob in objs if ob.name == "L3_Komza")
    ranges = [(a, int(b), int(c)) for a, b, c in (r.split(",") for r in l3["piece_ranges"].split(";"))]
    d = Vector((0, -1, -0.18)).normalized()
    for (px, py) in ((230, 330), (270, 380), (290, 300), (210, 400), (150, 250)):
        x = -0.2 - (px - 300) * 2.2 / 600
        z = -0.2 - (py - 300) * 2.2 / 600
        o = Vector((x, 0, z)) - d * 12
        ok, loc, nrm, idx, ob, mx = bpy.context.scene.ray_cast(dg, o, d)
        if ok:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = list(me.polygons[idx].vertices)
            names = {a for a, b, c in ranges if any(b <= q < c for q in vs)} if ob.name == "L3_Komza" else set()
            if ob.name == "L3_Komza":
                cw = [ev.matrix_world @ me.vertices[q].co for q in vs]
                co_ = [ev.matrix_world @ me.vertices[q - 145].co for q in vs]
                print("   lining", [tuple(round(c, 3) for c in v) for v in cw])
                print("   outer ", [tuple(round(c, 3) for c in v) for v in co_])
            print("HIT", px, py, ob.name, idx, vs, names, "uv", [tuple(round(u, 3) for u in me.uv_layers[0].data[li].uv) for li in me.polygons[idx].loop_indices][:2])
            ev.to_mesh_clear()
    for z in (0.3, 0.15, 0.0, -0.15, -0.3, -0.45):
        line = []
        for x in (-0.7, -0.55, -0.4, -0.25, -0.1, 0.1, 0.3):
            ok, loc, nrm, idx, ob, mx = bpy.context.scene.ray_cast(dg, Vector((x, 5, z)), Vector((0, -1, 0)))
            line.append(f"{ob.name[:10] if ok else '-':>10}")
        print(f"z {z:+.2f}", " ".join(line))
    set_pose(body, "rest")


def clip_groups(report):
    def group(piece, part):
        if "sleeve" in piece:
            return "rekaw>tulow" if part in ("UpperTorso", "LowerTorso") else "rekaw>reka"
        if piece.endswith("_torso"):
            return "tulow_stroju>ramie" if "Arm" in part else "tulow_stroju>tulow"
        if piece.startswith("lantern"):
            return "latarnia"
        if "Leg" in part or "Foot" in part or piece.startswith(("trousers", "mail_skirt", "komza_skirt", "tabard")):
            return "nogi_poly"
        return "inne"
    out = {}
    for (pose, piece, part), n in report.items():
        g = out.setdefault(pose, {})
        key = group(piece, part)
        g[key] = g.get(key, 0) + n
    return out


def measurements(variant, r):
    def count(prefixes):
        return sum(1 for n in r["pieces"] if n.startswith(prefixes))
    return {
        "rzecz": "postac.zakon_lampy", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": {k: v for k, v in LAYER_NAMES.items() if k in r["tris"]},
        "materialy": {"len oliwkowo-szary (komza)": KOMZA, "welna granat (kaptur/szkaplerz, przeszywanica)": NAVY,
                      "stal (kolczuga, naramienniki, karwasze, medalion)": STEEL,
                      "skora (pasy, naramienniki, karwasze, buty)": LEATHER,
                      "mosiadz + szklo (latarnia, sprzaczki, nity)": BRASS, "wosk czerwony (pieczecie)": WAX},
        "akcesoria": {"latarnia na haku (wlasna kosc)": 1, "tarcza-medalion z lampa": 1, "pasy na krzyz": 2,
                      "pieczecie woskowe ze wstazkami": 3, "naramienniki": 2, "karwasze z plytka": 2,
                      "sakwa": 1, "sprzaczki": 3, "kaptur" if feat("hood") else "szkaplerz + kolnierz": 1},
        "elementy_lancuchow": count(("chain_",)),
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: tylko kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        "materialy_na_warstwe": 1,
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "latarnia_kolysanie_st": {k: {"do_tylu": v[0], "na_zewnatrz": -v[1]} for k, v in SWAY.items()},
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk (klatka chodu cialo_b) i run (bieg: udo +-46, kolano 62)",
                      "rest": r.get("clip_by_pose", {}).get("rest"), "walk": r.get("clip_by_pose", {}).get("walk"),
                      "run": r.get("clip_by_pose", {}).get("run"), "grupy": r.get("clip_groups", {}),
                      "elementy": r.get("clip_pieces", {}),
                      **({("latarnia_drzewce_pary" if v5() else "latarnia_vs_nogi_buty"): r["lantern_pairs"]}
                         if r.get("lantern_pairs") else {})},
        "sylwetka_bez_rak_studs": r.get("torso_widths"),
        **({"kaptur": dict(HOOD_MEAS), "latarnia_drzewce": {
            "dol": [round(c, 3) for c in POLE5["bottom"]], "gora": [round(c, 3) for c in POLE5["top"]],
            "punkt_haka": [round(c, 3) for c in LANTERN_PIVOT], "skala_promien_wysokosc": list(LANTERN5_S),
            "skala_v4": LANTERN_SCALE, "wysiegnik_haka_od_drzewca": round(abs(POLE5["pivot"].x - POLE5["top"].x), 3),
            "kosc": "Lantern (rodzic UpperTorso)"}} if v5() else {}),
        **({"kaptur": dict(HOOD_MEAS), "latarnia_hak": {"kat_na_pasie": LANTERN4[0], "wysiegnik": LANTERN4[1],
                                                         "dluzszy_lancuch": LANTERN4[2],
                                                         "punkt": [round(c, 3) for c in LANTERN_PIVOT]}}
           if v4() and not v5() else {}),
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v5")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v1a", "v1b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render="debug" if os.environ.get("ZL_DEBUG") else "preview" if args.preview else not args.no_render, fast=args.fast)
        print(v, {k: r[k] for k in r if k not in ("pieces", "clip_pieces")})
        with open(os.path.join(args.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
