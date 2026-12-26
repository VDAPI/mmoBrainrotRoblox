"""Contact sheet of the renders in the world's scale (pokaz.py): two columns, a caption on each.
    python3 montage.py [v03]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v03'
SHOTS = [(1, 'wejście, oczy gracza (czerwona postać: 5 st. po skali)'), (2, 'plac'), (3, 'miejsce Elity: tron wodza i krąg kłów'),
         (4, 'z góry'), (5, 'wyspa: totem, kocioł, dom wodza'), (12, 'chata na wpół zatopiona')]
W, H = 960, 600
out = Image.new('RGB', (2 * W, 3 * H))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except OSError:
    f = ImageFont.load_default()
for k, (n, txt) in enumerate(SHOTS):
    x, y = (k % 2) * W, (k // 2) * H
    out.paste(Image.open(os.path.join(HERE, '%s_%d.png' % (VER, n))).convert('RGB').resize((W, H), Image.LANCZOS), (x, y))
    d.text((x + 13, y + 11), '%d  %s' % (k + 1, txt), font=f, fill=(0, 0, 0))
    d.text((x + 12, y + 10), '%d  %s' % (k + 1, txt), font=f, fill=(244, 220, 170))
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
