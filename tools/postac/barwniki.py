"""Dye maps of the body B outfits (postac R11, 2026-12-23): one new colour map per outfit, nothing else to upload.

Roblox tints a SurfaceAppearance by a multiplier (`Color`), and with AlphaMode.TintMask only where the colour map's
alpha is opaque (creator-docs art/modeling/surface-appearance.md, "Tint mask"). A dye map is therefore the outfit's own
atlas with two changes: the main cloth is bleached (its shade, folds and wear kept, its hue taken out, its mean light
always LEVEL so one dye colour looks alike on every outfit), and alpha = where that cloth is. Skin, metal, leather,
embroidery and the other cloths keep their texels and alpha near 0, so no dye touches them. The outfit's normal, metalness and
roughness maps stay the ones already in the place (tools/studio/import_dyes.luau joins them).

The mask: some outfits have theirs (<v>_maska.png, painted by their scripts; `mask` = its channel). For the others it is taken from
the atlas: inside the UVs of the cloth's layers (`layers`), the texels whose hue is the cloth's (`seed`, moved to the
median of what it finds), whatever their shade.

    python -I tools/postac/barwniki.py maps  --src DIR --out DIR [--only a,b] [--peek FILE.png]
    python -I tools/postac/barwniki.py pack  --maps DIR --out DIR [--only a,b --name dyes_r12]
        <name>_1.fbx, _2 ...: five cards a file, one card per outfit, dye_<id>
    python -I tools/postac/barwniki.py board --src DIR --maps DIR --body FILE.glb --shots DIR --out FILE.png
        --set outfit:dye,dye;... [--yaws -28,152] [--wrap N] [--pairs dye+dye,...]   (dye without its dye_)
`--src` holds <id>.glb, <id>_atlas.png, <id>_normal.png, <id>_mr.png and, for `mask`, <id>_maska.png.
"""

import argparse
import math
import os
import re

import bpy  # noqa: I001 (first: bpy as a module brings mathutils)
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1024
LEVEL = 0.50  # the bleached cloth's mean (linear): folds and worn edges have room above it (Data/OutfitDyes.LEVEL)
TOP = 0.69  # the brightest texel of the bleached cloth (linear; 85 % on the screen): a pale dye never burns out
FOLD = 1.22  # a fold's shade to this power: a fold is 15-20 % deeper than painted, or a pale dye lies flat
RIM, RIM_PX = 0.34, 3.0  # the cloth beside embroidery, trims and metal is darker: they stand out on a dye of their hue
DEPTH = 1.5  # a dye over the bleached cloth: 1 / LEVEL would give its swatch in full, less leaves it dyed cloth
SOFT = 0.12  # how much of the dye's purity the cloth takes away
HEM, DUST = 0.40, "#83765F"  # the dye left in a dusty hem and the dust's colour (`dust`)
EDGE = 0.05  # bare dust only on this much of the cloth, at its very edge
HUE = 0.30  # how much of the cloth's own hue changes (dirt, faded edges) stays under the dye
ALPHA_MIN = 2  # never 0: tools and uploads drop the colour of fully transparent texels (1 % of a tint is not seen)

# A second cloth of the outfit in the same dye, `parts`: its layers, its hue in the atlas (`seed`, `near`), its mean light
# next to the main cloth's (`level`, linear) and how much of the dye it takes (`hold`; the rest stays its own colour).
# own: atlas boxes of a painted mask that are a second cloth (the hose), with their level.
# dust: the atlas box of the dusty hem and the row its cloth begins at: the dye fades to HEM of itself, bare dust is
#   only the last EDGE of the cloth.
# calm: how much of the contrast of stains and blotches is kept (a pale dye shows them more than the dark cloth did);
#   over 1 it deepens the folds of a cloth painted nearly flat.
# outline: atlas box of an emblem, the hue of the thread round it and how light it stays; where it has no thread the cloth
#   beside it gets that shade, so its whole edge reads on a pale dye.
# pleats: atlas boxes of a skirt painted flat: soft vertical folds, deeper towards its hem (the box's lower edge), are
#   added to the dyed cloth only; without them a dark dye leaves it a plain slab.
# fold: FOLD of an outfit whose folds are painted nearly black already.
# name: the board's label where the outfit has no cosmetic.outfit_b_<id> text.
# skip: atlas boxes (x0, y0, x1, y1) of embroidery in the cloth's own hue. seed: the cloth's hue in the atlas; near: how far from it (chromaticity) a texel still is the cloth
OUTFITS = {
    "straznik_bramy": {"seed": "#3C5F70", "layers": ["Przeszywanica", "Koszula"]},
    "astrolog": {"seed": "#263C74", "layers": ["L2_Szata", "L3_Wierzch"]},
    "kaplan_switu": {"seed": "#C8C0AC", "layers": ["L2_Szata", "L3_Wierzch"], "near": 0.05},
    "straznik_lasu": {"seed": "#2C4A38", "layers": ["Kaftan", "Peleryna"], "near": 0.12},
    "rycerz_zmierzchu": {"seed": "#18244C", "layers": ["L2_Tabard", "L5_Peleryna"]},
    "mag_szronu": {"seed": "#3E2850", "layers": ["L2_Szata", "L3_Plaszcz"]},
    "zakon_lampy": {"seed": "#6A6850", "layers": ["L3_Komza", "L1_Przeszywanica"], "near": 0.05},
    "lowca_nocy": {"seed": "#2A3248", "layers": ["Peleryna"], "skip": [(0, 992, 462, 1024)],
                   "parts": [{"layer": "Kaftan", "seed": "#3C2C4A", "near": 0.1, "level": 0.5}],
                   "calm": 0.5, "outline": ((180, 790, 265, 870), "#9A4A3C", 0.7)},
    "najemnik_polnocy": {"seed": "#7A3024", "layers": ["L1_Spodnia", "L3_Plaszcz"], "skip": [(205, 215, 475, 545)]},
    "popielny_arcymag": {"seed": "#484240", "layers": ["L2_Szata", "L3_Plaszcz"], "near": 0.05},
    "wyrocznia": {"seed": "#1E5C5C", "layers": ["L2_Szata", "L3_Szal"]},
    "wydmowy_biegacz": {"seed": "#B07C34", "layers": ["Zawoj", "Szarfy"], "near": 0.06,
                        "parts": [{"layer": "Kaftan", "seed": "#C8B084", "near": 0.07, "level": 1.0}],
                        "fold": 1.6, "calm": 1.4, "pleats": [(0, 64, 222, 146), (0, 190, 222, 272)]},
    "zelazny_lord": {"seed": "#641824", "layers": ["L2_Szata", "L5_Peleryna"], "near": 0.16, "fold": 0.62},
    "uczen_akademii": {"seed": "#601C34", "layers": ["L2_Szata", "L3_Plaszcz"]},
    "tropiciel": {"seed": "#4C5830", "layers": ["Kaftan", "Peleryna"], "near": 0.07},
    "pielgrzym": {"seed": "#54422E", "layers": ["L2_Habit", "L6_Kaptur"], "near": 0.05},
    "mieszczanin": {"mask": 0},
    "szlachcic": {"mask": 0, "own": [([(620, 420, 985, 482), (337, 786, 555, 940)], 0.36)]},
    "wedrowiec": {"mask": 0, "dust": (368, 455, 812, 568, 340)},
    "zimowe_swieto": {"mask": 0},  # the wrap only: with the quilted coat under it in the same dye they were one mass
    # new outfits go to the end: the package files before them stay the same
    "baza_wojownik": {"name": "Rekrut Straży", "seed": "#70302A", "layers": ["L5_Peleryna"], "near": 0.12},
    "baza_mag": {"name": "Adept", "seed": "#481D20", "layers": ["L2_Szata", "L3_Kolnierz"], "near": 0.12},
    "baza_kaplan": {"name": "Nowicjusz", "seed": "#C0B498", "layers": ["L2_Szata"], "near": 0.1},
    "baza_lowca": {"name": "Gajowy", "seed": "#3A5030", "layers": ["Peleryna", "Spodnie"], "near": 0.055},
    "pan_choragwi": {"name": "Pan Chorągwi", "mask": 0},
    "pogromca": {"name": "Pogromca", "mask": 0},
    "straz_switu": {"name": "Straż Świtu", "seed": "#BFB49F", "layers": ["L2_Tunika"], "near": 0.05, "skip": [(0, 800, 70, 1024)]},
    # the sash (own) a shade darker than the shirt, or the two are one plain in any dye
    "wilcza_skora": {"name": "Wilcza Skóra", "mask": 0,
                     "own": [([(0, 785, 466, 830), (724, 345, 766, 458), (952, 400, 1018, 450), (960, 685, 978, 706),
                               (862, 920, 900, 1002)], 0.55)]},
    "czarnoksieznik": {"name": "Czarnoksiężnik", "mask": 0, "calm": 0.55},
    "gwiezdny_mag": {"name": "Gwiezdny Mag", "mask": 0, "calm": 0.35, "fold": 0.8},
    "druid_jesieni": {"name": "Druid Jesieni", "mask": 0, "calm": 0.55},
    "cien": {"name": "Cień", "mask": 0},
    "hrabia": {"name": "Hrabia", "mask": 0, "calm": 0.55},
    "wladca_nocy": {"name": "Władca Nocy", "mask": 0, "calm": 0.7},
    "wedrowiec_zmierzchu": {"name": "Wędrowiec Zmierzchu", "mask": 0, "calm": 0.7},
    "gwiezdna_suknia": {"name": "Gwiezdna Suknia", "mask": 0, "calm": 0.7},
    # K02 (2026-12-26), the women's outfits. The Shield-Maiden's and the Townswoman's second cloth (channel 1) keeps its colour
    "zelazna_pani": {"name": "Żelazna Pani", "mask": 0, "calm": 0.7},
    "tarczowniczka": {"name": "Tarczowniczka Północy", "mask": 0, "calm": 0.7},
    "wiedzma_ksiezyca": {"name": "Wiedźma Księżyca", "mask": 0, "calm": 0.55},
    "strazniczka_plomienia": {"name": "Strażniczka Płomienia", "mask": 0, "calm": 0.7},
    "lowczyni_jelenia": {"name": "Łowczyni Jelenia", "mask": 0, "calm": 0.7},
    "mieszczka": {"name": "Mieszczka", "mask": 0, "calm": 0.7},
    "dama_dworu": {"name": "Dama Dworu", "mask": 0, "calm": 0.7},
    "pani_nocy": {"name": "Pani Nocy", "mask": 0, "calm": 0.7},
}
ORDER = list(OUTFITS)


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_lin(h):
    h = h.lstrip("#")
    return lin(np.array([int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]))


def lum(c):
    return c @ np.array([0.2126, 0.7152, 0.0722])


def image(path, mode="RGB", size=SIZE):
    im = Image.open(path).convert(mode)
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float64) / 255


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    return {o.name: o for o in bpy.data.objects if o.type == "MESH"}


def uv_area(objs, names, grow=7):
    im = Image.new("L", (SIZE, SIZE))
    d = ImageDraw.Draw(im)
    for n in names:
        me = objs[n].data
        uv = me.uv_layers.active.data
        for p in me.polygons:
            d.polygon([(uv[k].uv.x * SIZE, (1 - uv[k].uv.y) * SIZE) for k in p.loop_indices], fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(grow))) > 0


def chroma(c):
    return (c + 0.004) / (c.sum(-1, keepdims=True) + 0.012)


def blur(m, r):
    im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float64) / 255


def by_hue(c, area, whole, metal, seed, near):
    """The cloth in `area`: the texels whose hue is the cloth's, `seed` moved to the median of what it finds in `whole`."""
    ch, seed = chroma(c), chroma(hex_lin(seed))
    for _ in range(3):
        hit = whole & (np.linalg.norm(ch - seed, axis=-1) < min(near, 0.12)) & (lum(c) > 0.012)
        seed = np.median(ch[hit], axis=0)
    # a deep fold is a darker, purer hue of the same cloth: past the cloth's own saturation only a little distance,
    # and the darkest texels (little hue left to read) get twice the reach
    off, axis = ch - seed, seed - 1 / 3
    grey = np.linalg.norm(axis)
    along = off @ (axis / grey)
    side = np.linalg.norm(off - along[..., None] * axis / grey, axis=-1)
    along = np.where(along > 0, along * 0.35, along) if grey > 0.08 else along
    d = np.hypot(along, side) / (1 + np.clip((0.02 - lum(c)) / 0.015, 0, 1))
    # a narrow edge: a texel half in the mask is half bleached, grey under any dye
    m = np.clip((near * 1.1 - d) / (near * 0.2), 0, 1) * area * np.clip(1 - metal * 2, 0, 1)
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
    m = np.asarray(im).astype(np.float64) / 255
    mean = lum(c)[m > 0.6].mean() if (m > 0.6).any() else 1
    if mean < 0.1:
        # the texels round a thin gold thread are half thread, half dark cloth: left out, they would be a dark halo of
        # the old colour under a pale dye
        near_by = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
        half = np.clip((3.4 - lum(c) / mean) / 0.6, 0, 1) * np.clip((near * 3 - d) / near, 0, 1)
        m = np.maximum(m, np.asarray(near_by) / 255.0 * half * area)
    return m


def cloths(oid, src, c):
    """The dyed cloths as (mask, level, hold), one per layer: a cape and a coat of one hue may be painted in other
    shades, and each is bleached by its own mean."""
    cfg = OUTFITS[oid]
    objs = load(os.path.join(src, f"{oid}.glb"))
    mr = os.path.join(src, f"{oid}_mr.png")
    metal = image(mr)[..., 2] if os.path.exists(mr) else np.zeros((SIZE, SIZE))
    out = []
    if "mask" in cfg:
        # specks of dust and wear are half in a painted mask: bleached but hardly tinted they would turn grey, so they
        # count as cloth (their light stays)
        m = np.clip((image(os.path.join(src, f"{oid}_maska.png"))[..., cfg["mask"]] - 0.12) / 0.3, 0, 1)
        for boxes, level in cfg.get("own", ()):
            part = np.zeros_like(m)
            for x0, y0, x1, y1 in boxes:
                part[y0:y1, x0:x1] = m[y0:y1, x0:x1]
                m[y0:y1, x0:x1] = 0
            out.append((part, level, 1.0))
        out.insert(0, (m, 1.0, 1.0))
    else:
        taken = np.zeros((SIZE, SIZE), bool)
        whole = uv_area(objs, cfg["layers"])
        for layer in cfg["layers"]:
            area = uv_area(objs, [layer]) & ~taken
            taken |= area
            for x0, y0, x1, y1 in cfg.get("skip", ()):
                area[y0:y1, x0:x1] = False
            out.append((by_hue(c, area, whole, metal, cfg["seed"], cfg.get("near", 0.08)), 1.0, 1.0))
    for p in cfg.get("parts", ()):
        area = uv_area(objs, [p["layer"]])
        out.append((by_hue(c, area, area, metal, p["seed"], p["near"]), p["level"], p.get("hold", 1.0)))
    names = [n for n in objs if not n.startswith(("Body_", "Icosphere"))]
    return [k for k in out if (k[0] > 0.6).sum() > 400], uv_area(objs, names, 1)


def calmed(y, m, keep):
    """The shade `y` with the stains (blots of 4-45 texels) at `keep` of their contrast; weave, folds' lines, seams and
    the broad shade stay."""
    k = np.clip(m, 0, 1)

    def soft(v, r):
        def g(a):  # a box blur twice each way, in floats: 8 bits would band
            for axis in (0, 1, 0, 1):
                a = np.moveaxis(a, axis, 0)
                total = np.pad(a, ((r + 1, r), (0, 0)), "edge").cumsum(0)
                a = np.moveaxis((total[2 * r + 1 :] - total[: -2 * r - 1]) / (2 * r + 1), 0, axis)
            return a

        return g(v * k) / np.maximum(g(k), 1e-3)

    v = np.log(np.maximum(y, 0.02))
    fine, broad = soft(v, 2), soft(v, 45)
    return np.exp(v - (1 - keep) * (fine - broad))


def bleach(c, m, level, fold=FOLD, calm=1.0):
    """The cloth without its hue: its shade over its mean, with HUE of its own hue changes, at LEVEL * level."""
    w = m > 0.6
    mean = np.average(c[w], axis=0, weights=m[w])
    y = lum(c) / lum(mean)
    if calm != 1:
        y = calmed(y, m, calm)
    y = np.where(y < 1, np.maximum(y, 0) ** fold, y)
    y = y / np.average(y[w], weights=m[w])
    tone = (c + 0.01) / (mean + 0.01)
    tone = np.clip(tone / np.maximum(lum(tone)[..., None], 1e-3), 0.6, 1.6)
    out = y[..., None] * (1 + HUE * (tone - 1)) * LEVEL
    # a soft shoulder up to TOP: a worn edge stays an edge, not a white patch
    knee = LEVEL * 1.12
    return np.where(out > knee, knee + (TOP - knee) * (1 - np.exp(-(out - knee) / (TOP - knee))), out) * level


def pleated(boxes):
    """The light of the pleats: every fold a dark line with a lit edge beside it, each of its own width and depth."""
    out, rng = np.ones((SIZE, SIZE)), np.random.default_rng(7)
    for x0, y0, x1, y1 in boxes:
        x, w = np.arange(x0, x1), x1 - x0
        n = max(3, round(w / 30))
        down = np.linspace(0, 1, y1 - y0)[:, None] ** 0.7
        for k in range(n):
            at = x0 + w * (k + 0.5 + rng.uniform(-0.22, 0.22)) / n
            wide, deep = rng.uniform(4.5, 8), rng.uniform(0.45, 0.65)
            lean = at + (np.linspace(-1, 1, y1 - y0)[:, None]) * rng.uniform(-3, 3)
            line = np.exp(-(((x - lean) / wide) ** 2)) * deep
            lit = np.exp(-(((x - lean - 2.4 * wide) / (1.3 * wide)) ** 2)) * deep * 1.1
            out[y0:y1, x0:x1] *= 1 + down * (lit - line)
        out[y0:y1, x0:x1] *= 1 - 0.18 * down  # room for the lit edges under TOP
    return out


def dusty(c, dyed, m, oid, src):
    """(texels, mask, share of the tint) of a coat whose hem is full of dust: the dye gives way to dust until HEM of it
    is left, and bare dust is only the last EDGE of the cloth. The dust loses the coat's old hue."""
    x0, y0, x1, y1, top = OUTFITS[oid]["dust"]
    raw = image(os.path.join(src, f"{oid}_maska.png"))[..., 0]
    solid = Image.fromarray(((raw < 0.08) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    hole = np.asarray(solid.filter(ImageFilter.MinFilter(15)).filter(ImageFilter.MaxFilter(11))) / 255.0  # patches and trims, not dark specks
    rows = np.arange(SIZE)[:, None]
    down = np.clip((rows - y0) / (y1 - y0), 0, 1)
    q = np.clip(1.15 * down + 0.5 * (blur(np.where(hole > 0, 0.4, 1 - raw), 7) - 0.4) * np.sin(math.pi * down), 0, 1)
    q = q * q * (3 - 2 * q) * (1 - HEM)
    edge = np.clip((rows - (y1 - 2 * EDGE * (y1 - top))) / (2 * EDGE * (y1 - top)), 0, 1)
    q = q + (1 - q) * edge * edge * (3 - 2 * edge)
    box = np.zeros((SIZE, SIZE))
    box[y0:y1, x0:x1] = 1
    q, on = q * box, np.where(box > 0, np.maximum(m, (1 - hole) * (raw > 0.02)), m)
    w = (box > 0) & (on > 0.6)
    y = lum(c) / np.average(lum(c)[w])
    dust = hex_lin(DUST) * np.clip(y, 0.3, 1.7)[..., None]
    out = dyed * (1 - q[..., None]) + dust * q[..., None]
    # one texel holds both the dust and the dyed cloth: it goes to the dust's hue early, or the dust reads cold and grey
    warm, y = np.clip(q * 1.5, 0, 1)[..., None], lum(out)[..., None]
    out = out * (1 - warm) + y * dust / np.maximum(lum(dust)[..., None], 1e-6) * warm
    # the tint multiplies the whole texel: its share is the dyed cloth's part of the light, so the dust is not tinted
    return out, on, lum(dyed) * (1 - q) / np.maximum(lum(out), 1e-6)


def dye_map(oid, src):
    c = lin(image(os.path.join(src, f"{oid}_atlas.png")))
    cfg = OUTFITS[oid]
    found, used = cloths(oid, src, c)
    if "outline" in cfg:
        (x0, y0, x1, y1), thread, light = cfg["outline"]
        part = c[y0:y1, x0:x1]
        near = np.linalg.norm(chroma(part) - chroma(hex_lin(thread)), axis=-1)
        part *= (1 - (1 - light ** 2.2) * np.clip((0.2 - near) / 0.08, 0, 1))[..., None]
    out, total, alpha = c.copy(), np.zeros((SIZE, SIZE)), np.zeros((SIZE, SIZE))
    for m, level, hold in found:
        dyed, part = bleach(c, m, level, cfg.get("fold", FOLD), cfg.get("calm", 1.0)), np.full((SIZE, SIZE), hold)
        if "pleats" in cfg:
            dyed = np.minimum(dyed * pleated(cfg["pleats"])[..., None], TOP)
        if "dust" in cfg:
            dyed, m, part = dusty(c, dyed, m, oid, src)
        if "outline" in cfg:
            (x0, y0, x1, y1), _, light = cfg["outline"]
            around = np.zeros((SIZE, SIZE))
            around[y0:y1, x0:x1] = np.clip(blur(1 - m, 1.2)[y0:y1, x0:x1] * 3, 0, 1)
            dyed = dyed * (1 - (1 - light**2.2) * around)[..., None]
        beside = blur(np.where(used, 1 - m, 0), RIM_PX)
        dyed = dyed * (1 - RIM * np.clip(beside * 2, 0, 1))[..., None]
        # half-covered texels (a seam, a soft edge): the tint reaches them by m, their light comes from both
        out = out * (1 - m[..., None]) + dyed * m[..., None]
        total, alpha = np.maximum(total, m), np.maximum(alpha, m * part)
    a = np.maximum(np.round(alpha * 255), ALPHA_MIN)
    w = found[0][0] > 0.6
    cloth = srgb(np.average(c[w], axis=0, weights=found[0][0][w]))
    text = "#" + "".join(f"{int(round(v * 255)):02X}" for v in cloth)
    share = float(total[used].mean())
    return np.dstack([np.round(srgb(out) * 255), a]).astype(np.uint8), share, text


def cmd_maps(a):
    os.makedirs(a.out, exist_ok=True)
    peeks = []
    for oid in a.only or ORDER:
        im, share, cloth = dye_map(oid, a.src)
        Image.fromarray(im, "RGBA").save(os.path.join(a.out, f"dye_{oid}.png"), optimize=True)
        print(f"{oid}: cloth {share * 100:.1f} % of its texture, mean {cloth}")
        peeks.append((oid, im))
    if a.peek:
        s = 400
        sheet = Image.new("RGB", (s * 5, (s + 14) * ((len(peeks) + 4) // 5)))
        for i, (oid, im) in enumerate(peeks):
            x, y = (i % 5) * s, (i // 5) * (s + 14)
            m = im[..., 3:4] / 255.0
            tint = np.array([200, 40, 200])
            v = im[..., :3] * (1 - m) + im[..., :3] * m * tint / 255
            sheet.paste(Image.fromarray(v.astype(np.uint8)).resize((s, s)), (x, y + 14))
            ImageDraw.Draw(sheet).text((x, y), oid, fill="white")
        sheet.save(a.peek)


# ---------------------------------------------------------------------------------------------------------------
# the package: Import 3D uploads the textures inside an FBX, so a card (one quad) per outfit carries its map, named
# dye_<id>; no picture is uploaded or typed in by hand

PER_FILE = 5


def card(oid, png, k):
    me = bpy.data.meshes.new(f"dye_{oid}")
    x = k * 1.2
    me.from_pydata([(x, 0, 0), (x + 1, 0, 0), (x + 1, 0, 1), (x, 0, 1)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    mat = bpy.data.materials.new(f"mat_dye_{oid}")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png)
    # the alpha is a tint mask, not see-through: only the colour goes into the material (as body B's atlas)
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(mat)
    ob = bpy.data.objects.new(f"dye_{oid}", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cmd_pack(a):
    os.makedirs(a.out, exist_ok=True)
    ids = [o for o in a.only or ORDER if os.path.exists(os.path.join(a.maps, f"dye_{o}.png"))]
    for n, i in enumerate(range(0, len(ids), PER_FILE), 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for k, oid in enumerate(ids[i : i + PER_FILE]):
            card(oid, os.path.abspath(os.path.join(a.maps, f"dye_{oid}.png")), k)
        bpy.ops.object.select_all(action="SELECT")
        path = os.path.join(a.out, f"{a.name}_{n}.fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH"}, global_scale=1.0, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="COPY",
            embed_textures=True)
        print(path, os.path.getsize(path), ids[i : i + PER_FILE])


# ---------------------------------------------------------------------------------------------------------------
# the board: the outfits on body B, dyed the way Roblox tints (texel * Color in linear light, by the mask)

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def tint_of(hexa):
    """Logic/OutfitDye.tint: the dye softened and lifted by DEPTH, its hue kept when a channel would pass 1."""
    c = hex_lin(hexa)
    c = c + (lum(c) - c) * SOFT
    return c * min(DEPTH, 1 / max(c.max(), 1e-6))


def dyes():
    """{dye: (swatch, its colour on body B, name)}, {outfit: name}"""
    src = open(os.path.join(REPO, "src/shared/Data/Cosmetics.luau"), encoding="utf-8").read()
    pl = open(os.path.join(REPO, "src/shared/Data/Localization/pl.luau"), encoding="utf-8").read()
    table = re.search(r"BODY_B_DYES: .*? = \{(.*?)\n\}", src, re.S)
    own = dict(re.findall(r'(dye_\w+) = "(#[0-9A-Fa-f]{6})"', table[1]))
    out = {}
    for m in re.finditer(r'(?:add|dye)\("(dye_\w+)",[^#]*?"(#[0-9A-Fa-f]{6})"', src):
        name = re.search(rf'\["cosmetic\.{m[1]}"\] = "([^"]+)"', pl)
        label = re.sub("^Barwnik:? (.)", lambda k: k[1].upper(), name[1]) if name else m[1]
        out[m[1]] = (m[2], own.get(m[1], m[2]), label)
    outfits = {o: re.search(rf'\["cosmetic\.outfit_b_{o}"\] = "([^"]+)"', pl) for o in ORDER}
    return out, {o: n[1] if n else OUTFITS[o].get("name", o) for o, n in outfits.items()}


def scene(oid, src, body, maps):
    objs = load(os.path.join(src, f"{oid}.glb"))
    for o in list(bpy.data.objects):
        if o.name.startswith(("Icosphere", "Body_")):
            bpy.data.objects.remove(o)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=body)
    hide = ("Icosphere",)
    for o in set(bpy.data.objects) - before:
        if o.name.startswith(hide):
            bpy.data.objects.remove(o)
        elif o.type == "MESH":
            # the body under the clothes: a little in, its own clothes are not worn
            for m in o.data.materials:
                bs = m.node_tree.nodes.get("Principled BSDF")
                if bs:
                    bs.inputs["Base Color"].default_value = (0.42, 0.24, 0.16, 1)
                    bs.inputs["Roughness"].default_value = 0.7
    mat = bpy.data.materials.new("dyed")
    mat.use_nodes = True
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]

    def tex(path, data):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path)
        t.image.alpha_mode = "CHANNEL_PACKED"
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        return t

    orig = tex(os.path.join(src, f"{oid}_atlas.png"), False)
    dyed = tex(os.path.join(maps, f"dye_{oid}.png"), False)

    def mix(kind):
        x = nt.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        x.blend_type = kind
        return x, x.inputs[0], x.inputs[6], x.inputs[7], x.outputs[2]

    t, fac, one, two, res = mix("MULTIPLY")
    nt.links.new(dyed.outputs["Alpha"], fac)
    nt.links.new(dyed.outputs["Color"], one)
    p, pf, p1, p2, pr = mix("MIX")
    nt.links.new(orig.outputs["Color"], p1)
    nt.links.new(res, p2)
    nt.links.new(pr, bs.inputs["Base Color"])
    n = os.path.join(src, f"{oid}_normal.png")
    if os.path.exists(n):
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(n, True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mr = os.path.join(src, f"{oid}_mr.png")
    bs.inputs["Roughness"].default_value = 0.85
    if os.path.exists(mr):
        sp = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex(mr, True).outputs["Color"], sp.inputs["Color"])
        nt.links.new(sp.outputs["Green"], bs.inputs["Roughness"])
        nt.links.new(sp.outputs["Blue"], bs.inputs["Metallic"])
    for name in objs:
        o = bpy.data.objects.get(name)
        if o and not name.startswith(("Body_", "Icosphere")):
            o.data.materials.clear()
            o.data.materials.append(mat)

    def paint(hexa):
        pf.default_value = 1.0 if hexa else 0.0
        if hexa:
            two.default_value = (*tint_of(hexa), 1)

    return paint


def camera(res, yaw):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 20
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.45, 0.5, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.world = w
    for d, col, e in (((0.55, -0.75, 0.75), (1, 0.97, 0.9), 2.6), ((-1.0, -0.3, 0.3), (0.8, 0.88, 1), 0.9),
                      ((0.2, 1.0, 0.5), (0.9, 0.95, 1), 1.2)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color, o.data.angle = e, col, 0.1
        o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.0
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), 0.16)).normalized()
    cam.location = Vector((0, 0, 0.55)) + d * 14
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam


FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK, HEAD = "#eee5d0", 44


def shot(a, oid, dye, yaw, scene_of):
    """One figure, rendered once into --shots; `scene_of` keeps the outfit loaded between calls."""
    path = os.path.join(a.shots, f"{oid}_{dye or 'own'}_{int(yaw)}.png")
    if not os.path.exists(path):
        if scene_of.get("oid") != oid:
            scene_of.update(oid=oid, paint=scene(oid, a.src, a.body, a.maps), yaw=None)
        if scene_of["yaw"] != yaw:
            for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
                bpy.data.objects.remove(o)
            camera((a.width, int(a.width * 1.45)), yaw)
            scene_of["yaw"] = yaw
        scene_of["paint"](dyes()[0][dye][1] if dye else None)
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(path, flush=True)
    return Image.open(path).convert("RGB")


def label(d, x, y, w, hexa, words):
    """A swatch and the name beside it, in two lines or smaller type rather than over the next cell."""
    left = x + (34 if hexa else 8)
    if hexa:
        d.rectangle((x + 6, y + 11, x + 28, y + 33), fill=hexa, outline=INK)
    for size in range(17, 8, -1):
        f = ImageFont.truetype(FONT, size)
        lines = [""]
        for word in words.split(" "):
            t = (lines[-1] + " " + word).strip()
            if d.textlength(t, font=f) <= x + w - 6 - left or not lines[-1]:
                lines[-1] = t
            else:
                lines.append(word)
        if len(lines) <= 2 and all(d.textlength(t, font=f) <= x + w - 6 - left for t in lines):
            break
    top = y + (HEAD - len(lines) * (size + 3)) // 2
    for i, t in enumerate(lines):
        d.text((left, top + i * (size + 3)), t, font=f, fill=INK)


def cmd_board(a):
    """--set outfit:dye,dye;...: a row per outfit, the undyed one first, every --yaws view beside the other (`--wrap`: that many cells a row).
    --pairs dye+dye,...: the dyes side by side at the height the game's camera shows a player (--set names the outfits)."""
    names, outfits = dyes()
    os.makedirs(a.shots, exist_ok=True)
    rows, kept = [r.split(":") for r in a.set.split(";")], {}
    w, h = a.width, int(a.width * 1.45)
    if a.pairs:
        pairs = [p.split("+") for p in a.pairs.split(",")]
        k = a.tall / (h * 0.92)  # the figure fills that much of a cell
        cw, ch = int(w * k * 0.86), int(h * k)
        per = 4
        gap = 26
        lines = (len(pairs) + per - 1) // per
        pw = cw * 2 * len(rows) + gap
        high = ch + 2 * HEAD
        sheet = Image.new("RGB", (pw * per + gap, 56 + high * lines), "#1c1e22")
        d = ImageDraw.Draw(sheet)
        for r, (oid, *_) in enumerate(rows):
            for i, pair in enumerate(pairs):
                x, y = gap + (i % per) * pw, 56 + (i // per) * high
                for j, dye in enumerate(pair):
                    dye = f"dye_{dye}"
                    im = shot(a, oid, dye, a.yaws[0], kept).resize((int(w * k), ch), Image.LANCZOS)
                    im = im.crop(((im.width - cw) // 2, 0, (im.width - cw) // 2 + cw, ch))
                    sheet.paste(im, (x + (r * 2 + j) * cw, y + 2 * HEAD - 8))
                    if r == 0:
                        label(d, x, y + j * (HEAD - 6), pw - gap, names[dye][1], names[dye][2])
    else:
        cells = [[(oid, dye, yaw) for dye in [None] + [f"dye_{x}" for x in ds.split(",")] for yaw in a.yaws]
                 for oid, ds in rows]
        if a.wrap:
            flat = [c for row in cells for c in row]
            cells = [flat[i : i + a.wrap] for i in range(0, len(flat), a.wrap)]
        sheet = Image.new("RGB", (w * max(map(len, cells)), 56 + (h + HEAD) * len(cells)), "#1c1e22")
        d = ImageDraw.Draw(sheet)
        for j, row in enumerate(cells):
            for i, (oid, dye, yaw) in enumerate(row):
                x, y = i * w, 56 + j * (h + HEAD)
                sheet.paste(shot(a, oid, dye, yaw, kept), (x, y + HEAD))
                if yaw != a.yaws[0]:
                    continue
                words = names[dye][2] if dye else f"{outfits[oid]} (bez barwnika)"
                label(d, x, y, w, names[dye][1] if dye else None, words)
    d.text((14, 16), a.title, font=ImageFont.truetype(FONT, 21), fill=INK)
    sheet.save(a.out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["maps", "pack", "board"])
    ap.add_argument("--src")
    ap.add_argument("--maps")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", type=lambda s: s.split(","))
    ap.add_argument("--peek")
    ap.add_argument("--name", default="dyes", help="pack: the files' first name (dyes_r12 with --only: a round of its own)")
    ap.add_argument("--body", help="board: cialo_b_v3.glb")
    ap.add_argument("--set", help="board: outfit:dye,dye;outfit:dye,dye")
    ap.add_argument("--title", default="")
    ap.add_argument("--yaws", type=lambda s: [float(v) for v in s.split(",")], default=[-28.0], help="-28,152: front, back")
    ap.add_argument("--shots", help="board: where the single renders are kept")
    ap.add_argument("--wrap", type=int, help="board: cells in a row")
    ap.add_argument("--pairs", help="board: dye+dye,dye+dye")
    ap.add_argument("--tall", type=int, default=121, help="pairs: a player's height in pixels (1080p, 35 studs away)")
    ap.add_argument("--width", type=int, default=400)
    a = ap.parse_args()
    {"maps": cmd_maps, "pack": cmd_pack, "board": cmd_board}[a.cmd](a)


if __name__ == "__main__":
    main()
