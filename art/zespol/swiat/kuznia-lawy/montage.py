# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py v02
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0]
BG = (16, 15, 22)
im = [Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1080), BG)
M.paste(im[0].crop((0, 110, 1280, 800)), (0, 40))
for k in (1, 2, 3):
    t = im[k].resize((550, 344), Image.LANCZOS).crop((63, 0, 487, 344))
    M.paste(t, ((k - 1) * 428, 734))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Kuźnia przy Lawie  {V}', font=fb, fill=(240, 226, 206))
d.text((300, 12), f'Spalone Pustkowia (45–70) · siedziba golemów ognia · w grze 178 × 189 × 88 studów · {int(TRIS):,} tri'
       .replace(',', ' '), font=fs, fill=(196, 180, 166))
for x, y, t in ((10, 50, '1  z drogi (czerwony gracz: 5 studów)'), (10, 742, '2  miejsce Elity: żelazna odlewnia'),
                (438, 742, '3  kowadło przed Wielkim Piecem'), (866, 742, '4  z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=BG)
    d.text((x, y), t, font=fs, fill=(240, 226, 206))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
