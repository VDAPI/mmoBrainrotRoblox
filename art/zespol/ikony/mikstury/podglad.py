# Contact sheets: podglad.py cmp <names...> (beside painted potions, 128 + 48 px on two slots) | podglad.py all
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "icons")]
import re  # noqa: E402

import enhance  # noqa: E402
import import_png  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

OUT = "/tmp/ikony/mikstury"


def mine(n):
    g = "misc" if n == "hrimvald_seal" else "pot"
    p = f"{OUT}/tylko_2d/{'zwoje' if g == 'misc' else 'mikstury'}/{n}.png"
    c = import_png.cells_of(f"{g}/{n}", {"b": p})[0][1]
    # the painted cells in the atlases are the plain sources; import_png now also runs enhance (light rim, +15%)
    return enhance.enhance(c, f"{g}/{n}", None, "b") if os.environ.get("ENHANCE") else c


def ref(k):
    s = open(os.path.join(ROOT, "src/shared/Data/ItemIconAtlas.luau")).read()
    a, x, y = map(int, re.search(r'\["' + k + r'"\] = \{ layers = \{ \{ s = (\d+), x = (\d+), y = (\d+)', s).groups())
    return Image.open(os.path.join(ROOT, f"art/icons/items_{a}.png")).convert("RGBA").crop((x, y, x + 128, y + 128))


def sheet(rows, path, cols, z=1):
    cw, ch = 128 * z + 12, 128 * z + 74
    im = Image.new("RGBA", (cols * cw, -(-len(rows) // cols) * ch), (26, 22, 20, 255))
    d = ImageDraw.Draw(im)
    for i, (n, c) in enumerate(rows):
        x, y = i % cols * cw + 6, i // cols * ch + 4
        d.rectangle((x, y, x + 128 * z, y + 128 * z), fill=(36, 31, 28) if (i // cols + i) % 2 else (28, 31, 42))
        im.alpha_composite(c.resize((128 * z,) * 2, 3) if z > 1 else c, (x, y))
        for j, bg in enumerate(((34, 30, 28), (112, 78, 48))):
            d.rectangle((x + j * 52, y + 128 * z + 3, x + j * 52 + 48, y + 128 * z + 51), fill=bg)
            im.alpha_composite(c.resize((48, 48), 1), (x + j * 52, y + 128 * z + 3))
        d.text((x, y + 128 * z + 54), n.replace("strange_", "s_"), fill=(230, 215, 190))
    im.save(path)


if sys.argv[1] == "cmp":
    r = [(k.split("/")[1], ref(k)) for k in ("pot/potion_hp_5", "pot/potion_mana_4", "pot/potion_energy_3", "pot/elixir_resPoison", "misc/scroll_unbind")]
    r += [(n, mine(n)) for n in sys.argv[2:]]
    sheet(r, f"{OUT}/cmp.png", 5, 2)
else:
    from butelki import ICONS
    sheet([(n, mine(n)) for n in ICONS], f"{OUT}/podglad.png", 8, 1 if len(sys.argv) < 3 else int(sys.argv[2]))
