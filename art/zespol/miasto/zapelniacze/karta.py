"""Montage card for miasto.zapelniacze: 4 x 2 grid of the scene renders with names (1920 x 1080).

    python3 art/zespol/miasto/zapelniacze/karta.py 1|2|3
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else '1'
NAMES = {
    '1': [('ogrodek', 'Ogródek ze strachem'), ('studnia', 'Studnia na korbę'), ('pranie', 'Sznury z praniem'),
          ('drewno', 'Stos drewna z pniakiem'), ('woz', 'Wóz z sianem'), ('kram', 'Kram zamknięty'),
          ('latarnia', 'Kamienna latarnia'), ('lipa', 'Ławka pod lipą')],
    '2': [('pasieka', 'Pasieka'), ('golebnik', 'Gołębnik'), ('deszczowka', 'Beczki z deszczówką'),
          ('koziol', 'Kozioł z piłą'), ('kwiaty', 'Stragan z kwiatami'), ('warsztat', 'Warsztat pod chmurą'),
          ('ognisko', 'Ognisko z kociołkiem'), ('kurnik', 'Kurnik z wybiegiem')],
    '3': [('studnia', 'Studnia na korbę'), ('pranie', 'Sznury z praniem'), ('drewno', 'Stos drewna z pniakiem'),
          ('ogrodek', 'Ogródek ze strachem'), ('woz', 'Wóz z sianem'), ('golebnik', 'Gołębnik'),
          ('warsztat', 'Warsztat pod płótnem'), ('kurnik', 'Kurnik z wybiegiem')],
}[V]
W, H, TOP = 1920, 1080, 56
CW, CH = W // 4, (H - TOP) // 2


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


card = Image.new('RGB', (W, H), (22, 28, 42))
d = ImageDraw.Draw(card)
d.text((24, 12), 'miasto.zapelniacze v%s  ·  8 scenek do pustych miejsc (podstawa ≤ 12×12 st., ≤ 1500 tr.)' % V,
       fill=(230, 214, 180), font=font(26))
for i, (key, label) in enumerate(NAMES):
    im = Image.open(os.path.join(HERE, 'cells', 'v%s_%s.png' % (V, key))).convert('RGB')
    # crop to the cell aspect, then scale
    iw, ih = im.size
    tw = int(ih * CW / CH)
    if tw <= iw:
        im = im.crop(((iw - tw) // 2, 0, (iw - tw) // 2 + tw, ih))
    im = im.resize((CW - 6, CH - 6), Image.LANCZOS)
    x, y = (i % 4) * CW + 3, TOP + (i // 4) * CH + 3
    card.paste(im, (x, y))
    d.rectangle((x, y + CH - 6 - 44, x + CW - 6, y + CH - 6), fill=(18, 22, 34))
    d.text((x + 12, y + CH - 6 - 40), '%d. %s' % (i + 1, label), fill=(255, 196, 120), font=font(24))
out = os.path.join(HERE, 'v%s_karta.jpg' % V)
card.save(out, quality=90)
print(out)
