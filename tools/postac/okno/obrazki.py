"""The pictures of the wardrobe mock-ups into ./img (git-ignored): python3 obrazki.py RENDERS_DIR

RENDERS_DIR: the output of render_postaci.py (680 x 1000, 6.6 studs high, the game's head). Per outfit:
  <id>_34.png    the whole frame, so every figure stands at one scale on the same spot (hats go over the head);
  <id>_kaf.png   the tile's crop: from the top of the hat or the hair down, the same scale for every outfit.
Then the pets and the mount looks (512 px renders of the STARE-R01 review) and the 128 px atlas cells of the rest.
"""
import glob
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OLD = "/mnt/project-files/zespol/postac/STARE-R01/zrodla"
OUT = os.path.join(HERE, "img")


def solid(img, least=40):
    return img.getchannel("A").point(lambda v: 255 if v > least else 0).getbbox()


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
        img.crop(solid(img, 2)).save(f"{OUT}/{os.path.basename(path)[:-5]}.png")
    cells = json.load(open(f"{REPO}/art/ui/ui_art.json"))["cells"]
    for key, c in cells.items():
        name = key.split("/")[-1]
        if key.startswith("kosmetyki/") and name.split("_")[0] in ("aura", "frame", "title", "emote"):
            sheet = Image.open(f"{REPO}/art/ui/ui_shop_{c['i'] // 64 + 1:02d}.png").convert("RGBA")
            n = c["i"] % 64
            sheet.crop((n % 8 * 128, n // 8 * 128, n % 8 * 128 + 128, n // 8 * 128 + 128)).save(f"{OUT}/{name}.png")


main()
