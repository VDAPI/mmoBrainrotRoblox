"""Frames a wardrobe icon (2026-12-12): the figure of an outfit (RGBA on a transparent background: a render of
tools/icons/outfit_icons.py or a painted figure cut out of its background) centred in a 512 px square with a soft light
glow behind it (a dark outfit stays visible on the card's dark tint, which is the outfit's own main colour), a thin dark
contour (a light outfit on a light tint) and a soft shadow under the feet. The glow fades out before the square's
sides; four faint corner dots (alpha 12, gone once scaled down) hold the square, so tools/icons/import_ui.py (style
object: cut to the alpha box, alpha > 10) keeps it whole and the figure where it was put. Only Pillow.

    python3 tools/icons/outfit_icon_frame.py OUT_DIR file.png [file2.png ...]
        OUT_DIR: usually the Graphics folder's tylko_2d/kosmetyki (the file name is the cosmetic's id)
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 512
FILL = 0.96
GLOW = (250, 238, 214)
GLOW_A = 0.28
GLOW_R = 0.5
GLOW_Y = 0.46


def premul_resize(img, size):
    return img.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def glow_layer():
    a = Image.new("L", (S, S), 0)
    px = a.load()
    cx, cy, r = S / 2, S * GLOW_Y, S * GLOW_R
    for y in range(S):
        for x in range(S):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / r
            if d < 1:
                px[x, y] = int(round(255 * GLOW_A * (1 - d * d) ** 2))
    for x, y in ((0, 0), (S - 1, 0), (0, S - 1), (S - 1, S - 1)):
        px[x, y] = 12
    layer = Image.new("RGBA", (S, S), GLOW + (0,))
    layer.putalpha(a)
    return layer


def compose(src, glow):
    img = Image.open(src).convert("RGBA")
    box = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    fig = img.crop(box)
    w, h = fig.size
    k = min(FILL * S / h, FILL * S / w)
    fw, fh = max(1, round(w * k)), max(1, round(h * k))
    fig = premul_resize(fig, (fw, fh))
    ox, oy = (S - fw) // 2, (S - fh) // 2
    out = glow.copy()
    # the shadow under the feet: centred under the lowest rows of the figure
    alpha = fig.getchannel("A")
    rows = alpha.crop((0, int(fh * 0.94), fw, fh)).getbbox()
    if rows:
        fx = ox + (rows[0] + rows[2]) / 2
        sw = max(fw * 0.5, (rows[2] - rows[0]) * 1.1)
    else:
        fx, sw = S / 2, fw * 0.5
    sh = S * 0.045
    fy = oy + fh - sh * 0.15
    shadow = Image.new("L", (S, S), 0)
    ImageDraw.Draw(shadow).ellipse((fx - sw / 2, fy - sh / 2, fx + sw / 2, fy + sh / 2), fill=int(255 * 0.5))
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    black = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    black.putalpha(shadow)
    out.alpha_composite(black)
    # the contour: the figure's alpha grown by ~2 px, softened
    full = Image.new("L", (S, S), 0)
    full.paste(alpha, (ox, oy))
    ring = full.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.2))
    ring = ring.point(lambda v: int(v * 0.6))
    contour = Image.new("RGBA", (S, S), (10, 8, 6, 0))
    contour.putalpha(ring)
    out.alpha_composite(contour)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.paste(fig, (ox, oy))
    out.alpha_composite(layer)
    # fully transparent pixels carry no colour (as tools/icons/import_png._clear_rgb)
    a = out.getchannel("A")
    rgb = Image.merge("RGB", out.split()[:3])
    rgb = ImageChops.multiply(rgb, Image.merge("RGB", (a.point(lambda v: 255 if v else 0),) * 3))
    return Image.merge("RGBA", (*rgb.split(), a))


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    glow = glow_layer()
    for src in sys.argv[2:]:
        name = os.path.basename(src)
        compose(src, glow).save(os.path.join(out, name), optimize=True)
        print("ICON", name, flush=True)


if __name__ == "__main__":
    main()
