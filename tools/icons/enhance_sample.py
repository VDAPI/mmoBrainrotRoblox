# "Before -> after" sheet of the icon readability pass (tools/icons/enhance.py): ~20 icons on the game's brown slot,
# at a desktop size and at the phone size (slot 48 px, icon 78%), with the share of the cell covered by paint.
import os

from PIL import Image, ImageDraw, ImageFont

import enhance

SAMPLE = [
    "eq/staff@40", "eq/wand@40", "eq/runestaff@40", "eq/holystaff@40", "eq/scepter@40", "eq/spear2h@40",
    "eq/staff@85", "eq/wand@70", "eq/runestaff@60", "eq/holystaff@90", "eq/scepter@15", "eq/spear2h@75",
    "eq/bow@25", "eq/longbow@50", "eq/shortbow@10",
    "uniq/unique_azgor_staff", "uniq/unique_morvane_scepter", "uniq/unique_morvane_bow",
    "eq/sword1h@25", "eq/armor_light@5", "eq/helmet_medium@50", "eq/ring@65", "eq/gloves_medium@20", "pot/potion_hp_2",
]
SLOT_BG = (59, 45, 33)  # Theme slot #3B2D21
SLOT_EDGE = (120, 100, 78)
BG = (30, 24, 19)
TEXT = (234, 221, 190)


def _font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _slot(icon, size):
    s = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle((0, 0, size - 1, size - 1), radius=max(4, size // 9), fill=SLOT_BG + (255,),
                                        outline=SLOT_EDGE + (255,), width=max(1, size // 40))
    ic = icon.resize((int(size * 0.78), int(size * 0.78)), Image.LANCZOS)
    s.alpha_composite(ic, ((size - ic.width) // 2, (size - ic.height) // 2))
    return s


def sample(root, out, types, keys=None):
    _, cells = enhance.source_cells(root)
    keys = [k for k in (keys or SAMPLE) if k in cells]
    pairs = [(k, cells[k][0][1], enhance.enhance(cells[k][0][1], k, types)) for k in keys]
    cols, big, gap, lab = 6, 96, 10, 30
    cw = 2 * big + gap + 26
    rows = (len(pairs) + cols - 1) // cols
    phone = 48
    W = 30 + cols * cw
    H = 70 + rows * (big + lab + 16) + 40 + 2 * (phone + 10) + 30
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)
    f, fb = _font(13), _font(20)
    d.text((30, 18), "Ikony: przed → po (kadr długich broni, jasny obrys, +15% jasności)", font=fb, fill=TEXT)
    for i, (k, b, a) in enumerate(pairs):
        x = 30 + (i % cols) * cw
        y = 60 + (i // cols) * (big + lab + 16)
        img.alpha_composite(_slot(b, big), (x, y))
        d.text((x + big + 1, y + big // 2 - 8), "→", font=f, fill=TEXT)
        img.alpha_composite(_slot(a, big), (x + big + gap + 6, y))
        name = k.split("/", 1)[1].replace("unique_", "")
        d.text((x, y + big + 3), f"{name}", font=f, fill=TEXT)
        d.text((x, y + big + 16), f"{enhance.fill(b):.0%} → {enhance.fill(a):.0%}", font=f, fill=(190, 176, 150))
    y0 = 60 + rows * (big + lab + 16) + 10
    d.text((30, y0), "Telefon (slot 48 px): u góry przed, na dole po", font=f, fill=TEXT)
    for r, which in enumerate((1, 2)):
        for i, p in enumerate(pairs):
            img.alpha_composite(_slot(p[which], phone), (30 + i * (phone + 4), y0 + 22 + r * (phone + 10)))
    img.convert("RGB").save(out)
