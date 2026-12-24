"""Arkusze podgladu z nazwami: python arkusz.py  -> /tmp/ikony/efekty/podglad.png, /tmp/ikony/kosmetyki/podglad.png"""
import glob
import os

from PIL import Image, ImageDraw


def sheet(src, out, n, z=200):
    L = sorted(glob.glob(src))
    rows = (len(L) + n - 1) // n
    w = Image.new("RGB", (n * (z + 56), rows * (z + 20)), (34, 34, 38))
    d = ImageDraw.Draw(w)
    for i, f in enumerate(L):
        im = Image.open(f).convert("RGB").resize((128, 128), Image.Resampling.LANCZOS)
        x, y = i % n * (z + 56), i // n * (z + 20)
        w.paste(im.resize((z, z), Image.Resampling.BICUBIC), (x, y))
        w.paste(im.resize((40, 40), Image.Resampling.LANCZOS), (x + z + 6, y + 6))
        d.text((x + 2, y + z + 3), os.path.basename(f)[:-4], fill="white")
    w.save(out)
    print(len(L), out)


sheet("/tmp/ikony/efekty/tylko_2d/efekty/*.png", "/tmp/ikony/efekty/podglad.png", 5)
sheet("/tmp/ikony/kosmetyki/tylko_2d/kosmetyki/*.png", "/tmp/ikony/kosmetyki/podglad.png", 8)
