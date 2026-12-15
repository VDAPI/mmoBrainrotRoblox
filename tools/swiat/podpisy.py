"""Draw Polish labels on the road blockout renders (tools/swiat/droga_3d.py writes labels.json).

Usage: python tools/swiat/podpisy.py DIR   -> DIR/<view>_podpisy.png
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TITLES = {
    "1_oczami_gracza": "Z oczu gracza: idziesz traktem, po lewej klify, po prawej las",
    "2_kamera_gry": "Kamera gry: droga prowadzi, boki są zamknięte",
    "3_expowisko_wilkow": "Expowisko: wataha 6 wilków przy legowisku, obok druga idzie traktem",
    "4_z_lotu_ptaka": "Z góry: cały odcinek drogi (szary szkic, bez grafiki)",
}

PICK = {  # labels worth showing per view (the rest are hidden or too far there)
    "1_oczami_gracza": ["klify: nie wejdziesz", "głazy zwężają drogę", "obóz goblinów (7)", "trakt",
                        "boczna ścieżka: elita + skrzynia"],
    "2_kamera_gry": ["klify: nie wejdziesz", "gęsty las: nie przejdziesz", "głazy zwężają drogę",
                     "boczna ścieżka: elita + skrzynia", "obóz goblinów (7)", "posterunek z wozem"],
    "3_expowisko_wilkow": ["wataha wilków (6)", "most: jedyne przejście przez rzekę", "druga wataha idzie traktem"],
}


def main():
    d = Path(sys.argv[1])
    labels = json.loads((d / "labels.json").read_text(encoding="utf-8"))
    for view, spots in labels.items():
        im = Image.open(d / f"{view}.png").convert("RGB")
        s = im.width / 1600
        dr = ImageDraw.Draw(im, "RGBA")
        f = ImageFont.truetype(FONT, int(22 * s))
        ft = ImageFont.truetype(FONT, int(28 * s))
        used = []
        keep = PICK.get(view)
        spots = {k: v for k, v in spots.items() if k != "gracz" and (keep is None or k in keep)}
        for name, (x, y) in sorted(spots.items(), key=lambda kv: kv[1][1]):
            tx, ty = x, y - 50 * s
            for ux, uy in used:  # nudge overlapping labels
                if abs(ux - tx) < 260 * s and abs(uy - ty) < 34 * s:
                    ty = uy - 36 * s
            half = dr.textlength(name, font=f) / 2 + 14 * s
            tx = min(max(tx, half), im.width - half)
            used.append((tx, ty))
            dr.line([(x, y), (tx, ty + 14 * s)], fill=(255, 255, 255, 220), width=max(2, int(3 * s)))
            dr.ellipse([x - 6 * s, y - 6 * s, x + 6 * s, y + 6 * s], fill=(255, 210, 80), outline=(20, 20, 20), width=2)
            bb = dr.textbbox((tx, ty), name, font=f, anchor="mb")
            dr.rounded_rectangle([bb[0] - 8 * s, bb[1] - 5 * s, bb[2] + 8 * s, bb[3] + 5 * s], int(8 * s), fill=(18, 22, 26, 215))
            dr.text((tx, ty), name, font=f, fill="white", anchor="mb")
        dr.rectangle([0, 0, im.width, 54 * s], fill=(18, 22, 26, 205))
        dr.text((20 * s, 27 * s), TITLES.get(view, view), font=ft, fill="white", anchor="lm")
        im.save(d / f"{view}_podpisy.png")
        print(view, len(spots))


if __name__ == "__main__":
    main()
