"""Montage for miasto.ogrody: vN_3.png (3 x 2 grid of the six model close-ups with names, 1280 x 800) and
vN_karta.jpg (1280 x 1080: vN_1 large on top, vN_2 and vN_3 below).

    python3 art/zespol/miasto/ogrody/karta.py 1|2|3|4|5
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
NAMES = {
    '1': [('zywoplot', 'Żywopłot, moduł 8'), ('klomb', 'Klomb w kamieniach'), ('pergola', 'Pergola z winoroślą'),
          ('drzewko', 'Jabłoń z owocami'), ('grzadki', 'Grządki w plecionce'), ('kompost', 'Kompostownik')],
    '2': [('zywoplot', 'Żywopłot na murku'), ('klomb', 'Klomb z zegarem słon.'), ('pergola', 'Pergola różana'),
          ('drzewko', 'Grusza w kręgu'), ('grzadki', 'Ogród ziołowy w murkach'), ('kompost', 'Kompost w murkach')],
    '3': [('zywoplot', 'Żywopłot strzyżony, moduł 8'), ('klomb', 'Klomb z kamienną donicą'),
          ('pergola', 'Pergola różana'), ('drzewko', 'Jabłoń z owocami'), ('grzadki', 'Grządki w plecionce 1.2'),
          ('kompost', 'Kompostownik')],
    '4': [('zywoplot', 'Żywopłot strzyżony, moduł 8'), ('klomb', 'Klomb z donicą i malwami'),
          ('pergola', 'Pergola różana'), ('drzewko', 'Jabłoń z owocami'), ('grzadki', 'Grządki w plecionce 1.2'),
          ('kompost', 'Kompostownik')],
    '5': [('zywoplot', 'Żywopłot strzyżony, moduł 8'), ('klomb', 'Klomb z donicą i malwami'),
          ('pergola', 'Pergola różana'), ('drzewko', 'Jabłoń z owocami'), ('grzadki', 'Grządki w plecionce z wikliny'),
          ('kompost', 'Kompostownik')],
}[V]
TITLE = {'1': 'miasto.ogrody v1 · ogród przydomowy (plecionka, drewno)',
         '2': 'miasto.ogrody v2 · ogród ziołowy w kamiennych murkach',
         '3': 'miasto.ogrody v3 · ogród przydomowy z pergolą różaną (drewno, plecionka)',
         '4': 'miasto.ogrody v4 · ogród przydomowy: szorstki żywopłot, plecionka, darń',
         '5': 'miasto.ogrody v5 · ogród przydomowy: oliwkowa darń, strzyżony żywopłot, wiklina'}[V]


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def fit(im, w, h):
    iw, ih = im.size
    if iw / ih > w / h:
        tw = int(ih * w / h)
        im = im.crop(((iw - tw) // 2, 0, (iw - tw) // 2 + tw, ih))
    else:
        th = int(iw * h / w)
        im = im.crop((0, (ih - th) // 2, iw, (ih - th) // 2 + th))
    return im.resize((w, h), Image.LANCZOS)


# grid of close-ups
CW, CH = 1280 // 3, 400
grid = Image.new('RGB', (1280, 800), (22, 28, 42))
d = ImageDraw.Draw(grid)
for i, (key, label) in enumerate(NAMES):
    im = fit(Image.open(os.path.join(HERE, 'cells', 'v%s_%s.png' % (V, key))).convert('RGB'), CW - 4, CH - 4)
    x, y = (i % 3) * CW + 2, (i // 3) * CH + 2
    grid.paste(im, (x, y))
    d.rectangle((x, y + CH - 4 - 36, x + CW - 4, y + CH - 4), fill=(18, 22, 34))
    d.text((x + 10, y + CH - 4 - 32), '%d. %s' % (i + 1, label), fill=(255, 196, 120), font=font(20))
grid.save(os.path.join(HERE, 'v%s_3.png' % V))

card = Image.new('RGB', (1280, 1080), (22, 28, 42))
card.paste(fit(Image.open(os.path.join(HERE, 'v%s_1.png' % V)).convert('RGB'), 1280, 680), (0, 0))
card.paste(fit(Image.open(os.path.join(HERE, 'v%s_2.png' % V)).convert('RGB'), 638, 398), (0, 681))
card.paste(fit(grid, 638, 398), (642, 681))
d = ImageDraw.Draw(card)
d.rectangle((0, 0, 1280, 40), fill=(18, 22, 34))
d.text((16, 8), TITLE, fill=(230, 214, 180), font=font(22))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
