#!/usr/bin/env python3
"""Crops the monster, boss and pet pictures of the wiki to the figure (wiki/public/img/mobs/*.webp).

models.py frames every model with room round it; on a page the figure then fills half of its box. This step cuts each
picture to a square in which the figure takes FILL of the longer side and stands near the bottom, without scaling (no
blur), and draws the -128 thumbnails from it. The phases of a boss (-p2, -p3) and its -1024 keep one common cut, so the
picture does not jump between phases. Run it after models.py; a picture that is already cut stays as it is.

  python tools/wiki-renders/frame.py [id ...]
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

DIR = Path(__file__).resolve().parents[2] / 'wiki' / 'public' / 'img' / 'mobs'
FILL = 0.86
FOOT = 0.05  # room under the feet (the soft shadow)
SOLID = 150  # alpha of the figure; the shadow on the ground is softer


def bounds(image):
    """The figure's box as shares of the picture."""
    a = np.asarray(image.getchannel('A')) > SOLID
    ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
    h, w = a.shape
    return xs[0] / w, ys[0] / h, (xs[-1] + 1) / w, (ys[-1] + 1) / h


def cut(image, box):
    """The square round `box`, transparent where it leaves the picture."""
    size = image.width
    x1, y1, x2, y2 = (v * size for v in box)
    side = max(x2 - x1, y2 - y1) / FILL
    left = (x1 + x2 - side) / 2
    # wide figures stand on the ground, not in the middle
    top = y2 + side * FOOT - side
    n = round(side)
    out = Image.new('RGBA', (n, n))
    out.paste(image, (-round(left), -round(top)))
    return out


def main():
    only = set(sys.argv[1:])
    groups = {}
    for f in sorted(DIR.glob('*.webp')):
        base = re.sub(r'(-p[23])?(-1024|-128)?$', '', f.stem)
        if not only or base in only:
            groups.setdefault(base, []).append(f)
    done = 0
    for base, files in groups.items():
        big = [f for f in files if not f.stem.endswith('-128')]
        images = {f: Image.open(f).convert('RGBA') for f in big}
        boxes = [bounds(i) for i in images.values()]
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        if max(box[2] - box[0], box[3] - box[1]) < FILL - 0.03:
            for f, image in images.items():
                images[f] = cut(image, box)
                images[f].save(f, quality=90, method=6)
            done += 1
        thumb = DIR / f'{base}-128.webp'
        if thumb in files and (DIR / f'{base}.webp') in images:
            source = images[DIR / f'{base}.webp']
            source.resize((128, 128), Image.LANCZOS).save(thumb, quality=88, method=6)
    print(f'frame: {done} of {len(groups)} pictures cut')


main()
