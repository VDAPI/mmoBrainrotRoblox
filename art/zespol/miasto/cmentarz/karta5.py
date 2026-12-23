"""v5_karta.jpg 1280x1080: the whole graveyard with a plan in the corner (v3's lot on the new one), gate and mausoleum below."""
import os
from PIL import Image, ImageDraw, ImageFont
import uklad5 as U
HERE = os.path.dirname(os.path.abspath(__file__))
F = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = lambda s: Image.open(os.path.join(HERE, f'v5_{s}.png')).convert('RGB')
card = Image.new('RGB', (1280, 1080), (20, 24, 36))
card.paste(im(1).crop((0, 80, 1280, 746)), (0, 0))
for i, s in enumerate((2, 3)):
    card.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
# plan, north up, drawn at 3x
k, pw, ph = 3, 316, 262
pl = Image.new('RGB', (pw * k, ph * k), (20, 24, 36))
d = ImageDraw.Draw(pl)
m = 2.62 * k
P = lambda x, y: ((x + 54.5) * m + 15 * k, (48.2 - y) * m + 40 * k)
q = lambda poly: [P(x, y) for x, y in poly.exterior.coords]
d.polygon([P(*p) for p in U.OUT], fill=(74, 98, 62))
for _, p, w in U.PATHS:
    d.polygon(q(U.LineString(p).buffer(w / 2, cap_style=2)), fill=(140, 132, 122))
for x, y, r in U.PLAZA:
    d.polygon(q(U.Point(x, y).buffer(r)), fill=(140, 132, 122))
for i in U.layout():
    if i[0] not in ('mur', 'naroznik', 'brama', 'latarnia'):
        c = {'drzewo': (44, 66, 41), 'cis': (44, 66, 41)}.get(i[0], (206, 200, 186))
        d.polygon(q(U.Point(i[1], i[2]).buffer(5.5) if i[0] == 'drzewo' else U.fp(i)), fill=c)
d.line([P(*p) for p in U.OUT + U.OUT[:2]], fill=(236, 226, 206), width=3 * k, joint='curve')
old = [P(x - U.CX, U.CZ - z) for x, z in U.OLD]
d.line(old + old[:2], fill=(255, 150, 60), width=3 * k, joint='curve')
d.text((15 * k, 9 * k), '1,8 raza większy', fill=(236, 226, 206), font=F(20 * k, '-Bold'))
d.text((15 * k, 42 * k), 'v5: 109 x 44 + aleja urn', fill=(236, 226, 206), font=F(12 * k))
d.text((15 * k, 60 * k), 'v3: 72 x 40', fill=(255, 150, 60), font=F(12 * k))
card.paste(pl.resize((pw, ph), Image.LANCZOS), (0, 404))
d = ImageDraw.Draw(card)
d.text((12, 673), 'cmentarz v5   1,8 raza większy: stary dąb, mauzoleum, aleja urn, 82 groby', fill=(230, 220, 200), font=F(18))
d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
card.save(os.path.join(HERE, 'v5_karta.jpg'), quality=91)
