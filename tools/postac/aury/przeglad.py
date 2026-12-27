"""Many auras on one sheet, a row each: the wardrobe from its start (two moments) and from behind, night from the front,
day from behind, and the player's camera twice as large. The plates are those of tlo.py, without the auras' lamps.

    python przeglad.py STYLES.json PLATES OUT.png [ID ...]        # STYLES: tools/icons/cosmetic_styles.luau
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aura import Aura, Plate  # noqa: E402

CELLS = (
    ("ciemny_garderoba_garderoba", 1.7),
    ("jasny_garderoba_garderoba", 3.1),
    ("ciemny_garderoba_garderoba_tyl", 2.4),
    ("ciemny_noc_przod", 1.7),
    ("jasny_dzien_tyl", 2.4),
    ("jasny_noc_gra", 1.7),
)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)


def main(styles, plates, out, *ids):
    every = [c["id"] for c in json.load(open(styles))["cosmetics"] if c["id"].startswith("aura_")]
    pl = {n: Plate(f"{plates}/{n}.npz") for n, _ in CELLS}
    rows = []
    for id_ in ids or every:
        aura = Aura(styles, id_)
        cells = [aura.draw(pl[n], t).resize((330, 440), Image.BICUBIC) for n, t in CELLS]
        mean, most, cover, _ = aura.budget([i * 0.1 for i in range(200)])
        rows.append((f"{id_}   żywych {mean:.0f} (maks. {most}), krycie {cover:.1f}", cells))
    sheet = Image.new("RGB", (len(CELLS) * 336 + 6, len(rows) * 470 + 6), (24, 24, 30))
    d = ImageDraw.Draw(sheet)
    for r, (title, cells) in enumerate(rows):
        for i, c in enumerate(cells):
            sheet.paste(c, (6 + i * 336, 6 + r * 470))
        d.text((10, 6 + r * 470 + 443), title, fill=(235, 232, 220), font=FONT)
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main(*sys.argv[1:])
