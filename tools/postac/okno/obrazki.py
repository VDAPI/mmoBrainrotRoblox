"""The pictures of the wardrobe mock-ups into ./img (git-ignored): python3 obrazki.py RENDERS_DIR

RENDERS_DIR: the output of render_postaci.py (680 x 1000, 6.6 studs high, the game's head). Per outfit:
  <id>_34.png    the whole frame, so every figure stands at one scale on the same spot (hats go over the head);
  <id>_kaf.png   the tile's crop: from the top of the hat or the hair down, the same scale for every outfit.
Then the pets and the mount looks (512 px renders of the STARE-R01 review, the wolves of
render_wilk.py in RENDERS_DIR/W) and the 128 px
atlas cells of the rest. The renders' shadow fell to one side of the animal; the ones that stand on legs get a new one
under the feet, and stopy.js carries where the feet are (the preview stands them on the plinth, sprawdz.js proves it).
With RENDERS_DIR/L (render_postaci.py --light): the worn light on the figure and its tile.
"""
import glob
import json
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OLD = "/mnt/project-files/zespol/postac/STARE-R01/zrodla"
OUT = os.path.join(HERE, "img")
STANDS = ("fox", "hound", "cat", "frog", "snowfox", "wolf")
FEET = {}
# The horse's stirrup and saddle flap stick out through the long cloths (a fault of the model): painted over row by row.
CLIPS = {"mountskin_herald": ((192, 222, 264, 292), (226, 288, 280, 341)),
         "mountskin_raven": ((244, 258, 270, 334),), "mountskin_dragonslayer": ((248, 284, 268, 314), (240, 311, 274, 334))}


def solid(img, least=40):
    return img.getchannel("A").point(lambda v: 255 if v > least else 0).getbbox()


def mend(img, box):
    """Covers a hole in the cloth with the cloth's own rows (its colour left and right of the hole, not the pattern's)."""
    x0, y0, x1, y1 = box
    src = img.copy()
    px, rows = src.load(), []
    for y in range(y0, y1):
        rows.append([sorted((px[x, y] for x in side), key=lambda p: p[2] - p[0])[-6] for side in (range(x0 - 30, x0 + 1), range(x1, x1 + 30))])
    patch = Image.new("RGBA", (x1 - x0, y1 - y0))
    pp = patch.load()
    for y, (a, b) in enumerate(rows):
        for x in range(x1 - x0):
            t = x / (x1 - x0)
            pp[x, y] = tuple(round(a[n] + (b[n] - a[n]) * t) for n in range(3)) + (255,)
    patch = patch.filter(ImageFilter.GaussianBlur(1.2))
    mask = Image.new("L", patch.size, 0)
    ImageDraw.Draw(mask).rectangle((3, 3, patch.width - 4, patch.height - 4), fill=255)
    img.paste(patch, (x0, y0), mask.filter(ImageFilter.GaussianBlur(1.5)))


def grounded(img, name):
    """The animal without the render's shadow, a soft one under its feet instead; notes the feet for stopy.js."""
    alpha = img.getchannel("A")
    body = alpha.point(lambda v: 255 if v >= 250 else 0)
    img.putalpha(ImageChops.multiply(alpha, body.filter(ImageFilter.MaxFilter(3))))
    x0, y0, x1, y1 = body.getbbox()
    size = x1 - x0
    # a foot = the body's lower edge near the ground
    edge = ImageChops.subtract(body, ImageChops.offset(body, 0, -3))
    ImageDraw.Draw(edge).rectangle((0, 0, img.width, y1 - round((y1 - y0) * 0.24)), fill=0)
    fx0, fy0, fx1, fy1 = edge.getbbox()
    px = edge.load()
    pts = [(x, y) for y in range(fy0, fy1) for x in range(fx0, fx1) if px[x, y]]
    tips = [min(pts), max(pts), min(pts, key=lambda p: p[1]), max(pts, key=lambda p: p[1])]
    pad = 60
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    wide = Image.new("L", out.size, 0)
    ImageDraw.Draw(wide).ellipse((fx0 + pad - 14, fy0 + pad - 8, fx1 + pad + 14, fy1 + pad + 8), fill=105)
    wide = wide.filter(ImageFilter.GaussianBlur(size * 0.035))
    near = Image.new("L", out.size, 0)
    near.paste(edge, (pad, pad))
    near = near.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.5)))
    dark = Image.new("RGBA", out.size, (4, 6, 12, 0))
    dark.putalpha(ImageChops.lighter(wide, near.point(lambda v: min(200, v))))
    out.alpha_composite(dark)
    out.alpha_composite(img, (pad, pad))
    box = out.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
    out = out.crop(box)
    w, h = out.size
    FEET[name] = {"w": w, "h": h, "feet": [[round((x + pad - box[0]) / w, 4), round((y + pad - box[1]) / h, 4)] for x, y in tips]}
    out.save(f"{OUT}/{name}.png")


def light(src):
    """light_ogniki.png: the figure with the wisps; light_ogniki_kaf.png: the tile, a dark figure as on the auras' icons and
    the wisps much larger round it, all inside the middle band that the tile shows."""
    Image.open(f"{src}/{WISPS[0]}").save(f"{OUT}/light_ogniki.png")
    out = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    figure = Image.open(f"{OUT}/najemnik_polnocy_34.png").getchannel("A")
    figure = figure.crop(figure.getbbox())
    figure = figure.resize((190, round(figure.height * 190 / figure.width)), Image.LANCZOS)
    shape = Image.new("L", out.size, 0)
    shape.paste(figure, (161, 112))
    for blur, k in ((34, 0.55), (4, 0.9)):
        halo = Image.new("RGBA", out.size, (168, 216, 138, 0))
        halo.putalpha(shape.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, k=k: int(v * k)))
        out.alpha_composite(halo)
    out.paste((9, 12, 14, 255), (0, 0), shape)
    for (name, box), (x, y, height) in zip(WISPS[1:], ((66, 120, 82), (372, 128, 150), (330, 300, 76))):
        wisp = Image.open(f"{src}/{name}").convert("RGBA").crop(box)
        wisp = wisp.crop(solid(wisp, 8))
        wisp = wisp.resize((round(wisp.width * height / wisp.height), height), Image.LANCZOS)
        glow = Image.new("L", out.size, 0)
        glow.paste(wisp.getchannel("A"), (x, y))
        halo = Image.new("RGBA", out.size, (168, 216, 138, 0))
        halo.putalpha(glow.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.8)))
        out.alpha_composite(halo)
        out.alpha_composite(wisp, (x, y))
    out.save(f"{OUT}/light_ogniki_kaf.png")


# the moment on the preview; the three wisps of the tile, each cut out of its own frame (left, right standing, low)
WISPS = ("najemnik_polnocy_light_13.png", ("najemnik_polnocy_lighticon_13.png", (0, 0, 420, 300)),
         ("najemnik_polnocy_lighticon_0.5.png", (0, 200, 250, 900)), ("najemnik_polnocy_lighticon_13.png", (400, 600, 900, 1000)))


def main():
    os.makedirs(OUT, exist_ok=True)
    for path in sorted(glob.glob(f"{sys.argv[1]}/*_*.png")):
        name = os.path.basename(path)
        img = Image.open(path).convert("RGBA")
        if img.size != (680, 1000):
            continue
        img.save(f"{OUT}/{name}")
        if name.endswith("_34.png"):
            top = solid(img)[1]
            img.crop((0, top, 680, min(1000, top + 640))).save(f"{OUT}/{name[:-7]}_kaf.png")
    for path in glob.glob(f"{OLD}/zwierzaki/*.webp") + glob.glob(f"{OLD}/wierzchowce/*.webp"):
        img = Image.open(path).convert("RGBA")
        name = os.path.basename(path)[:-5]
        for box in CLIPS.get(name, ()):
            mend(img, box)
        if name.startswith("mountskin") or name.split("_")[-1] in STANDS:
            grounded(img, name)
        else:
            img.crop(solid(img, 2)).save(f"{OUT}/{name}.png")
    for name in ("pet_wolf_ice", "pet_wolf_dusk"):
        grounded(Image.open(f"{sys.argv[1]}/W/{name}.png").convert("RGBA"), name)
    if os.path.exists(f"{sys.argv[1]}/L/{WISPS[0]}"):
        light(f"{sys.argv[1]}/L")
    open(f"{OUT}/stopy.js", "w").write("var FEET=" + json.dumps(FEET) + ";")
    cells = json.load(open(f"{REPO}/art/ui/ui_art.json"))["cells"]
    for key, c in cells.items():
        name = key.split("/")[-1]
        if key.startswith("kosmetyki/") and name.split("_")[0] in ("aura", "frame", "title", "emote"):
            sheet = Image.open(f"{REPO}/art/ui/ui_shop_{c['i'] // 64 + 1:02d}.png").convert("RGBA")
            n = c["i"] % 64
            sheet.crop((n % 8 * 128, n // 8 * 128, n % 8 * 128 + 128, n // 8 * 128 + 128)).save(f"{OUT}/{name}.png")


main()
