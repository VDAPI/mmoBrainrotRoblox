"""Montage 1280x1080 of the three renders: approach (top, 1280x720 crop), 3/4 and player height (640x360 each).
    python3 montage.py [v01]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
im = [Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3)]
out = Image.new('RGB', (1280, 1080), (14, 18, 32))
out.paste(im[0].crop((0, 40, 1280, 760)), (0, 0))
for k, src in enumerate(im[1:]):
    t = src.crop((0, 40, 1280, 760)).resize((638, 359), Image.LANCZOS)
    out.paste(t, (k * 642, 721))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except OSError:
    f = ImageFont.load_default()
FOOT = os.environ.get('FOOT', 'ok. 105 × 100 st.')
labels = [((12, 10), '1  Wioska Trolli na Bagnie %s – podejście z brzegu (postać 5 st. na kładce)' % VER),
          ((12, 731), '2  3/4 z góry (kamera gry), 7 chat'),
          ((654, 731), '3  plac z kotłem, oczy gracza (postać 5 st.)')]
if VER != 'v01':
    labels.append(((12, 36), 'zasięg: %s (v01: 78 × 65)' % FOOT))
for (x, y), txt in labels:
    d.text((x + 1, y + 1), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=(244, 220, 170))
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
