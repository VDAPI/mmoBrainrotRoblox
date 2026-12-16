"""Outfit "Kapłan Świtu" (postac.kaplan_switu): the Priest's dawn vestments on body B v3 (tools/postac/cialo_b.py).

Brief (Producent, R02): the signature read from the player's camera (behind, above) is a radiant gilded sun-halo
collar behind the head and shoulders, plus a long embroidered stole; white and gold with one cool dusk tone (#2F4652)
so it is no "white blob"; a censer on a chain at the belt, gold clasps, a sun pendant, bracelets, sandals; 3+ layers,
3-5 materials, 5+ accessories; one painted 1024 atlas + normal map; no emission (Roblox layered clothing has colour,
normal, metalness, roughness only: the halo's glow in the game is a Neon part + PointLight, see WPISY.md).

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas):
  L1_Alba     white linen alb: buttoned bodice, embroidered amice collar, an ankle-length under-skirt with a painted
              lace hem, narrow wrist cuffs, cream linen trousers
  L2_Szata    the over-robe: V bodice, A-line skirt open in front from the waist (dusk-blue lining, a hem band of
              rising half-suns on dusk blue, gold edge galloon), bell sleeves lined dusk blue with a turned-back
              dusk-blue cuff embroidered with sun rays
  L3_Wierzch  v1a / v2: a long ivory cope to the calves (a sun and its rays embroidered over the back, dusk-blue
              border and lining) + a standing collar; v1b: a short ivory mozzetta with the sun on the back
              + the long dusk-blue stole (gold edge, sun medallions, gold fringe and tassels): straight (v1a, v2)
              or crossed over the chest (v1b)
  L4_Pas      a twisted gold-cream cord cingulum (double wrap, knot, two cord ends with fringed tassels), a slanted
              leather hip belt with a sun buckle and studs, the censer on three chains (pierced lid, finial)
  L5_Ozdoby   sun pendant on a chain, sun clasps (morse) with a chain, wrist bracelets with amber stones, rings
  L5_Aureola  the halo collar: v1a / v2 a full sun disc (nimbus) behind the head on two struts from the collar;
              v1b a half sun rising from the shoulders. Dusk-blue enamel plate, gold rays (alternate long and short),
              gold ring, gold boss with an amber stone. Meant as a rigid accessory (Neon core + PointLight in game)
  L6_Buty     soft leather sandal-shoes over the body's boots, two ankle straps with brass sun buttons

Versions: v1a and v1b are the two explored variants (renders in art/zespol/postac/kaplan_switu/v1a_*, v1b_*: they were
made before the v2 fixes, which the script now applies to v1a/v1b too). v2 (default) = v1a chosen by the rubric (the
full sun disc reads from the player's camera behind; v1b's back was a bare robe) + fixes: under 12000 triangles
(chains as painted tubes, fewer segments), shoes fitted round the v3 boot shaft (no clipping), skirts follow the shin
more (run), a gold cord, brighter flame/straight rays, a larger boss and gold wedges on the enamel, softer AO on the
white cloth, less road dust, a sun band on the sleeves, a longer alb with a lace hem.
v3 (after the critic's 4.0): the halo reads as a gold sun from the front (16 broad straight rays, shorter,
light non-metal gold, faint engraving), a domed plate with a thick faceted rim leaning 15 deg; no burnt-out white in
the colour map (fold ridges, a soft knee, softer AO on linen); an A silhouette (the skirt and the cope flare to ~2.7
at the hem, the cope narrower at the waist, slimmer sleeves); a sun band round the bicep and a sun lamowka down the
sleeve to the shoulder (the old elbow band dropped); a guillotine atlas packer (~77% used, stole +48% texels).
v4 (default, after the critic's 3.8): the sleeve's armpit fitted out of the torso in rest, walk and run (points
pushed with every pose's skinning checked) and a rounded shoulder cap (no square box from the front); the skirts'
front and side panels 30% less pulled by the leg (wider left/right blend), the cope's crease softer and its lining
deeper (no lining specks); the robe and a new alb lining in ivory silk with a light AO (no grey hole in the run from
behind); fitted lace cuffs and bracelets; matte enamel (roughness 0.65); sewn seams, lamowka shadows, hem wear and
crisp creases on the white fields; bright gold lamowki on the stole.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/kaplan_switu.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4] [--no-render] [--fast]
     (prints triangles per layer and the clipping check in rest, walk and run)
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402
import random  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import kaplan_switu_geo as G  # noqa: E402
import kaplan_switu_paint as P  # noqa: E402
import kaplan_switu_kit as K  # noqa: E402
from kaplan_switu_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402
from kaplan_switu_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402
                              push_out_head, push_out_arms, fold_rows, chain_links, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
K.SLOTS.append("enamel")
K.SLOT_PROPS["enamel"] = (0.28, 0.0, 0.0, 0.0)
K.SLOT_PROPS["crystal"] = (0.12, 0.0, 0.0, 0.0)
K.SLOT_PROPS["gem"] = (0.12, 0.0, 0.0, 0.0)
K.SLOT_PROPS["linen"] = (0.9, 0.0, 0.1, 0.0)
K.SLOTS.append("halo_ray")
K.SLOT_PROPS["halo_ray"] = (0.5, 0.0, 0.0, 0.0)  # v3: the halo rays less metallic (light gold from the front)

# palette: white and gold, one cool dusk tone (direction C), warm amber accents
WHITE = "#E2DBCB"  # alb and robe linen (warm off-white, never pure white)
ALB = "#E9E3D5"  # the alb a touch lighter than the robe (reads as a separate layer)
IVORY = "#DCD0B4"  # the cope / mozzetta silk
DUSK = "#2F4652"  # the one cool tone: stole, linings, cuffs, hem band, enamel
DUSK_D = "#22343F"
GOLD_T = "#D9B45E"  # gold thread
GOLD_L = "#F0D58C"
GALLOON = "#C9A55A"
BRASS = "#B08A4A"
GOLD_M = "#D2AE5C"  # polished gold metal (halo)
AMBER = "#FFB35C"
LEATHER = "#5A3D28"
LEATHER_D = "#3B2A1F"
CORD = "#C9A55A"
TROUSERS = "#C9BFA8"
INK = "#3A2C1C"


# ---------------------------------------------------------------------------------------------------------------
# robe shape (body B v3: soles at -2.223, the hem 0.12 above them)

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76, -2.10]
SK_A = [0.700, 0.732, 0.772, 0.832, 0.882, 0.932, 0.979, 1.019, 1.059]
SK_B = [0.442, 0.462, 0.500, 0.550, 0.590, 0.630, 0.670, 0.708, 0.748]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]
SK_G = [2.0, 5.0, 9.0, 13.0, 17.0, 20.0, 23.0, 25.0, 27.0]
SK_AMP = [0.0, 0.004, 0.012, 0.022, 0.032, 0.040, 0.047, 0.053, 0.058]
SK_N = 2.3
LOWER = 0.7  # share of the shin in the long skirts below the knee (run: the back foot kicks up)


def v3():
    return VARIANT in ("v3", "v4")


def v4():
    return VARIANT == "v4"


def w_skirt(p, band=0.3, lower=LOWER, soft=0.3, front_keep=False):
    """Skirts, the cope below the hips and the stole. v4: the thigh's pull on the front and side panels 30% lower
    (the rest goes to the LowerTorso; the back keeps it, it covers the kicking leg), the shin's share of the leg 30%
    lower there too, and a wider left/right blend (band 0.42): no sharp wedges and no torn-looking split edge at
    the run's +-46 deg thigh."""
    if not v4():
        return w_trunk(p, band, lower)
    r = math.hypot(p.x, p.y) or 1.0
    k = soft * (1.0 - ss(0.2, 0.7, p.y / r))
    if front_keep:  # the alb's front (seen in the split, over the striding foot) keeps the full leg weight
        k *= ss(0.40, 0.70, abs(p.x) / r)
    # the shin's share too (the knee's 62 deg bend folded the side panels into a hard wedge at the knee line)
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


def skirt_at(z):
    zs = SK_Z[::-1]
    a, b, cy, amp = tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))
    # A-line; v3: a stronger flare (hem ~2.75 wide) so the figure reads as an A, not a tube
    k = 1.0 + (0.25 if v3() else 0.14) * ss(0.20, -2.10, z)
    return a * k, b * k, cy, amp


def on_skirt(t_deg, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t_deg), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_band(*a, **kw):
    return lambda cv: P.band(cv, *a, **kw)


def lay_seams(at, col):
    return lambda cv: P.seams(cv, at, col)


def lay_linen_folds(period=0.36, amount=0.06):
    """Smooth linen: soft vertical folds, a light ridge and a darker valley, slow tonal variation, a shadow at the
    bottom (tucked under the next layer)."""
    def f(cv):
        warp = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.5), cv.rng) * 0.6
        ph = 2 * math.pi * cv.su / period + warp * 2.5
        fold = np.sin(ph) * 0.65 + np.sin(ph * 0.47 + 1.3) * 0.35
        env = 0.5 + 0.5 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.9), cv.rng)
        k = 1 + amount * env * np.where(fold < 0, fold * 1.3, fold * 0.6)
        k *= 1 - 0.08 * (1 - np.clip(cv.sv / max(1e-3, 0.3 * cv.H), 0, 1))
        cv.mul(k)
    return f


def lay_wear(amount=0.10, hem=0.25):
    """Wear: a dusty, slightly darker hem (the robe sweeps the road) and faint scuffs; no tears."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.05), cv.rng)
        dust = np.clip(1 - cv.sv / hem, 0, 1) ** 2.0 * (0.7 + 0.3 * n) * 0.3
        tint = P.hexf("#8C7A5E")
        cv.img = cv.img * (1 - amount * dust[..., None]) + tint[None, None, :] * (amount * 0.6 * dust[..., None])
    return f


def draw_sun(cv, d, su, sv, r, col=GOLD_T, rays=16, core="#FFE9B8", shadow=True):
    x, y = cv.px(su, sv)
    R = r * cv.ppu
    if shadow:
        o = max(1, P.S) * 1.5
        P.sun_pts(d, x + o, y + o, R, rays, P.rgb8(P.hexf(col) * 0.3), core=None)
    P.sun_pts(d, x, y, R, rays, P.rgb8(P.hexf(col)), core=core, ring=P.rgb8(P.hexf(col) * 0.62))


def lay_suns(specs, col=GOLD_T, relief=1.0):
    """Big embroidered suns: [(su, sv, r, rays)] (sv < 0 counts from the top)."""
    def f(cv):
        def draw(d):
            for su, sv, r, rays in specs:
                draw_sun(cv, d, su, sv if sv >= 0 else cv.H + sv, r, col, rays)
        cv.overlay(draw, relief=relief)
    return f


def lay_sunburst(sv_top, r, ray_len, n_rays=15, spread=150.0, col=GOLD_T):
    """The cope's back: a big sun under the collar and long rays fanning down to the hem (couched gold thread,
    alternately a double line and a single one, tiny dots along the long ones)."""
    def f(cv):
        g = P.rgb8(P.hexf(col))
        gd = P.rgb8(P.hexf(col) * 0.7)
        dots = P.rgb8(P.hexf(GOLD_L))

        def draw(d):
            cx, cy = 0.0, cv.H - sv_top
            for k in range(n_rays):
                a = math.radians(-90 - spread / 2 + spread * k / (n_rays - 1))
                ca, sa = math.cos(a), math.sin(a)
                L = ray_len * (1.0 if k % 2 == 0 else 0.72)
                p0 = cv.px(cx + ca * r * 1.15, cy + sa * r * 1.15)
                p1 = cv.px(cx + ca * L, cy + sa * L)
                w = max(2, int((0.03 if k % 2 == 0 else 0.016) * cv.ppu))
                d.line((p0, p1), fill=g if k % 2 == 0 else gd, width=w)
                if k % 2 == 0:
                    n = int(L / 0.12)
                    for m in range(2, n):
                        t = m / n
                        x, y = cv.px(cx + ca * (r * 1.15 + (L - r * 1.15) * t), cy + sa * (r * 1.15 + (L - r * 1.15) * t))
                        e = 0.013 * cv.ppu
                        d.ellipse((x - e, y - e, x + e, y + e), fill=dots)
            draw_sun(cv, d, cx, cy, r, col, 24)
        cv.overlay(draw, relief=1.0)
    return f


def lay_ribbon_glyphs(specs, col=GOLD_T):
    """The stole's medallions along its length (sv from the end): ("sun" | "cross" | "rays", sv, size)."""
    def f(cv):
        g = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(col) * 0.28)

        def cross(d, x, y, r, fill):
            w = r * 0.26
            d.polygon([(x - w, y - r), (x + w, y - r), (x + w * 0.7, y - w), (x + r, y - w), (x + r, y + w),
                       (x + w * 0.7, y + w), (x + w, y + r), (x - w, y + r), (x - w * 0.7, y + w), (x - r, y + w),
                       (x - r, y - w), (x - w * 0.7, y - w)], fill=fill)

        def draw(d):
            for kind, sv, size in specs:
                x, y = cv.px(0.0, sv)
                R = size / 2 * cv.ppu
                o = max(1, P.S) * 1.5
                if kind == "sun":
                    P.sun_pts(d, x + o, y + o, R, 12, sh, core=None)
                    P.sun_pts(d, x, y, R, 12, g, core="#FFE9B8", ring=P.rgb8(P.hexf(col) * 0.6))
                elif kind == "cross":
                    cross(d, x + o, y + o, R, sh)
                    cross(d, x, y, R, g)
                    e = R * 0.3
                    d.ellipse((x - e, y - e, x + e, y + e), outline=g, width=max(1, int(R * 0.12)),
                              fill=P.rgb8(P.hexf(AMBER)))
                elif kind == "rays":
                    for a in range(-60, 61, 30):
                        ca, sa = math.sin(math.radians(a)), -math.cos(math.radians(a))
                        d.line((x, y + R * 0.4, x + ca * R, y + R * 0.4 + sa * R), fill=g, width=max(1, int(R * 0.12)))
                    d.pieslice((x - R * 0.42, y, x + R * 0.42, y + R * 0.84), 180, 360, fill=g)
        cv.overlay(draw, relief=1.0)
    return f


def lay_sleeve_trim(sv0, sv1, width=0.085, us=(0.25, 0.75), col=GOLD_T):
    """v3: the upper sleeve's lamowka: a dusk-blue strip down the outer seam (ring U 0.75 on the left sleeve, 0.25 on
    the right; both are painted, the style is shared) from the bicep band to the shoulder, gold edge lines, small
    embroidered suns along it (the cuffs' motif)."""
    def f(cv):
        g = P.hexf(DUSK)
        for uc in us:
            sc = (2 * uc - 1) * cv.half
            m = (np.abs(cv.su - sc) < width / 2) & (cv.sv > sv0) & (cv.sv < sv1)
            cv.img = np.where(m[..., None], g[None, None, :] * (0.9 + 0.1 * cv.img.mean(axis=2, keepdims=True)),
                              cv.img)
        gl, sh = P.rgb8(P.hexf(col)), P.rgb8(P.hexf(col) * 0.3)

        def draw(d):
            lw = max(1, int(0.012 * cv.ppu))
            for uc in us:
                for side in (-1, 1):
                    pts = []
                    for yy in range(0, cv.h, 2):
                        sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                        if sv0 <= sv <= sv1:
                            su = (2 * uc - 1) * cv.half_at(sv) + side * (width / 2 - 0.012)
                            pts.append(cv.px(su, sv))
                    if len(pts) > 1:
                        d.line(pts, fill=gl, width=lw)
                n = max(1, int((sv1 - sv0) / 0.13))
                for k in range(n):
                    sv = sv0 + (k + 0.5) * (sv1 - sv0) / n
                    x, y = cv.px((2 * uc - 1) * cv.half_at(sv), sv)
                    R = width * 0.36 * cv.ppu
                    P.sun_pts(d, x + 1.5 * P.S, y + 1.5 * P.S, R, 12, sh, core=None)
                    P.sun_pts(d, x, y, R, 12, gl, core="#FFE9B8", ring=P.rgb8(P.hexf(col) * 0.62))
        cv.overlay(draw, relief=1.0)
    return f


def lay_sewn_seams(fracs, dark=0.80, light=1.05):
    """v4: readable sewn seams on the big white fields: a 2 px darker seam line (slightly engraved in the normal
    map) with a 1 px lit ridge beside it and dashed stitches, at fractions of the half width (-1..1)."""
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
        k = (1 - (1 - dark) * a) * (1 + (light - 1) * b) * (1 - 0.12 * c)
        cv.img = cv.img * k[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.35 * a)
    return f


def lay_band_shadows(bands, below=0.16, above=0.07, reach=0.035, edges=None):
    """v4: the cloth just outside each trim band darkens (the band is thicker cloth lying on top): bands are
    (sv_lo, sv_hi) intervals; edges = width of the open-edge lamowka (the shadow runs inside it)."""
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


def lay_hem_wear(height=0.55, amount=0.07, seed=7):
    """v4: light wear along the hem: threadbare patches (a touch lighter and greyer), small dirt specks and short
    frayed threads at the very edge; fading out by `height` over the hem."""
    def f(cv):
        rng = np.random.default_rng(seed)
        fade = np.clip(1 - cv.sv / height, 0, 1) ** 1.4
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), rng)
        patch = np.clip((n - 0.25) / 0.5, 0, 1) * fade
        grey = cv.img.mean(axis=2, keepdims=True)
        cv.img = cv.img * (1 - 0.5 * amount * patch[..., None]) + (grey * 1.04) * (0.5 * amount * patch[..., None])
        cv.img = cv.img * (1 + 0.6 * amount * patch[..., None])
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = random.Random(seed)
        area = cv.W * height
        for _ in range(int(area * 60)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            sv = height * r.random() ** 2.2
            x, y = cv.px(su, sv)
            e = r.uniform(0.004, 0.009) * cv.ppu
            d.ellipse((x - e, y - e, x + e, y + e), fill=(92, 78, 58, int(r.uniform(40, 90))))
        for _ in range(int(cv.W * 30)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            x, y = cv.px(su, 0.0)
            ln = r.uniform(0.015, 0.05) * cv.ppu
            d.line((x, y, x + r.uniform(-0.3, 0.3) * ln, y - ln), fill=(120, 104, 80, 110), width=1)
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_creases(n=8, top_frac=0.35, seed=3, strength=0.12):
    """v4: crisp painted creases instead of only soft fold smudges: tapered dark strokes falling from the belt
    (gathered cloth), each with a lit edge, engraved in the normal map (no V creases at the hem: they read as tears)."""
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
        cv.img = cv.img * ((1 - strength * a) * (1 + 0.05 * b))[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.25 * a)
    return f


def lay_highlight_cap(cap=0.90):
    """v3: no burnt-out white in the colour map: a soft knee on the brightest channel above `cap` (gloss lives in
    the MR map; the colour keeps only AO, folds and lit edges)."""
    def f(cv):
        mx = cv.img.max(axis=2, keepdims=True)
        k = np.where(mx > cap, (cap + (mx - cap) * 0.3) / np.maximum(mx, 1e-4), 1.0)
        cv.img = cv.img * k
    return f


def lay_cord_twist(period=0.05, col=CORD):
    """A twisted cord: diagonal strands (light ridge, dark groove) along the tube."""
    def f(cv):
        ph = 2 * math.pi * (cv.U * 3 + cv.sv / period)
        s = np.sin(ph)
        cv.mul(1 + 0.32 * np.where(s > 0, s * 0.7, s * 1.3))
    return f


def lay_enamel(rays=24, inner=0.42):
    """The halo's enamel plate (rows from the centre out): dusk blue darkening to the rim, gold wedge rays from the
    boss to the rim between fine cloisonne lines, a gold dot at each wedge's foot."""
    def f(cv):
        r = np.clip(cv.V, 0, 1)
        cv.mul(1.15 - 0.35 * r)
        g = P.rgb8(P.hexf(GOLD_T))
        gl = P.rgb8(P.hexf(GOLD_L))
        line = P.rgb8(P.hexf(GOLD_T) * 0.6)

        def at(fr, v):
            sv = v * cv.H
            half = cv.half_at(sv)
            return cv.px((fr - 0.5) * 2 * half, sv)

        def draw(d):
            for k in range(rays):
                c = (k + 0.5) / rays
                w = 0.5 / rays * (0.55 if k % 2 == 0 else 0.3)
                v1 = 1.0 if k % 2 == 0 else 0.86
                d.polygon([at(c - w, inner), at(c, v1), at(c + w, inner)], fill=g if k % 2 == 0 else gl)
                e = 0.016 * cv.ppu
                x, y = at(c, inner - 0.04)
                d.ellipse((x - e, y - e, x + e, y + e), fill=g)
                xa, ya = at(k / rays, inner)
                xb, yb = at(k / rays, 1.0)
                d.line((xa, ya, xb, yb), fill=line, width=max(1, int(0.005 * cv.ppu)))
        cv.overlay(draw, relief=0.8)
    return f


def engrave_rays(n=24, col="#6A4E22"):
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                d.line((x, 0, x, cv.h), fill=c, width=max(1, int(0.006 * cv.ppu)))
        cv.overlay(draw, relief=-0.5)
    return f


def engrave_pierced(rows=3, n=10, col="#1E140A"):
    """The censer's pierced lid: rows of small holes (dark), each with a lit lower lip."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        lip = P.rgb8(P.hexf(GOLD_L))

        def draw(d):
            for j in range(rows):
                y = cv.h * (0.62 + 0.11 * j)
                for k in range(n):
                    x = (k + 0.5 + 0.5 * (j % 2)) * cv.w / n
                    e = 0.012 * cv.ppu * (1.2 - 0.25 * j)
                    d.ellipse((x - e, y - e + 1, x + e, y + e + 1), fill=lip)
                    d.ellipse((x - e, y - e, x + e, y + e), fill=c)
        cv.overlay(draw, relief=-0.6)
    return f


def engrave_links(col="#3A2A12"):
    """Chain links painted on a thin tube: dark gaps across it every ~0.045 studs, alternate links turned (lighter)."""
    def f(cv):
        n = max(4, int(cv.H / 0.045))
        k = np.floor(cv.V * n)
        fr = cv.V * n - k
        gap = np.exp(-((fr - 0.5) / 0.12) ** 2)
        turned = np.where(k % 2 == 0, 1.12, 0.86)
        cv.mul(turned * (1 - 0.7 * gap))
    return f


def lay_buttons(col=BRASS, n=6, top=0.9, bottom=0.35):
    def f(cv):
        def draw(d):
            for k in range(n):
                sv = cv.H * (bottom + (top - bottom) * k / max(1, n - 1))
                x, y = cv.px(0, sv)
                r = 0.022 * cv.ppu
                d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(col)))
                d.ellipse((x - r * .4, y - r * .6, x, y - r * .1), fill=P.rgb8(P.hexf("#E8D49A")))
            for s in (-0.035, 0.035):
                pts = [cv.px(s, cv.H * v) for v in (0.0, 1.0)]
                d.line(pts, fill=P.rgb8(P.hexf(ALB) * 0.72), width=max(1, int(0.006 * cv.ppu)))
        cv.overlay(draw)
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


def styles(variant):
    emb = 0.7
    st = {}
    hem_band = [lay_band("bottom", 0.17, DUSK, GOLD_T, motif="rays", spacing=0.16, motif_size=0.36, offset=0.03),
                lay_band("bottom", 0.03, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C", lines=0, spacing=0.05)]
    st["robe_skirt"] = dict(col=WHITE, weave=0.0, slub=0.03, mottle=0.05, fold_amount=0.30, relief=emb, layers=[
        lay_linen_folds(0.42, 0.05), lay_seams((-0.5, 0.5), WHITE), lay_wear(0.12, 0.35)] + hem_band + [
        lay_band("edges", 0.07, GALLOON, "#8A6A35", motif="sun", motif_col="#6E5226", spacing=0.16, motif_size=0.42)])
    st["robe_torso"] = dict(col=WHITE, weave=0.0, slub=0.03, mottle=0.05, fold_amount=0.2, relief=emb, layers=[
        lay_linen_folds(0.4, 0.04),
        lay_band("edges", 0.06, GALLOON, "#8A6A35", motif="sun", motif_col="#6E5226", spacing=0.13, motif_size=0.42)])
    st["sleeve"] = dict(col=WHITE, weave=0.0, slub=0.03, mottle=0.05, fold_amount=0.34, relief=emb, layers=[
        lay_linen_folds(0.3, 0.05),
        lay_band("bottom", 0.025, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C", lines=0, spacing=0.05,
                 offset=0.20),
        lay_band("bottom", 0.08, WHITE, GOLD_T, motif="sun", motif_col=GOLD_T, spacing=0.12, offset=0.62,
                 motif_size=0.42)])
    st["robe_cuff"] = dict(col=DUSK, weave=0.0, slub=0.0, mottle=0.06, relief=emb, layers=[
        lay_band("bottom", 0.17, DUSK, GOLD_T, motif="rays", spacing=0.12, offset=0.05, lines=1, motif_size=0.36),
        lay_band("top", 0.022, GALLOON, GALLOON, motif="dots", motif_col=GALLOON, lines=0, spacing=1)])
    st["lining"] = dict(col=DUSK, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.25, density=0.6)
    # v4: the robe's and the alb's inside: ivory silk (the cope keeps the dusk lining)
    st["lining_silk"] = dict(col=IVORY, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.18, density=0.5,
                             edge_light=0.0)
    st["tunic"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, relief=0.4, layers=[
        lay_linen_folds(0.3, 0.05), lay_buttons(),
        lay_band("top", 0.05, GALLOON, "#8A6A35", motif="diamonds", motif_col="#6E5226", spacing=0.07)])
    st["tunic_collar"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, relief=0.5, layers=[
        lay_band("bottom", 0.13, DUSK, GOLD_T, motif="sun", spacing=0.11, offset=0.025, motif_size=0.38)])
    st["alb_skirt"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, fold_amount=0.24, relief=0.5, layers=[
        lay_linen_folds(0.26, 0.06), lay_wear(0.10, 0.2),
        lay_band("bottom", 0.16, ALB, "#A99F8A", motif="lace", motif_col="#B8AE98", spacing=0.08, lines=1,
                 motif_size=0.32)])
    st["tunic_cuff"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, fold_amount=0.3, layers=[
        lay_band("bottom", 0.05, ALB, "#A99F8A", motif="lace", motif_col="#B8AE98", spacing=0.045, lines=1,
                 motif_size=0.4)])
    st["trousers"] = dict(col=TROUSERS, weave=0.0, slub=0.04, mottle=0.06, layers=[])
    st["cope"] = dict(col=IVORY, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.30, relief=emb, layers=[
        lay_linen_folds(0.5, 0.04),
        lay_sunburst(0.66, 0.46, 2.3, n_rays=13, spread=140.0),
        lay_wear(0.10, 0.25),
        lay_band("bottom", 0.20, DUSK, GOLD_T, motif="sun", spacing=0.2, motif_size=0.34, offset=0.0),
        lay_band("edges", 0.14, DUSK, GOLD_T, motif="sun", spacing=0.2, motif_size=0.42),
        lay_band("bottom", 0.016, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1, offset=0.20),
        lay_band("edges", 0.016, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1, offset=0.14)])
    st["mozzetta"] = dict(col=IVORY, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.26, relief=emb, layers=[
        lay_sunburst(0.42, 0.26, 0.9, n_rays=13, spread=170.0),
        lay_band("bottom", 0.10, DUSK, GOLD_T, motif="sun", spacing=0.16, motif_size=0.40),
        lay_band("edges", 0.08, DUSK, GOLD_T, motif="dots", spacing=0.1, motif_size=0.3),
        lay_band("bottom", 0.014, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1, offset=0.10)])
    glyphs = [("sun", 0.30, 0.22), ("cross", 0.62, 0.17), ("sun", 0.95, 0.15), ("rays", 1.30, 0.14),
              ("cross", 1.62, 0.13), ("rays", 1.95, 0.13)]
    st["stole"] = dict(col=DUSK, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.22, relief=emb, layers=[
        lay_band("bottom", 0.075, GALLOON, "#7A5C2C", motif="dots", motif_col="#5C4524", spacing=0.05, lines=1),
        lay_ribbon_glyphs(glyphs),
        lay_band("edges", 0.03, GALLOON, "#7A5C2C", motif="dots", motif_col="#7A5C2C", lines=0, spacing=1,
                 motif_size=0.2)])
    st["fringe"] = dict(col=GOLD_T, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.022, "#7A5C2C", 0.006)])
    st["tassel"] = dict(col=GOLD_T, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.03, "#7A5C2C", 0.008)])
    st["collar_out"] = dict(col=IVORY, weave=0.0, mottle=0.05, relief=emb, layers=[
        lay_band("top", 0.09, DUSK, GOLD_T, motif="sun", spacing=0.13, motif_size=0.4),
        lay_band("top", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)])
    st["collar_in"] = dict(col=DUSK, weave=0.0, mottle=0.06, relief=emb, layers=[
        lay_sunburst(0.0, 0.0001, 0.5, n_rays=17, spread=170.0),
        lay_band("top", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)])
    st["cord"] = dict(col=CORD, weave=0.0, mottle=0.08, layers=[lay_cord_twist()])
    st["knot"] = dict(col=CORD, weave=0.0, mottle=0.1, layers=[lay_lines_v(0.04, "#9C8550", 0.01)])
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["shoe"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["strap"] = dict(kind="leather", col=LEATHER_D, stitch_rows=None)
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.18)
    st["gold"] = dict(kind="brass", col=GOLD_M, patina=0.06, engrave=engrave_rays(24))
    st["gold_ray"] = dict(kind="brass", col="#E4C26C", patina=0.0, engrave=engrave_rays(40, "#9A7634"), density=0.3)
    st["gold_plain"] = dict(kind="brass", col=GOLD_M, patina=0.05)
    st["censer"] = dict(kind="brass", col="#A88442", patina=0.3, engrave=engrave_pierced())
    st["enamel"] = dict(col=DUSK, weave=0.0, mottle=0.08, layers=[lay_enamel()], edge_light=0.0)
    st["crystal"] = dict(kind="crystal4", foot=0.22)
    st["chain"] = dict(kind="brass", col=BRASS, patina=0.15)
    st["chainlinks"] = dict(kind="brass", col=GOLD_M, patina=0.05, engrave=engrave_links(), density=0.6)
    if variant in ("v3", "v4"):
        # (2) white linen: ridges barely lighten, no blown-out white in the colour map
        for k in ("robe_skirt", "robe_torso", "sleeve", "tunic", "tunic_collar", "alb_skirt", "tunic_cuff", "cope",
                  "mozzetta", "collar_out"):
            st[k]["ridge"] = 0.25
            st[k]["edge_light"] = 0.08
            st[k]["layers"] = st[k].get("layers", []) + [lay_highlight_cap(0.90)]
        # (4) the upper sleeve: a sun band round the bicep and a sun lamowka down the outer seam to the shoulder
        st["sleeve"]["layers"] = st["sleeve"]["layers"][:2] + [
            lay_band("bottom", 0.11, DUSK, GOLD_T, motif="sun", spacing=0.12, offset=0.98, lines=2, motif_size=0.40),
            lay_band("bottom", 0.018, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C", lines=0, spacing=0.05,
                     offset=1.11),
            lay_sleeve_trim(1.13, 1.62), lay_highlight_cap(0.90)]
        # (1) halo rays: a lighter gold, faint engraving (the dark radial lines read as hair strands), lit rims
        st["gold_ray"] = dict(kind="brass", col="#F0D27E", patina=0.0, engrave=engrave_rays(8, "#C9A24E"),
                              density=0.4)
        # (6) the freed atlas space: the stole and the cope's back sun get more texels
        st["stole"]["density"] = 1.35
        st["cope"]["density"] = 1.15
    if variant == "v4":
        # (4) the big white fields: sewn seams, a shadow next to every lamowka, light wear at the hem and crisp
        # creases (before the highlight knee, which stays the last layer)
        extra = {
            "robe_skirt": [lay_sewn_seams((-0.62, -0.18, 0.18, 0.62)), lay_creases(9, 0.4, 3),
                           lay_hem_wear(0.6, 0.08, 7), lay_band_shadows([(0.0, 0.20)], edges=0.07)],
            "robe_torso": [lay_sewn_seams((-0.45, 0.45)), lay_band_shadows([], edges=0.06)],
            "sleeve": [lay_sewn_seams((0.0,)), lay_creases(5, 0.25, 11, 0.09),
                       lay_band_shadows([(0.20, 0.225), (0.62, 0.70), (0.98, 1.09), (1.11, 1.128)])],
            "tunic": [lay_sewn_seams((-0.5, 0.5)), lambda cv: lay_band_shadows([(cv.H - 0.05, cv.H)])(cv)],
            "alb_skirt": [lay_sewn_seams((-0.5, 0.0, 0.5)), lay_creases(7, 0.3, 5, 0.09), lay_hem_wear(0.5, 0.06, 9),
                          lay_band_shadows([(0.0, 0.16)])],
            "cope": [lay_band_shadows([(0.0, 0.216)], below=0.10, above=0.10, edges=0.156)],
        }
        for k, more in extra.items():
            ly = st[k]["layers"]
            st[k]["layers"] = ly[:-1] + more + ly[-1:]
        # the stole reads from the front camera: bright gold lamowki (wider, lit) with a dark inner line
        st["stole"]["layers"] = [
            lay_band("bottom", 0.075, "#E2C273", "#7A5C2C", motif="dots", motif_col="#6E5226", spacing=0.05, lines=1),
            lay_ribbon_glyphs(glyphs, col="#E4C46C"),
            lay_band("edges", 0.048, "#E8C978", "#5C4524", motif="dots", motif_col="#9C7A3E", lines=1, spacing=1,
                     motif_size=0.18),
            lay_band("edges", 0.008, "#1A2830", "#1A2830", motif="dots", motif_col="#1A2830", lines=0, spacing=1,
                     offset=0.048, motif_size=0.01)]
    return st


# ---------------------------------------------------------------------------------------------------------------
# small parts


def sun_clasp(c, normal, r, name, layer="L5_Ozdoby", weights="UpperTorso", rays=12):
    rot = G.mat_look(normal)
    out = []
    for k in range(rays * 2):
        rr = r if k % 2 == 0 else r * 0.55
        a = math.radians(90 + 180.0 * k / rays)
        out.append((rr * math.cos(a), rr * math.sin(a)))
    v, f = G.prism(out, r * 0.3, c, rot, dome=r * 0.2)
    pcs = [Piece(name, layer, "metal", "gold_plain", weights, verts=v, faces=f, inside=c)]
    pcs.append(gem(c - normal.normalized() * r * 0.18, normal, r * 0.32, name + "_gem", layer, weights))
    pcs[-1].style = "crystal"
    return pcs


def chain_tube(p0, p2, sag, name, layer="L5_Ozdoby", weights="UpperTorso", wire=0.012, seg=12, link=0.05):
    """A light chain: a thin 3-sided tube along a quadratic curve, its links painted (budget: a modelled chain costs
    ~36 triangles a link)."""
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / seg for i in range(seg + 1)]]
    pc = Piece(name, layer, "metal", "chainlinks", weights, rows=G.tube_rows(pts, wire, 3, closed_path=False),
               closed=True, uvmode="norm", inside=(p0 + p2) / 2)
    return [pc]


def tassel(top, name, layer, wt, length=0.17, r=0.05, sides=6):
    rows = G.lathe(top, Z, [(r, -length), (r * 0.88, -length * 0.58), (r * 0.44, -length * 0.24),
                            (r * 0.64, -length * 0.17), (r * 0.64, -length * 0.03), (r * 0.28, 0.0)], sides)
    return Piece(name, layer, "thread", "tassel", wt, rows=rows, closed=True,
                 caps=(top - Z * (length + 0.005), top + Z * 0.01), uvmode="norm", share="tassel")


# ---------------------------------------------------------------------------------------------------------------
# L1 alb


def alb():
    pcs = []
    torso_w = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    # body B v3 torso + 0.032 (chest 0.825 -> 0.857)
    prof = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.656, 0.405, 0.0, 2.45), (0.95, 0.748, 0.430, -0.012, 2.4),
            (1.26, 0.858, 0.446, -0.02, 2.4), (1.47, 0.878, 0.424, -0.01, 2.4), (1.625, 0.794, 0.384, 0.0, 2.35),
            (1.745, 0.624, 0.326, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.90, 0.300, 0.258, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_torso", "L1_Alba", "linen", "tunic", torso_w, rows=rows, closed=True))
    # the amice: a rolled embroidered collar round the neck
    prof = [(1.84, 0.384, 0.312), (1.90, 0.312, 0.276), (1.99, 0.310, 0.272), (2.05, 0.282, 0.252)]
    rows = [G.ring(Vector((0, 0.01, z)), a, b, 2.1, 20) for z, a, b in prof]
    pcs.append(Piece("tunic_collar", "L1_Alba", "linen", "tunic_collar", "UpperTorso", rows=rows, closed=True))
    # the ankle-length under-skirt (inside the robe's skirt, 0.06 longer, a narrower front split)
    zs = [0.40, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76, -2.19]
    gaps = [1.0, 2.0, 3.0, 5.0, 7.0, 8.5, 10.0, 11.0, 12.0]
    cols, nfold = 25, 14
    if v4():  # v4: lined (ivory silk, no see-through hole in the run from behind); fewer rows / columns pay for it
        zs = [0.40, 0.20, -0.15, -0.70, -1.25, -1.76, -2.19]
        gaps = [1.0, 2.0, 4.0, 7.0, 9.5, 11.0, 12.0]
        cols, nfold = 19, 9
    rows, cents, amps = [], [], []
    for z, g in zip(zs[::-1], gaps[::-1]):
        a, b, cy, amp = skirt_at(max(z, -2.10))
        d = 0.045 if z > 0.3 else 0.04
        a, b = a - d - (0.012 if z < -2.0 else 0.0), b - d - (0.012 if z < -2.0 else 0.0)
        if z > 0.3:
            a, b = 0.700, 0.420
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, cols, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp * 0.6)
    rows, F = fold_rows(rows, cents, amps, nfold, phase=1.1, edge_fade=0.06, closed=False)
    pcs.append(Piece("alb_skirt", "L1_Alba", "linen", "alb_skirt", lambda p: w_skirt(p, 0.3, LOWER, 0.3, True),
                     rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.6)),
                     double={"thick": 0.016, "style": "lining_silk", "slot": "silk", "density": 0.4} if v4() else None))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # narrow lace cuff at the wrist (pivot 0.08), out of the bell sleeve
        prof = [(-0.045, 0.188, 0.234), (0.02, 0.180, 0.224), (0.16, 0.176, 0.218)]
        if v4():  # v4: the lace cuff hugs the wrist (body B: forearm 0.144 x 0.134 at z 0.05-0.10, hand 0.12 x 0.20)
            prof = [(-0.045, 0.168, 0.238), (0.02, 0.160, 0.220), (0.16, 0.158, 0.212)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.014, 0.005, 0.0], 6)
        pcs.append(Piece("tunic_cuff_" + side, "L1_Alba", "linen", "tunic_cuff", side + "LowerArm", rows=rows,
                         closed=True, fold=F))
        # trousers over the body's knee breeches, into the shoes (shin v3: 0.216 at -1.60)
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.288, 0.288, 0.0),
                (-0.78, 0.304, 0.304, 0.0), (-0.52, 0.322, 0.322, 0.0), (-0.24, 0.334, 0.334, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Alba", "linen", "trousers", w_leg(side), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 robe


def robe():
    pcs = []
    # body B v3 torso + 0.065 at the chest (over the alb), a V opening in front
    prof = [(0.36, 0.734, 0.454, 0.00, 2.45, 1.5), (0.62, 0.690, 0.440, 0.00, 2.45, 1.5),
            (0.95, 0.784, 0.464, -0.012, 2.45, 2.5), (1.26, 0.892, 0.478, -0.02, 2.5, 7.0),
            (1.47, 0.912, 0.458, -0.01, 2.5, 15.0), (1.625, 0.828, 0.416, 0.00, 2.45, 25.0),
            (1.745, 0.658, 0.358, 0.01, 2.3, 33.0), (1.84, 0.488, 0.314, 0.01, 2.1, 40.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_torso", "L2_Szata", "linen", "robe_torso",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 33 if v3() else 37, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = fold_rows(rows, cents, amps, 12, phase=0.4, edge_fade=0.08, closed=False)
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i]
    pcs.append(Piece("robe_skirt", "L2_Szata", "linen", "robe_skirt", lambda p: w_skirt(p, 0.3, LOWER),
                     rows=rows, closed=False, fold=F,
                     double={"thick": 0.022, "style": "lining_silk" if v4() else "lining", "slot": "silk"},
                     inside=Vector((0, 0, -0.6))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a bell sleeve: fitted cap, a soft elbow, widening to 0.35 at the cuff (shoulder pivot x 0.95, z 1.37)
        prof = [(0.10, 0.350), (0.24, 0.334), (0.42, 0.312), (0.60, 0.292), (0.76, 0.272), (0.86, 0.274),
                (1.00, 0.288), (1.16, 0.288), (1.30, 0.278), (1.44, 0.258), (1.55, 0.218), (1.62, 0.14)]
        amps = [0.010, 0.016, 0.018, 0.016, 0.006, 0.016, 0.012, 0.008, 0.0, 0, 0, 0]
        if v3():  # the upper-arm puff 15% smaller (never under the body's arm + 0.05)
            prof = [(z, max(0.235, r * (1.0 - 0.15 * ss(0.80, 1.05, z))) if z < 1.5 else r) for z, r in prof]
        c = [Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.05 * ss(0.8, 0.15, z)), 0.0, z)) for z, _ in prof]
        # the bell flares front-back, not into the hips: x half axis at most 0.235 (v3: 0.215, the waist shows
        # between the arm and the robe)
        xa, xb = (0.215, 0.055) if v3() else (0.235, 0.15)
        rows = [G.ring(cc, min(r, xa + xb * ss(0.85, 1.1, z)), r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        cap = Vector((sx * 0.77, 0, 1.66))
        if v4():
            # v4: a rounded shoulder (no square box from the front): the rows above the armpit follow an ellipse
            # (outer edge x 0.87 + 0.30, height 0.33 over z 1.36, depth 0.255), the inner wall stays under the robe
            prof, c, amps, rows = prof[:9], c[:9], amps[:9], rows[:9]
            for z in (1.43, 1.53, 1.60, 1.645):
                e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
                outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
                cc = Vector((sx * (outer + inner) / 2, 0.0, z))
                rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 12))
                prof.append((z, 0.255 * e))
                c.append(cc)
                amps.append(0.0)
            cap = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "linen", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, cap)))
        # the turned-back dusk-blue cuff round the bell's mouth
        prof = [(0.07, 0.330), (0.085, 0.372), (0.18, 0.366), (0.27, 0.352), (0.285, 0.330)]
        rows = [G.ring(Vector((sx * 1.005, 0, z)), r * xa / 0.33 + (0.02 if 0.08 < z < 0.28 else 0.0)
                       + (0.012 if v3() else 0.0), r * 0.98,
                       2.1, 12) for z, r in prof]
        pcs.append(Piece("robe_cuff_" + side, "L2_Szata", "velvet", "robe_cuff", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((sx * 1.005, 0, 0.18))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 cope / mozzetta, collar, stole


def cope(under_all, under_trunk, hem_back=-1.50):
    """v1a/v2: a long ivory cope from the collar to the calves, hanging behind the arms (|x| <= 0.72 at the hips,
    out of the arms' swing), widening over the skirt below the hands; dusk-blue lining and border, the sun and its
    rays over the back. Below the hips it is skinned like the skirt (it follows the legs with it)."""
    bvh_all, bvh_trunk = grid_bvh(under_all), grid_bvh(under_trunk)
    C, R = (21 if v3() else 23), 12  # v3: 2 columns fewer (triangle reserve for the halo's thick rim)
    cy = 0.03

    def hull_r(bvh, z, t):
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

    def xw_of(z):
        if v3():  # narrower at the waist, flaring with the robe to the hem (an A from behind)
            return interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40], [1.16, 0.98, 0.76, 0.66, 0.66, 0.72, 0.84])
        return interp(z, [-2.0, -1.0, -0.55, 0.8, 1.2, 1.40], [0.98, 0.88, 0.72, 0.70, 0.72, 0.84])

    rows = []
    for j in range(R - 1, -1, -1):
        s_ = j / (R - 1)
        ta = interp(s_, [0.0, 0.55, 0.78, 0.9, 1.0], [24.0, 24.0, 14.0, -6.0, -30.0])
        zc = lerp(hem_back + 0.3, 1.86, s_ ** 0.9)
        if zc < 1.40:
            xw = xw_of(zc)
            lo_, hi_ = 0.0, 80.0
            for _ in range(18):
                mid = (lo_ + hi_) / 2
                rr = hull_r(bvh_trunk, zc, math.radians(mid)) + lerp(0.06, 0.034, s_)
                if rr * math.cos(math.radians(mid)) > xw:
                    lo_ = mid
                else:
                    hi_ = mid
            ta = max(ta, (lo_ + hi_) / 2)
        row = []
        for i in range(C):
            f = i / (C - 1)
            e = abs(2 * f - 1)
            t = math.radians(lerp(ta, 180.0 - ta, f))
            z_hem = hem_back + 0.55 * e ** 1.7
            z_top = 1.86 - 0.05 * e ** 2
            z = lerp(z_hem, z_top, s_ ** 0.9)
            k_all = ss(1.28, 1.46, z)
            r = hull_r(bvh_trunk, z, t) * (1 - k_all) + hull_r(bvh_all, z, t) * k_all if 0 < k_all < 1 else \
                hull_r(bvh_all if k_all >= 1 else bvh_trunk, z, t)
            r += lerp(0.085 if v4() else 0.06, 0.034, s_)
            p = Vector((r * math.cos(t), cy + r * math.sin(t), z))
            if rows and z < 1.5:
                above = rows[-1][i]
                p.y = max(p.y, above.y - 0.012)
                p.y += 0.06 * (1 - s_) ** 1.5 * max(0.0, math.sin(t))
            if v3():
                xmax = interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40, 1.56],
                              [1.18, 1.0, 0.78, 0.68, 0.68, 0.74, 0.90, 1.4])
            else:
                xmax = interp(z, [-2.0, -1.0, -0.55, 0.8, 1.2, 1.40, 1.56], [1.0, 0.9, 0.74, 0.72, 0.74, 0.90, 1.4])
            if abs(p.x) > xmax:
                p.x = math.copysign(xmax, p.x)
            row.append(p)
        rows.append(row)
    rows = rows[::-1]
    cents = [Vector((0, cy, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    amps = [0.05, 0.046, 0.041, 0.035, 0.029, 0.022, 0.015, 0.009, 0.004, 0.0, 0.0, 0.0]
    rows, F = fold_rows(rows, cents, amps, 19, phase=0.3, edge_fade=0.05, closed=False)
    for i, q in enumerate(rows[0]):
        q.z += 0.035 * F[0][i]

    def torso(p):
        up = ss(0.20, 0.70, p.z)
        base = {"UpperTorso": up, "LowerTorso": 1 - up} if up < 1 else {"UpperTorso": 1.0}
        k = ss(0.30, -0.40, p.z)  # below the hips: like the skirt under it
        if k <= 0:
            return base
        wl = w_skirt(p, 0.6 if v4() else 0.3, LOWER)  # v4: a softer crease down the back in the run
        out = {b: v * (1 - k) for b, v in base.items()}
        for b, v in wl.items():
            out[b] = out.get(b, 0.0) + v * k
        return out
    wt = w_shoulders(0.55, z0=1.80, z1=1.40, x0=0.70, x1=1.10, base=torso)
    pcs = [Piece("cope", "L3_Wierzch", "silk", "cope", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.032 if v4() else 0.024, "style": "lining", "slot": "silk", "density": 0.4},
                 inside=Vector((0, cy, 0.6)))]
    hem = rows[0]
    path = [rows[j][0] for j in range(R - 2, 0, -1)] + hem + [rows[j][-1] for j in range(1, R - 1)]
    path = [q + (q - Vector((0, cy, q.z))).normalized() * 0.006 for q in path]
    pcs.append(Piece("cope_galloon", "L3_Wierzch", "metal", "brass", wt,
                     rows=G.tube_rows(path, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, cy, 0.6))))
    return pcs, rows


def mozzetta():
    """v1b: a short ivory shoulder cape: the hem at the chest in front (1.08), dipping to 0.80 at the back (the sun
    and its rays embroidered there), open in front, dusk-blue border and lining."""
    prof = [(1.86, 0.475, 0.385, 0.02, 15), (1.80, 0.660, 0.452, 0.03, 15), (1.73, 0.842, 0.512, 0.04, 16),
            (1.64, 0.998, 0.560, 0.05, 17), (1.52, 1.118, 0.598, 0.05, 18), (1.37, 1.205, 0.628, 0.05, 19),
            (1.22, 1.262, 0.648, 0.05, 20), (1.10, 1.288, 0.660, 0.05, 21)]
    prof = prof[::-1]
    C = 33
    rows = [G.ring(Vector((0, cy, z)), a, b, 2.15, C, -90 + g, 270 - g) for z, a, b, cy, g in prof]
    for i, p in enumerate(rows[0]):
        t = math.atan2(p.y - 0.05, p.x)
        back = max(math.sin(t), 0.0)
        p.z = 1.10 - 0.30 * back ** 1.4 - 0.05 * max(math.cos(t) ** 2, 0.0) ** 6
        if back > 0.3:  # the back part hangs straight down from the shoulder blades
            p.y = max(p.y, 0.62 * math.sin(t))
    for j in (1, 2):
        for i, p in enumerate(rows[j]):
            t = math.atan2(p.y - 0.05, p.x)
            back = max(math.sin(t), 0.0)
            p.z = lerp(p.z, rows[0][i].z + (prof[j][0] - prof[0][0]), 0.6 * back ** 1.4)
    cents = [Vector((0, r[3], r[0])) for r in prof]
    rows, F = fold_rows(rows, cents, [0.02, 0.014, 0.008, 0.0, 0.0, 0.0, 0.0, 0.0], 13, edge_fade=0.06,
                        closed=False)
    push_out_arms(rows, 0.35, z1=1.28, x=0.955)
    wt = w_shoulders(0.75)
    pcs = [Piece("mozzetta", "L3_Wierzch", "silk", "mozzetta", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.022, "style": "lining", "slot": "silk", "density": 0.5},
                 inside=Vector((0, 0, 1.4)))]
    hem = rows[0]
    path = [rows[j][0] for j in range(len(rows) - 2, 0, -1)] + hem + [rows[j][-1] for j in range(1, len(rows) - 1)]
    path = [q + (q - Vector((0, 0.05, q.z))).normalized() * 0.006 for q in path]
    pcs.append(Piece("mozzetta_galloon", "L3_Wierzch", "metal", "brass", wt,
                     rows=G.tube_rows(path, 0.013, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0.05, 1.3))))
    return pcs


def stand_collar(hbvh, z_top, flare_a, flare_b, lean, t0, t1, name="collar", rim=0.035, n_rows=4):
    """A stiff collar rising behind the head from the neckline (z 1.84), open in front: ivory outside with a dusk
    band of suns, dusk inside with a fan of gold rays (seen round the head from the front), a gold binding."""
    S = [k / (n_rows - 1) for k in range(n_rows)]
    C = 25
    rows = []
    for s in S:
        e_s = s ** 0.85
        a = lerp(0.49, flare_a, e_s)
        b = lerp(0.41, flare_b, e_s)
        cy = lerp(0.03, lean, s ** 1.3)
        row = []
        for i in range(C):
            f = i / (C - 1)
            t = t0 + (t1 - t0) * f
            e = min(f, 1 - f) * 2
            ztop = 1.95 + (z_top - 1.95) * ss(0.0, 0.55, e)
            z = 1.84 + (ztop - 1.84) * s
            x, y = G.se(math.radians(t), a, b, 2.2)
            row.append(Vector((x, y + cy, z)))
        rows.append(row)
    push_out_head(rows, hbvh, 0.06)
    pcs = [Piece(name, "L3_Wierzch", "silk", "collar_out", "UpperTorso", rows=rows, closed=False,
                 double={"thick": rim, "style": "collar_in", "slot": "silk", "density": 1.0},
                 inside=Vector((0, 0.0, 2.3)))]
    path = [rows[j][0] for j in range(1, len(rows))] + rows[-1][1:-1] + [rows[j][-1] for j in range(len(rows) - 1, 0, -1)]
    pcs.append(Piece(name + "_binding", "L3_Wierzch", "metal", "gold_plain", "UpperTorso",
                     rows=G.tube_rows(path, rim * 0.5 + 0.012, 4, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0.1, 2.2))))
    return pcs, rows


def ribbon_rows(cs, ns, widths, sx, hang_from=0.6, twist=7.0):
    rows, folds = [], []
    L = len(cs)
    for k in range(L):
        tg = (cs[min(k + 1, L - 1)] - cs[max(k - 1, 0)]).normalized()
        n = (ns[k] - tg * ns[k].dot(tg)).normalized()
        across = tg.cross(n).normalized() * sx
        w = widths[k]
        c = cs[k]
        hang = ss(hang_from, hang_from - 1.0, c.z)
        q = Matrix.Rotation(math.radians(twist * hang * math.sin(k * 1.3 + sx)), 3, tg)
        across, n = q @ across, q @ n
        rip = 0.014 * hang
        rows.append([c - across * (w / 2) - n * 0.005, c - across * (w / 4) + n * (0.008 + rip), c + n * 0.012,
                     c + across * (w / 4) + n * (0.008 + rip), c + across * (w / 2) - n * 0.005])
        folds.append([0.0, 0.6 * hang, -0.3 * hang, 0.6 * hang, 0.0])
    return rows, folds


def stole_end_trims(rows, side, wt, layer="L3_Wierzch"):
    pcs = []
    e = rows[0]
    fr = [[q + Vector((0, 0, -0.11)) for q in e], [q.copy() for q in e]]
    pcs.append(Piece("stole_fringe_" + side, layer, "thread", "fringe", wt, rows=fr, closed=False,
                     double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5},
                     inside=e[2] + Vector((0, 0.3, -0.05))))
    for m, q in enumerate((e[0], e[-1])):
        pcs.append(tassel(q + Vector((0, 0, -0.03)), f"stole_tassel_{side}_{m}", layer, wt, 0.17, 0.05))
    return pcs


def neck_points(bvh, sx, x0=0.62, depth=0.38):
    cs, ns = [], []
    for th in (-50, -25, 0, 25, 50, 72, 90):
        x = sx * x0 * math.cos(math.radians(th))
        y = 0.03 + depth * math.sin(math.radians(th))
        hit = bvh.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 6.0)
        z = hit[0].z if hit[0] is not None else 1.76
        n = hit[1].normalized() if hit[0] is not None else Z
        if n.z < 0:
            n = -n
        cs.append(Vector((x, y, z)) + n * 0.035)
        ns.append(n)
    return cs, ns


def stole_straight(under):
    """v1a/v2: the long dusk-blue stole round the back of the neck, over both shoulders and straight down the front
    to below the knees (-1.25), widening to the ends; sun medallions and crosses in gold, gold fringe, tassels."""
    bvh = grid_bvh(under)
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        front = []
        y_min = None
        for z in (1.50, 1.24, 0.92, 0.60, 0.30, 0.0, -0.30, -0.60, -0.90, -1.10, -1.25):
            x = sx * interp(z, [-1.2, 0.3, 1.5], [0.46, 0.44, 0.47])
            hit = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 6.0)
            y = hit[0].y if hit[0] is not None else -0.5
            n = hit[1].normalized() if hit[0] is not None else Vector((0, -1, 0))
            if z < 1.2:
                y = min(y, y_min) if y_min is not None else y
                y_min = y if y_min is None else min(y_min, y)
                n = (n * 0.4 + Vector((0, -1, 0))).normalized()
            hang = 0.02 * ss(0.3, -1.1, z)
            front.append((Vector((x, y - 0.035 - hang, z)), n))
        front = front[::-1]
        cs = [c for c, _ in front]
        ns = [n for _, n in front]
        c2, n2 = neck_points(bvh, sx, 0.56, 0.38)
        cs += c2
        ns += n2
        widths = [interp(c.z, [-1.2, 0.2, 1.4, 1.7], [0.36, 0.29, 0.26, 0.22]) for c in cs[:-7]] + [0.22] * 7
        rows, folds = ribbon_rows(cs, ns, widths, sx)
        wt = lambda p: w_skirt(p, 0.3, 0.5)  # noqa: E731
        pcs.append(Piece("stole_" + side, "L3_Wierzch", "velvet", "stole", wt, rows=rows, closed=False, fold=folds,
                         double={"thick": 0.03, "style": "lining", "slot": "silk", "density": 0.45},
                         inside=Vector((sx * 0.3, 0.2, 0.6))))
        pcs += stole_end_trims(rows, side, wt)
    return pcs


def stole_crossed(under):
    """v1b: the stole crossed over the chest (from each shoulder to the opposite hip), then hanging to the knees; the
    right band lies over the left where they cross."""
    bvh = grid_bvh(under)
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        lift = 0.0 if sx > 0 else 0.032
        front = []
        y_min = None
        for z in (1.50, 1.32, 1.14, 0.96, 0.78, 0.60, 0.42, 0.22, 0.0, -0.25, -0.50, -0.75, -0.95, -1.10):
            x = sx * interp(z, [-1.1, 0.0, 0.42, 0.78, 1.14, 1.5], [-0.50, -0.46, -0.40, -0.12, 0.26, 0.48])
            hit = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 6.0)
            y = hit[0].y if hit[0] is not None else -0.5
            n = hit[1].normalized() if hit[0] is not None else Vector((0, -1, 0))
            if z < 0.42:
                y = min(y, y_min) if y_min is not None else y
                y_min = y if y_min is None else min(y_min, y)
                n = (n * 0.4 + Vector((0, -1, 0))).normalized()
            else:
                y_min = y
            hang = 0.02 * ss(0.2, -1.0, z)
            lz = lift * ss(0.45, 0.65, z) * ss(1.35, 1.15, z)
            front.append((Vector((x, y - 0.035 - hang - lz, z)), n))
        front = front[::-1]
        cs = [c for c, _ in front]
        ns = [n for _, n in front]
        c2, n2 = neck_points(bvh, sx, 0.56, 0.38)
        cs += c2
        ns += n2
        widths = [interp(c.z, [-1.1, 0.0, 1.4, 1.7], [0.34, 0.27, 0.24, 0.22]) for c in cs[:-7]] + [0.22] * 7
        rows, folds = ribbon_rows(cs, ns, widths, sx, hang_from=0.4)
        wt = lambda p: w_skirt(p, 0.3, 0.5)  # noqa: E731
        pcs.append(Piece("stole_" + side, "L3_Wierzch", "velvet", "stole", wt, rows=rows, closed=False, fold=folds,
                         double={"thick": 0.03, "style": "lining", "slot": "silk", "density": 0.45},
                         inside=Vector((sx * 0.3, 0.2, 0.6))))
        pcs += stole_end_trims(rows, side, wt)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 cingulum, belt, censer


def belt_pt(t, out=0.0):
    zc = 0.15 + 0.10 * math.cos(math.radians(t))
    x, y = G.se(math.radians(t), 0.792 + out, 0.528 + out, 2.4)
    return Vector((x, y + 0.01, zc))


def cingulum_belt():
    pcs = []
    tw = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    # two wraps of a twisted cord at the natural waist
    for k, (z, da) in enumerate(((0.52, 0.0), (0.455, 0.012))):
        path = []
        for i in range(22):
            t = math.radians(90 + 360 * i / 22)
            x, y = G.se(t, 0.738 + da, 0.474 + da, 2.4)
            path.append(Vector((x, y, z + 0.008 * math.sin(3 * t))))
        pcs.append(Piece(f"cord_{k}", "L4_Pas", "thread", "cord", tw, rows=G.tube_rows(path, 0.032, 5), closed=True,
                         uvmode="norm", inside=Vector((0, 0, z)), share="cord"))
    # the knot at the right front hip and two cord ends with tassels over the right thigh
    tk = -128.0
    o = outward(tk)
    kx, ky = G.se(math.radians(tk), 0.758, 0.494, 2.4)
    Kc = Vector((kx, ky, 0.48)) + o * 0.035
    rows = G.lathe(Kc, o, [(0.05, -0.03), (0.085, 0.0), (0.09, 0.03), (0.07, 0.05), (0.03, 0.062)], 10, squash=0.8)
    pcs.append(Piece("cord_knot", "L4_Pas", "thread", "knot", "LowerTorso", rows=rows, closed=True,
                 caps=(Kc - o * 0.04, Kc + o * 0.066), uvmode="norm"))
    for m, (dt, z_end, sway) in enumerate(((4.0, -0.80, 0.02), (-7.0, -0.58, -0.03))):
        path = [Kc + o * 0.02 + Vector((0, 0, -0.05))]
        for z in (0.25, 0.0, -0.25, z_end + 0.25, z_end):
            path.append(on_skirt(tk + dt, z, 0.05) + Vector((sway * (0.48 - z), 0, 0)))
        path = path[::-1]
        wt = (lambda p: {"LowerTorso": 1 - 0.85 * ss(0.35, -0.2, p.z), "RightUpperLeg": 0.85 * ss(0.35, -0.2, p.z)})
        pcs.append(Piece(f"cord_end_{m}", "L4_Pas", "thread", "cord", wt,
                         rows=G.tube_rows(path, 0.024, 5, closed_path=False), closed=True, uvmode="norm",
                         caps=(path[0], path[-1]), share="cord"))
        pcs.append(tassel(path[0] + Vector((0, 0, -0.01)), f"cord_tassel_{m}", "L4_Pas", wt, 0.22, 0.062, 8))
    # the slanted leather hip belt (high on the left)
    C = 28
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        zc = 0.15 + 0.10 * math.cos(math.radians(t))
        for k, (dr, dz) in enumerate(((-0.016, -0.036), (0.0, -0.04), (0.0, 0.04), (-0.016, 0.036))):
            x, y = G.se(math.radians(t), 0.792 + dr, 0.528 + dr, 2.4)
            rows[k].append(Vector((x, y + 0.01, zc + dz)))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows, closed=True,
                     inside=Vector((0, 0, 0.15))))
    # the sun buckle (front right of centre)
    tb = -100.0
    c = belt_pt(tb, 0.022)
    pcs += sun_clasp(c, outward(tb), 0.085, "belt_buckle", "L4_Pas", "LowerTorso", rays=10)
    for k, t in enumerate((30, 80, 140, 210, 265)):
        c = belt_pt(t, 0.0)
        rows = G.lathe(c, outward(t), [(0.026, 0.0), (0.022, 0.012)], 6)
        pcs.append(Piece(f"stud_{k}", "L4_Pas", "metal", "brass", "LowerTorso", rows=rows, closed=True,
                         uvmode="norm", caps=(None, c + outward(t) * 0.022), share="studs"))
    pcs += censer()
    return pcs


CENSER_AT = None


def censer():
    """The censer on the left hip: a footed bowl, a pierced domed lid and a finial, three chains to a ring, one chain
    up to the belt. Skinned like the skirt at its centre (it moves with the hip and the thigh)."""
    global CENSER_AT
    tc = -24.0
    top = belt_pt(tc, 0.03) + Vector((0, 0, -0.04))
    base = on_skirt(tc, -0.66, 0.19)
    wt = w_fixed(w_trunk(base))
    prof = [(0.040, 0.0), (0.075, 0.012), (0.060, 0.035), (0.090, 0.055), (0.126, 0.10), (0.134, 0.135),
            (0.124, 0.142), (0.120, 0.15), (0.108, 0.20), (0.084, 0.245), (0.050, 0.275), (0.026, 0.29),
            (0.036, 0.305), (0.030, 0.33), (0.0, 0.35)]
    prof = [(r * 1.3, h * 1.3) for r, h in prof]
    rows = G.lathe(base, Z, prof[:-1], 12)
    pcs = [Piece("censer", "L4_Pas", "metal", "censer", wt, rows=rows, closed=True, uvmode="norm",
                 caps=(base - Z * 0.002, base + Z * 0.455))]
    ring_c = base + Z * 0.72
    for k in range(3):
        a = math.radians(90 + 120 * k)
        rim = base + Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.18))
        pcs += chain_tube(rim, ring_c, Vector((0, 0, 0)), f"chain_censer{k}", "L4_Pas", wt, 0.009, 6)
    path = [ring_c + Vector((math.cos(2 * math.pi * q / 8) * 0.035, math.sin(2 * math.pi * q / 8) * 0.035, 0.0))
            for q in range(8)]
    pcs.append(Piece("censer_ring", "L4_Pas", "metal", "chain", wt, rows=G.tube_rows(path, 0.011, 3), closed=True,
                     uvmode="norm", inside=ring_c, share="chain_censer"))
    pcs += chain_tube(ring_c + Z * 0.03, top, Vector((0, -0.01, 0)), "chain_censertop", "L4_Pas", wt, 0.011, 8)
    CENSER_AT = base + Z * 0.2
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 ornaments, halo


def pendant():
    """A sun medallion on the chest (in the robe's V) on a chain from the collar."""
    C = Vector((0, -0.535, 1.14))
    nrm = Vector((0, -1, 0.12)).normalized()
    pcs = sun_clasp(C, nrm, 0.17, "pendant", rays=12)
    pcs[0].style = "gold"
    pcs += [p for p in []]
    top = C + Vector((0, 0.01, 0.18))
    pcs.append(Piece("pendant_bail", "L5_Ozdoby", "metal", "gold_plain", "UpperTorso",
                     rows=G.tube_rows([top + Vector((0, math.sin(2 * math.pi * q / 8) * 0.03,
                                                         math.cos(2 * math.pi * q / 8) * 0.03)) for q in range(8)],
                                      0.01, 3), closed=True, uvmode="norm", inside=top, share="chain_pend"))
    for sx in (1, -1):
        pcs += chain_tube(Vector((sx * 0.40, -0.18, 1.86)), top + Vector((0, 0, 0.02)),
                          Vector((sx * 0.06, -0.12, -0.02)), f"chain_pend{'L' if sx > 0 else 'R'}", wire=0.012)
    return pcs


def bracelets_rings():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a gold bracelet over the alb's cuff, just under the bell sleeve (wrist 0.08)
        prof = [(-0.025, 0.200), (-0.015, 0.214), (0.045, 0.216), (0.055, 0.202)]
        ky, gx = 1.22, 1.18
        if v4():  # v4: tight over the fitted lace cuff (v3 hung 0.1 off the wrist like a loose hoop in the run)
            prof = [(-0.025, 0.176), (-0.015, 0.188), (0.045, 0.190), (0.055, 0.178)]
            ky, gx = 1.34, 1.165
        rows = [G.ring(Vector((sx * 0.96, -0.01, z)), a, a * ky, 2.2, 14) for z, a in prof]
        pcs.append(Piece("bracelet_" + side, "L5_Ozdoby", "metal", "gold", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((sx * 0.96, -0.01, 0.01))))
        pcs.append(gem(Vector((sx * gx, -0.02, 0.012)), Vector((sx, 0, 0)), 0.035, "bracelet_gem_" + side,
                       "L5_Ozdoby", side + "LowerArm"))
        pcs[-1].style = "crystal"
        z = -0.20 if sx > 0 else -0.26
        path = []
        for q in range(10):
            a = 2 * math.pi * q / 10
            px, py = G.se(a, 0.134, 0.222, 2.4)
            path.append(Vector((sx * 0.967 + px, -0.015 + py, z)))
        pcs.append(Piece("ring_" + side, "L5_Ozdoby", "metal", "gold_plain", side + "Hand",
                         rows=G.tube_rows(path, 0.016, 3), closed=True, uvmode="norm",
                         inside=Vector((sx * 0.967, -0.015, z)), share="rings"))
    return pcs


HALO_GLOW = []


def sun_plate(C, nrm, up, th0, th1, r_disc, r_out_fn, n_rays, name, layer="L5_Aureola", ray_w=0.55, solid=False):
    """A halo plate in the plane through C with normal nrm (towards the camera behind the figure) and `up`:
    th = angle from up (degrees, + to the figure's left). A dusk enamel plate (r_disc, both sides), behind it (head
    side) a gold star of rays r_out_fn(th, k), a gold ring on the enamel's edge, a gold boss with an amber stone.
    solid (v3): straight, broad-based rays only (no wavy flames: from the front they read as spiky hair), a shallow
    domed plate and a thick faceted rim (~0.09 stud, a bevelled hoop), so the side view is not a flat plate."""
    nrm = nrm.normalized()
    up = (up - nrm * up.dot(nrm)).normalized()
    side = up.cross(nrm).normalized()  # figure's left (+x) when nrm is +y
    if side.x < 0:
        side = -side
    full = (th1 - th0) >= 359.0

    def at(r, th, off=0.0):
        a = math.radians(th)
        return C + side * (r * math.sin(a)) + up * (r * math.cos(a)) + nrm * off

    pcs = []
    # enamel plate: rings / arcs from the centre out
    radii = [0.04, r_disc * 0.35, r_disc * 0.7, r_disc]
    dome = [0.07, 0.055, 0.03, 0.0] if solid else [0.0] * 4
    cnt = 32 if full else 25
    rows = []
    for r, dz in zip(radii, dome):
        if full:
            rows.append([at(r, th0 + 360.0 * i / cnt, dz) for i in range(cnt)])
        else:
            rows.append([at(r, th0 + (th1 - th0) * i / (cnt - 1)) for i in range(cnt)])
    pcs.append(Piece(name + "_plate", layer, "enamel", "enamel", "UpperTorso", rows=rows, closed=full,
                     caps=((C + nrm * dome[0], None) if full else (None, None)),
                     double={"thick": 0.045 if solid else 0.03, "style": "enamel", "slot": "enamel", "density": 0.5},
                     inside=C - nrm * 0.2))
    # gold rays: one star outline in the plane's local (x = side, z = up), behind the plate (head side)
    outl = []
    for k in range(n_rays):
        th = th0 + (th1 - th0) * (k + 0.5) / n_rays if not full else th0 + 360.0 * k / n_rays
        w = (th1 - th0) / n_rays * ray_w / 2 if not full else 360.0 / n_rays * ray_w / 2
        tip = r_out_fn(th, k)
        r0 = r_disc * 0.92
        if solid:  # a broad straight ray: full width at the root, still 45% wide at 60% of its length
            pts = [(th - w, r0), (th - w * 0.45, r0 + (tip - r0) * 0.6), (th, tip),
                   (th + w * 0.45, r0 + (tip - r0) * 0.6), (th + w, r0)]
        elif k % 2 == 0:  # a straight pointed ray
            pts = [(th - w, r0), (th - w * 0.25, r0 + (tip - r0) * 0.7), (th, tip), (th + w * 0.25, r0 + (tip - r0) * 0.7),
                   (th + w, r0)]
        else:  # a wavy (flame) ray
            pts = [(th - w * 0.8, r0), (th - w * 0.1, r0 + (tip - r0) * 0.35), (th - w * 0.55, r0 + (tip - r0) * 0.62),
                   (th + w * 0.15, tip), (th + w * 0.2, r0 + (tip - r0) * 0.55), (th + w * 0.75, r0 + (tip - r0) * 0.3),
                   (th + w * 0.8, r0)]
        for a, r in pts:
            outl.append((r * math.sin(math.radians(a)), r * math.cos(math.radians(a))))
        if not full and k < n_rays - 1:
            mid = th0 + (th1 - th0) * (k + 1) / n_rays
            outl.append((r_disc * 0.95 * math.sin(math.radians(mid)), r_disc * 0.95 * math.cos(math.radians(mid))))
    if not full:
        outl = [(r_disc * 0.95 * math.sin(math.radians(th0)), r_disc * 0.95 * math.cos(math.radians(th0)))] + outl
        outl += [(r_disc * 0.95 * math.sin(math.radians(th1)), r_disc * 0.95 * math.cos(math.radians(th1))), (0.0, 0.0)]
    # counter-clockwise in (x, z): our sweep runs from th0 (right of up when th0 < 0 ... ) -> check orientation
    area = sum(outl[i][0] * outl[(i + 1) % len(outl)][1] - outl[(i + 1) % len(outl)][0] * outl[i][1]
               for i in range(len(outl)))
    if area < 0:
        outl = outl[::-1]
    rot = Matrix((side, -nrm, up)).transposed()  # local x = side, local -y = nrm (front of the prism), z = up
    v, f = G.prism(outl, 0.06 if solid else 0.045, C - nrm * 0.035, rot)
    pcs.append(Piece(name + "_rays", layer, "halo_ray" if solid else "thread", "gold_ray", "UpperTorso", verts=v,
                     faces=f, inside=C - nrm * 0.035))
    # gold ring on the plate's rim (raised on the camera side); v3: a thick six-sided hoop (faceted = bevelled)
    if full:
        nr = 28 if solid else 32
        path = [at(r_disc, th0 + 360.0 * i / nr, 0.015 if solid else 0.01) for i in range(nr)]
        rr = G.tube_rows(path, 0.046 if solid else 0.034, 6 if solid else 4, True)
    else:
        path = [at(r_disc, th0 + (th1 - th0) * i / 26, 0.01) for i in range(27)]
        rr = G.tube_rows(path, 0.032, 5, False)
    pcs.append(Piece(name + "_ring", layer, "metal", "gold_plain", "UpperTorso", rows=rr, closed=True, uvmode="norm",
                     inside=C))
    # the boss: a gold dome (half for a half sun) with an amber stone
    bc = C + nrm * (0.06 if solid else 0.02)  # v3: on top of the domed plate
    prof = [(0.44 * r_disc, 0.0), (0.43 * r_disc, 0.03), (0.36 * r_disc, 0.07), (0.24 * r_disc, 0.10),
            (0.10 * r_disc, 0.115)]
    if full:
        rows = G.lathe(bc, nrm, prof, 16)
        pcs.append(Piece(name + "_boss", layer, "metal", "gold", "UpperTorso", rows=rows, closed=True,
                         uvmode="norm", caps=(None, bc + nrm * 0.118)))
        gc = bc + nrm * 0.10
    else:
        u_, v_ = side, up
        rows = []
        for r, d in prof:
            rows.append([bc + nrm * d + (u_ * math.sin(math.radians(a)) + v_ * math.cos(math.radians(a))) * r
                         for a in [-90 + 180 * i / 12 for i in range(13)]])
        pcs.append(Piece(name + "_boss", layer, "metal", "gold", "UpperTorso", rows=rows, closed=False,
                         uvmode="norm", inside=bc - nrm * 0.1))
        gc = bc + nrm * 0.08 + up * 0.08
    pcs.append(gem(gc, nrm, 0.11 * r_disc / 0.6, name + "_stone", layer, "UpperTorso"))
    pcs[-1].style = "crystal"
    HALO_GLOW.append((gc + nrm * 0.25, 7.0))
    return pcs


def halo_disc(collar_rows):
    """v1a/v2: a full sun (nimbus) behind the head, its plane leaning back 12 deg, on two gold struts from the
    collar's back. 24 rays: long straight ones and short ones in turn; none in the bottom 70 deg (struts there)."""
    C = Vector((0, 0.80, 2.44))
    lean = 0.27 if v3() else 0.21  # v3: 15 deg back (v2 12 deg)
    nrm = Vector((0, 1.0, lean))
    up = Vector((0, -lean, 1.0))
    r_disc = 0.72
    # v3: shorter rays (the long ones 0.38 past the rim instead of 0.50), broader at the root: a gold sun, not a
    # hedgehog
    lng, sht = (1.10, 0.94) if v3() else (1.22, 1.0)

    def r_out(th, k):
        a = abs(((th + 180) % 360) - 180)
        if a > 145:
            return r_disc * 0.9
        long_ = lng if k % 2 == 0 else sht
        return long_ * (1.0 - 0.18 * ss(90, 145, a))
    # v3: 16 broad rays instead of 24 thin ones (24 spikes round the head read as a hedgehog / spiky hair)
    pcs = sun_plate(C, nrm, up, -180.0, 180.0, r_disc, r_out, 16 if v3() else 24, "halo",
                    ray_w=0.86 if v3() else 0.7, solid=v3())
    back = max((q for q in collar_rows[-1]), key=lambda q: q.y)
    for sx in (1, -1):
        a = Vector((sx * 0.20, back.y - 0.02, back.z - 0.06))
        b = C + Vector((sx * 0.20, 0, 0)) + up.normalized() * (-r_disc * 0.62) - nrm.normalized() * 0.03
        mid, ax = (a + b) / 2, (b - a)
        L = ax.length
        ax.normalize()
        xx = X.copy()
        yy = ax.cross(xx).normalized()
        rot = Matrix((xx, yy, ax)).transposed()
        v, f = G.rounded_box(mid, (0.07, 0.05, L + 0.06), 0.012, rot=rot)
        pcs.append(Piece(f"halo_strut_{sx}", "L5_Aureola", "metal", "gold_plain", "UpperTorso", verts=v, faces=f,
                         inside=mid))
    return pcs


def halo_fan():
    """v1b: a half sun rising from the shoulders behind the neck (centre at the shoulder line), its plane upright
    0.66 behind the head: 17 rays over 176 deg, the long ones reaching the crown, short at the sides."""
    C = Vector((0, 0.67, 1.80))
    nrm = Vector((0, 1.0, 0.10))
    up = Vector((0, -0.1, 1.0))
    r_disc = 0.66

    def r_out(th, k):
        a = abs(th) / 88.0
        long_ = 1.22 if k % 2 == 0 else 0.98
        return r_disc + (long_ - r_disc) * (1.0 - 0.45 * a * a)
    return sun_plate(C, nrm, up, -88.0, 88.0, r_disc, r_out, 17, "fan", ray_w=0.62)


def clasps_morse(left, right, nl, nr):
    pcs = []
    pcs += sun_clasp(left, nl, 0.095, "clasp_L")
    pcs += sun_clasp(right, nr, 0.095, "clasp_R")
    pcs += chain_tube(left + Vector((0, -0.01, 0.0)), right + Vector((0, -0.01, 0.0)),
                      Vector((0, -0.05, -0.12)), "chain_morse", wire=0.014)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 shoes


def shoes():
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * (a.x + 0.01)
        rows = []
        for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.024, w + 0.022)
            row = [Vector((cx + q.x, q.y, q.z)) for q in sec]
            for q in row:  # the instep under the ankle wrap stays out of the boot's shaft (pushed out round it)
                dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                dd = math.hypot(dx, dy)
                rb = interp(q.z, [g + 0.2, a.z + 0.12, a.z + 0.135, a.z + 0.235], [0.215, 0.25, 0.28, 0.287]) + 0.016
                if q.z > g + 0.17 and dd < rb:
                    k = rb / max(dd, 1e-3)
                    q.x, q.y = sx * a.x + dx * k, a.y + 0.025 + dy * k
            rows.append(row)
        tip = Vector((cx, a.y + cialo_b.BOOT_TIP[0] - 0.024, g + cialo_b.BOOT_TIP[1] + 0.01))
        heel = Vector((cx, a.y + 0.275 + 0.024, g + 0.13))
        rows = rows[::-1]  # toe first? keep heel->toe order reversed so rows ascend toward the heel
        pcs.append(Piece("shoe_" + side, "L6_Buty", "leather", "shoe", w_foot(side), rows=rows[::-1], closed=True,
                         caps=(heel, tip), inside=Vector((cx, a.y - 0.1, g + 0.15))))
        # the ankle wrap over the boot's shaft and two straps with brass sun buttons
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.280), (a.z + 0.14, 0.302, 0.308),
                (a.z + 0.25, 0.308, 0.314), (a.z + 0.30, 0.270, 0.276)]
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("shoe_wrap_" + side, "L6_Buty", "leather", "shoe", w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, a.z + 0.1))))
        for k, z in enumerate((a.z + 0.03, a.z + 0.19)):
            r0 = 0.262 if k == 0 else 0.318
            rows = [G.ring(Vector((sc.x, sc.y, zz)), rr, rr + 0.006, 2.0, 12) for zz, rr in
                    ((z - 0.03, r0), (z - 0.026, r0 + 0.016), (z + 0.026, r0 + 0.016), (z + 0.03, r0))]
            pcs.append(Piece(f"shoe_strap_{side}_{k}", "L6_Buty", "leather", "strap", side + "LowerLeg" if k else
                             w_foot(side), rows=rows, closed=True, inside=Vector((sc.x, sc.y, z))))
            o = Vector((sx, -0.25, 0)).normalized()
            bc = Vector((sc.x, sc.y, z)) + o * (r0 + 0.012)
            rows = G.lathe(bc, o, [(0.042, 0.0), (0.036, 0.016), (0.02, 0.026)], 8)
            pcs.append(Piece(f"shoe_button_{side}_{k}", "L6_Buty", "metal", "gold", side + "LowerLeg" if k else
                             side + "Foot", rows=rows, closed=True, uvmode="norm", caps=(None, bc + o * 0.03),
                             share="studs"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(variant, body):
    HALO_GLOW.clear()
    hb = head_bvh(body)
    pcs = []
    pcs += alb()
    rb = robe()
    if variant == "v4":  # the sleeves' armpit out of the UpperTorso (v3: 14 points a side inside it in every pose)
        for p in rb:
            if p.name.startswith("sleeve_"):
                sd = p.name.split("_")[1]
                fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
                sx = 1.0 if sd == "Left" else -1.0
                print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
    if variant == "v4":  # hidden points: the alb / robe torso in the armpit overlap, the trousers at the run's knee
        al = {p.name: p for p in pcs}
        fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
        for p in (al["tunic_torso"], rb[0]):
            print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                               lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                               reach=0.08, tol=0.01))
        for sd, sx in (("Left", 1.0), ("Right", -1.0)):
            p = al["trousers_" + sd]
            fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
            print(f"  {p.name}: points moved", K.push_out_body(
                p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.06,
                tol=0.01))
    pcs += rb
    sb = cingulum_belt()
    pcs += sb
    pcs += shoes()
    pcs += bracelets_rings()
    pcs += pendant()
    belt_like = [p for p in sb if p.kind == "grid" and p.name in ("cord_0", "cord_1", "belt")]
    if variant in ("v1a", "v2", "v3", "v4"):
        col, crow = stand_collar(hb, z_top=2.24, flare_a=0.70, flare_b=0.60, lean=0.12, t0=-26.0, t1=206.0)
        pcs += col
        trunk = [p for p in rb + belt_like + col[:1] if p.kind == "grid" and not p.name.startswith(("robe_cuff",
                                                                                                    "sleeve"))]
        allg = [p for p in rb + col[:1] if p.kind == "grid" and not p.name.startswith("robe_cuff")]
        cp, crows = cope(allg, trunk)
        pcs += cp
        under = [p for p in rb + belt_like + cp[:1] if p.kind == "grid"]
        pcs += stole_straight(under)
        pcs += halo_disc(crow)
        top = crows[-1]
    else:
        mz = mozzetta()
        pcs += mz
        col, crow = stand_collar(hb, z_top=2.10, flare_a=0.62, flare_b=0.54, lean=0.10, t0=-26.0, t1=206.0)
        pcs += col
        under = [p for p in rb + belt_like + mz[:1] if p.kind == "grid"]
        pcs += stole_crossed(under)
        pcs += halo_fan()
        top = mz[0].rows[-2]
    lft, rgt = top[0], top[-1]
    nl = (Vector((lft.x, lft.y, 0)) * 0.4 + Vector((0, -1, 0))).normalized()
    nr = (Vector((rgt.x, rgt.y, 0)) * 0.4 + Vector((0, -1, 0))).normalized()
    pcs += clasps_morse(lft + nl * 0.03, rgt + nr * 0.03, nl, nr)
    return pcs


TITLES = {
    "v1a": "Kaplan Switu v1a - pelny nimb slonca za glowa, dluga kapa, stula prosto",
    "v1b": "Kaplan Switu v1b - polslonce wschodzace z barkow, krotki mantolet, stula skrzyzowana",
    "v2": "Kaplan Switu v2 - nimb slonca, dluga kapa, stula prosto (poprawki po v1a)",
    "v3": "Kaplan Switu v3 - jasne slonce aureoli, sylwetka A, haft rekawow, bez wypalonej bieli",
    "v4": "Kaplan Switu v4 - zaokraglony bark, pacha rekawa bez przebic, miekkie poly w biegu, podszewka z jedwabiu",
}

LAYER_NAMES = {"L1_Alba": "alba (len)", "L2_Szata": "szata wierzchnia (len, podszewka jedwab)",
               "L3_Wierzch": "kapa / mantolet + kolnierz + stula (jedwab, aksamit)",
               "L4_Pas": "cingulum (sznur) + pas (skora) + kadzielnica (mosiadz)",
               "L5_Ozdoby": "wisior, zapinki, bransolety, pierscienie (zloto, bursztyn)",
               "L5_Aureola": "aureola-slonce (zloto, emalia, bursztyn)", "L6_Buty": "sandaly (skora, mosiadz)"}


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    if variant == "v4":  # the halo's enamel: matte (v3 0.28 read as plastic in the Roblox-maps render)
        K.SLOT_PROPS["enamel"] = (0.65, 0.0, 0.0, 0.0)
    K.CFG.update({"bg": WHITE, "glow": list(HALO_GLOW), "shadow_prefixes": ("chain_", "clasp_", "pendant"),
                  "shadow_rims": (), "receivers": ("L1_Alba", "L2_Szata", "L3_Wierzch"),
                  "title_roblox": f"Kaplan Switu {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez "
                                  "sheen, bez swiatla aureoli"})
    if CENSER_AT is not None:
        pass
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine" if variant in ("v3", "v4") else "shelf")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    if variant in ("v3", "v4"):  # embroidery light can push a channel past 1: the cloth's soft knee
        mx = albedo.max(axis=2, keepdims=True)
        albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"ks_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"ks_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"ks_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"ks_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
    result_clip = K.check_clipping(body, objs) if check else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    soft = np.zeros_like(shade, dtype=bool)
    for p in pcs:  # the white linen deep in the V and the lace under the robe: a lighter AO (or it reads grey)
        if p.slot in ("linen", "silk") and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
    if variant in ("v3", "v4"):  # softer AO on the linen: no blotchy grey/white patches that read as glare
        shade = np.where(soft, 0.72 + 0.28 * np.clip(K.blur(aoa, 2.0), 0, 1) ** 0.8, shade)
    else:
        shade = np.where(soft, 0.64 + 0.36 * np.clip(aoa, 0, 1) ** 0.8, shade)
    if variant == "v4":  # the ivory silk linings: light AO only (v3's full AO inside the skirts read as a grey hole)
        ab = np.clip(K.blur(aoa, 3.0), 0, 1)
        for p in pcs:
            if p.double and p.double.get("style") == "lining_silk" and p.rect_in is not None:
                x, y, w, h = [int(v) for v in p.rect_in]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.84 + 0.16 * ab[sl]
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"ks_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_kaplan_switu.glb")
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
              "atlas_use": round(used / float(ATLAS * ATLAS), 3),
              "widths": K.silhouette_widths(objs), "widths_trunk": trunk_widths(objs)}
    if os.path.exists(empath):
        os.remove(empath)
    if check:
        result["clip"] = sum(result_clip.values())
        result["clip_by_pose"] = {pose: sum(v for k, v in result_clip.items() if k[0] == pose)
                                  for pose in ("rest", "walk", "run")}
        result["clip_groups"] = clip_groups(result_clip)
        print(f"[{variant}] clipping by group", result["clip_groups"])
        result["clip_pieces"] = {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in
                                 sorted(result_clip.items(), key=lambda kv: -kv[1])}
    if render:
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def clip_groups(report):
    """v4: the clipping count split per pose into groups: the sleeve into the torso (the critic's v3 finding), the
    sleeve into its own arm, the garment torsos into the arms (armpit, under the sleeve), legs, the rest."""
    def group(piece, part):
        if piece.startswith("sleeve"):
            return "rekaw>tulow" if part in ("UpperTorso", "LowerTorso") else "rekaw>reka"
        if piece in ("robe_torso", "tunic_torso"):
            return "tulow_stroju>ramie" if "Arm" in part else "tulow_stroju>tulow"
        if "Leg" in part or "Foot" in part or piece.startswith(("trousers", "robe_skirt", "alb_skirt", "cope")):
            return "nogi_poly"
        return "inne"
    out = {}
    for (pose, piece, part), n in report.items():
        g = out.setdefault(pose, {})
        key = group(piece, part)
        g[key] = g.get(key, 0) + n
    return out


def trunk_widths(objs):
    """v3: the front silhouette without the arms (vertices mostly skinned to an arm or a hand are skipped): barki
    1.30-1.75, talia 0.40-0.60, dol below -1.6 (studs)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bands = {"barki": (1.30, 1.75), "talia": (0.40, 0.60), "dol": (-2.2, -1.6)}
    wmax = {k: 0.0 for k in bands}
    for ob in objs:
        arm_groups = {g.index for g in ob.vertex_groups if "Arm" in g.name or "Hand" in g.name}
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        src = ob.data.vertices
        for v in me.vertices:
            w_arm_ = sum(g.weight for g in src[v.index].groups if g.group in arm_groups) if v.index < len(src) else 0
            if w_arm_ > 0.5:
                continue
            q = ev.matrix_world @ v.co
            for k, (z0, z1) in bands.items():
                if z0 <= q.z <= z1:
                    wmax[k] = max(wmax[k], abs(q.x))
        ev.to_mesh_clear()
    return {k: round(2 * v, 3) for k, v in wmax.items()}


def measurements(variant, r):
    def count(prefixes):
        return sum(1 for n in r["pieces"] if n.startswith(prefixes))
    return {
        "rzecz": "postac.kaplan_switu", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 12000, "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"len (alba, szata)": WHITE, "jedwab (kapa/mantolet, podszewki)": IVORY,
                      "aksamit (stula, mankiety) - jedyny chlodny ton": DUSK, "zloto/mosiadz (aureola, kadzielnica, "
                      "zapinki, bransolety)": GOLD_M, "skora (pas, sandaly)": LEATHER, "sznur (cingulum, fredzle)": CORD,
                      "emalia + bursztyn (aureola, kamienie)": AMBER},
        "akcesoria": {"aureola-slonce": 1, "stula z fredzlami i chwostami": 1, "kadzielnica na lancuchach": 1,
                      "wisior-slonce na lancuszku": 1, "zapinki-slonca (morse) z lancuszkiem": 2,
                      "bransolety z bursztynem": 2, "pierscienie": 2, "cingulum: wezel + 2 chwosty": 1,
                      "sprzaczka-slonce + cwieki": 6, "guziki-slonca sandalow": 4},
        "elementy_lancuchow": count(("chain_",)),
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: tylko kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        "szerokosci_bez_rak_studs": r.get("widths_trunk"),
        "materialy_na_warstwe": 1,
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk (klatka chodu cialo_b) i run (bieg: udo +-46, kolano 62)",
                      "rest": r.get("clip_by_pose", {}).get("rest"), "walk": r.get("clip_by_pose", {}).get("walk"),
                      "run": r.get("clip_by_pose", {}).get("run"), "grupy": r.get("clip_groups", {}),
                      "elementy": r.get("clip_pieces", {})},
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v4")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v1a", "v1b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render=not args.no_render, fast=args.fast)
        print(v, {k: r[k] for k in r if k not in ("pieces", "clip_pieces")})
        with open(os.path.join(args.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
