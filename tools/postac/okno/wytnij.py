"""Cuts the approved outfit figures out of their review sheets (flat studio grey) into transparent PNGs for the
wardrobe mock-ups and as a stop-gap source of the wardrobe icons (docs/zespol/postac/OKNO.md, "Ikony").

    python3 wytnij.py [OUT_DIR]      default: ./img (git-ignored); needs numpy + Pillow and /mnt/project-files

Per outfit: <id>_przod.png, <id>_34.png, <id>_tyl.png (rest pose), about 410 px tall. The background of every sheet
cell is fitted as a smooth surface from its border, a pixel is background when it is close to that surface and joined
to the border, or lies in a closed gap (between the legs, under an arm) that is just as flat.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = "/mnt/project-files/zespol/postac"
HERE = os.path.dirname(os.path.abspath(__file__))
# id: (round, approved version, sheet)
OUTFITS = {
    "straznik_bramy": ("R01", "v3", "widoki"),
    "astrolog": ("R01", "v4", "arkusz"),
    "kaplan_switu": ("R02", "v4", "widoki"),
    "straznik_lasu": ("R02", "v3", "widoki"),
    "rycerz_zmierzchu": ("R03", "v5", "widoki"),
    "mag_szronu": ("R03", "v4", "widoki"),
    "zakon_lampy": ("R03", "v5", "widoki"),
    "lowca_nocy": ("R03", "v3", "widoki"),
    "najemnik_polnocy": ("R04", "v6", "widoki"),
    "popielny_arcymag": ("R04", "v4", "widoki"),
    "wyrocznia": ("R04", "v4", "widoki"),
    "wydmowy_biegacz": ("R04", "v3", "widoki"),
    "zelazny_lord": ("R05", "v3", "widoki"),
    "uczen_akademii": ("R05", "v2", "widoki"),
    "tropiciel": ("R05", "v3", "widoki"),
    "pielgrzym": ("R05", "v7", "widoki"),
}
VIEWS = {"przod": 0, "34": 1, "tyl": 3}


def cell_of(img, col):
    """The rest-pose cell `col`, without the title bar and the label line."""
    w, h = img.size
    cw = w // 4
    if w == 1360:  # Cycles sheets: 34 px title, 500 px rows
        top, ch = 34 + 22, 500 - 26
    else:  # 1200 wide: 880 = 2 x 440 without a title, 1320 / 1350 = 3 rows (30 px title when 1350)
        head = h % 440 if h % 440 < 60 else 0
        top, ch = head + 18, 440 - 22
    return img.crop((cw * col + 2, top, cw * (col + 1) - 2, top + ch))


def cut(cell):
    a = np.asarray(cell.convert("RGB")).astype(np.float64)
    h, w, _ = a.shape
    y, x = np.mgrid[0:h, 0:w]
    x, y = x / w - 0.5, y / h - 0.5
    basis = np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], -1)
    edge = np.zeros((h, w), bool)
    edge[:10], edge[-10:], edge[:, :8], edge[:, -8:] = True, True, True, True
    med = np.median(a[edge], axis=0)
    edge &= np.abs(a - med).max(-1) < 14
    bg = basis @ np.linalg.lstsq(basis[edge], a[edge], rcond=None)[0]
    d = np.abs(a - bg).max(-1)
    flat = Image.fromarray(np.where(d < 7.5, 255, 0).astype(np.uint8))
    pad = Image.new("L", (w + 2, h + 2), 255)
    pad.paste(flat, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    m = np.asarray(pad)[1:-1, 1:-1]
    solid = np.where(m == 128, 0, 255).astype(np.uint8)
    # closed gaps: connected flat areas of a real size
    rest = Image.fromarray(np.where((m == 255) & (d < 6), 255, 0).astype(np.uint8))
    rest = rest.filter(ImageFilter.MinFilter(3))
    r = np.asarray(rest).copy()
    for _ in range(400):
        ys, xs = np.nonzero(r == 255)
        if len(ys) == 0:
            break
        im = Image.fromarray(r)
        ImageDraw.floodfill(im, (int(xs[0]), int(ys[0])), 100)
        r = np.asarray(im).copy()
        comp = r == 100
        if comp.sum() > 45:
            grown = np.asarray(Image.fromarray((comp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
            solid[grown & (d < 9)] = 0
        r[comp] = 0
    # the largest body only (drops stray label pixels), a 1 px soft edge pulled inside
    s = Image.fromarray(solid).filter(ImageFilter.MedianFilter(3))
    s = s.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    al = np.clip((np.asarray(s).astype(float) - 40) * 1.35, 0, 255)
    # un-mix the grey from the soft edge
    k = np.clip(al / 255, 0.15, 1)[..., None]
    rgb = np.clip((a - bg * (1 - k)) / k, 0, 255)
    out = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    box = Image.fromarray((al > 60).astype(np.uint8) * 255).getbbox()
    return out.crop(box)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "img")
    os.makedirs(out, exist_ok=True)
    for name, (rnd, ver, sheet) in OUTFITS.items():
        img = Image.open(f"{SRC}/{rnd}/{name}/{ver}_{sheet}.png")
        for view, col in VIEWS.items():
            fig = cut(cell_of(img, col))
            fig.save(f"{out}/{name}_{view}.png")
        print(name, img.size, fig.size)


main()


def interface_art(out):
    """The pets of the wiki (512 px) and the 128 px cells of the interface atlas the mock-ups show."""
    import json

    repo = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    for pet in "fox owl dragon wisp cat frog hound".split():
        img = Image.open(f"{repo}/wiki/public/img/mobs/pet_{pet}.webp").convert("RGBA")
        img.crop(img.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()).save(f"{out}/pet_{pet}.png")
    cells = json.load(open(f"{repo}/art/ui/ui_art.json"))["cells"]
    for key, c in cells.items():
        name = key.split("/")[-1]
        if key.startswith("kosmetyki/") and name.split("_")[0] in ("mountskin", "aura"):
            sheet = Image.open(f"{repo}/art/ui/ui_shop_{c['i'] // 64 + 1:02d}.png").convert("RGBA")
            n = c["i"] % 64
            sheet.crop((n % 8 * 128, n // 8 * 128, n % 8 * 128 + 128, n // 8 * 128 + 128)).save(f"{out}/{name}.png")
    img = Image.open(f"{repo}/art/ui/ui_shop_{cells['kosmetyki/pet_s1_snowfox']['i'] // 64 + 1:02d}.png").convert("RGBA")
    n = cells["kosmetyki/pet_s1_snowfox"]["i"] % 64
    img.crop((n % 8 * 128, n // 8 * 128, n % 8 * 128 + 128, n // 8 * 128 + 128)).save(f"{out}/pet_snowfox.png")


interface_art(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "img"))
