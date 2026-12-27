"""Wardrobe icons of the outfits on body B from the renders with the game's head (render_postaci.py): head to knees, 512 px, transparent,
a soft light behind, the bottom faded (the tile's name lies there), four faint corner dots so tools/icons/import_ui.py
keeps the square (as tools/icons/outfit_icon_frame.py does).

    python3 ikony.py RENDERS_DIR OUT_DIR [--sheet podglad.png]
        OUT_DIR: the Graphics folder's tylko_2d/kosmetyki; files outfit_b_<id>.png,
        for the reward outfits (render_nagrod.py) <cosmetic id>_b.png
"""
import glob
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S, SHARE, WIDE = 512, 0.68, 0.98


def icon(path):
    fig = Image.open(path)
    fig = fig.crop(fig.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()).convert("RGBa")
    k = min(S * 0.97 / (fig.height * SHARE), S * WIDE / fig.width)
    fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS).convert("RGBA")
    out = Image.new("RGBA", (S, S), (250, 238, 214, 0))
    glow = Image.new("L", (S, S), 0)
    ImageDraw.Draw(glow).ellipse((86, 60, S - 86, S - 90), fill=66)
    out.putalpha(glow.filter(ImageFilter.GaussianBlur(52)))
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.paste(fig, ((S - fig.width) // 2, round(S * 0.03)))
    edge = layer.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.2))
    ring = Image.new("RGBA", (S, S), (10, 8, 6, 0))
    ring.putalpha(edge.point(lambda v: int(v * 0.6)))
    out.alpha_composite(ring)
    out.alpha_composite(layer)
    fade = Image.new("L", (S, S), 255)
    d = ImageDraw.Draw(fade)
    for y in range(S - 90, S):
        d.line((0, y, S, y), fill=round(255 * (S - 1 - y) / 90))
    out.putalpha(ImageChops.multiply(out.getchannel("A"), fade))
    for p in ((0, 0), (S - 1, 0), (0, S - 1), (S - 1, S - 1)):
        out.putpixel(p, (250, 238, 214, 12))
    return out


def main():
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    icons = []
    for path in sorted(glob.glob(os.path.join(src, "*_34.png"))):
        img = icon(path)
        name = os.path.basename(path)[: -len("_34.png")]
        name = f"{name}_b" if name.startswith("outfit_") else f"outfit_b_{name}"  # a cosmetic with an old picture: UiArt.remade
        img.save(f"{out}/{name}.png", optimize=True)
        icons.append(img)
    if "--sheet" in sys.argv:
        sheet = Image.new("RGBA", (5 * 270 + 10, 4 * 270 + 10), (22, 27, 42, 255))
        for n, img in enumerate(icons):
            x, y = 10 + n % 5 * 270, 10 + n // 5 * 270
            ImageDraw.Draw(sheet).rounded_rectangle((x, y, x + 260, y + 260), 14, fill=(48, 58, 88, 255))
            sheet.alpha_composite(img.resize((260, 260), Image.LANCZOS), (x, y))
        sheet.convert("RGB").save(sys.argv[sys.argv.index("--sheet") + 1])


main()
