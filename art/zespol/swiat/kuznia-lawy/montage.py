# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0]
BG = (16, 15, 22)
im = [Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3)]
M = Image.new('RGB', (1280, 1080), BG)
M.paste(im[0].crop((0, 100, 1280, 740)), (0, 40))
M.paste(im[1].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Kuźnia przy Lawie  {V}', font=fb, fill=(240, 226, 206))
d.text((300, 12), f'Spalone Pustkowia (45–70) · expowisko golemów ognia · 146 × 141 st. · {int(TRIS):,} tri'
       .replace(',', ' '), font=fs, fill=(196, 180, 166))
for x, y, t in ((10, 50, '1  trzy czwarte z góry (kamera gry)'), (10, 690, '2  od południowego wschodu: tory i tygiel'),
                (650, 690, '3  z oczu gracza na drodze dojazdowej (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=BG)
    d.text((x, y), t, font=fs, fill=(240, 226, 206))
d.line((640, 680, 640, 1080), fill=BG, width=3)
d.line((0, 680, 1280, 680), fill=BG, width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
