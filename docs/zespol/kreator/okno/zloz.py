"""Lays the tile layers over each other as the game's three ImageLabels would (each multiplied by its ImageColor3).

    python3 -I zloz.py LAYERS_DIR IMG_DIR [PREVIEWS_DIR SILHOUETTES_DIR]
    -> IMG_DIR/<tile>.webp (the mock-up's tiles), the big previews and the silhouettes standing on one line
"""
import os
import sys

import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
HAIR, SKIN = "#8A3A1E", "#E3B992"  # the picked colours of the mock-up
BAKED = 0xDC / 255  # the layers are rendered in this grey, so the light parts are not clipped


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def hair_tint():
    # the strands' own greys lie over the colour in the model and dull it; the product cannot, so the tint is dulled
    return rgb(HAIR) * 0.72 + np.array([0.57, 0.57, 0.60]) * 0.28 * BAKED


def layer(name, tint=None, src=SRC):
    im = np.asarray(Image.open(f"{src}/{name}.png").convert("RGBA")).astype(float) / 255
    if tint:
        im[..., :3] *= np.minimum(1, (hair_tint() if tint == HAIR else rgb(tint)) / BAKED)  # what ImageColor3 can do: a product, at most 1
    return Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA")


def tile(out, *layers):
    im = layers[0].copy()
    for x in layers[1:]:
        im.alpha_composite(x)
    im.save(f"{OUT}/{out}.webp", quality=90)
    return im


def main():
    names = sorted({f[:-4] for f in os.listdir(SRC) if f.endswith(".png")})
    has = set(names).__contains__
    base = [layer("face_calm__skora", SKIN), layer("face_calm__stale")]
    brows = layer("face_calm__wlosy", HAIR)
    beard = [layer("broda_baza__skora", SKIN), layer("broda_baza__stale"), layer("broda_baza__wlosy", HAIR)]

    def hair(n):  # with its rings and ties, which keep their colours
        im = layer(f"{n}__wlosy", HAIR)
        if has(f"{n}__ozdoby"):
            im.alpha_composite(layer(f"{n}__ozdoby"))
        return im

    for n in names:
        i, _, part = n.partition("__")
        if part != "wlosy":
            continue
        if i.startswith("twarz_"):
            tile(i[6:], layer(f"{i}__skora", SKIN), layer(f"{i}__stale"), layer(n, HAIR))
        elif i.startswith(("face_", "broda_")):
            continue
        elif i.startswith("hair_"):
            tile(i, *base, brows, hair(i))
        elif i.startswith("beard_"):
            tile(i, *beard, hair(i), hair("broda_wlosy"))
        elif i.startswith("brows_") and has("brwi__skora"):
            tile(i, layer("brwi__skora", SKIN), layer("brwi__stale"), layer(n, HAIR))
    tile("hair_shaved", *base, brows)
    tile("beard_none", *beard, hair("broda_wlosy"))


def pictures(previews, figures):
    for f in os.listdir(previews):
        im = Image.open(f"{previews}/{f}").convert("RGBA")
        im.crop(im.getbbox()).save(f"{OUT}/{f[:-4]}.webp", quality=92)
    ims = {}
    for n in sorted({f.partition("__")[0] for f in os.listdir(figures)}):
        im = layer(f"{n}__skora", SKIN, figures)
        im.alpha_composite(layer(f"{n}__stale", None, figures))
        im.alpha_composite(layer(f"{n}__wlosy", HAIR, figures))
        ims[n] = im
    top = max(i.getbbox()[3] - i.getbbox()[1] for i in ims.values())
    for n, i in ims.items():
        b = i.getbbox()
        out = Image.new("RGBA", (360, top + 8))
        cut = i.crop(b)
        out.alpha_composite(cut, ((360 - cut.width) // 2, top + 8 - cut.height))
        out.save(f"{OUT}/{n}.webp", quality=90)


main()
if len(sys.argv) > 4:
    pictures(sys.argv[3], sys.argv[4])
