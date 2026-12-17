# Montaż 1280x1080 z trzech renderów: python3 montage.py v01
import os
import sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0]
im = [Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3)]
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[0].crop((0, 60, 1280, 700)), (0, 40))
M.paste(im[1].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Lodowa Strażnica  {V}', font=fb, fill=(230, 236, 250))
d.text((300, 12), f'Lodowe Szczyty (70–100) · ruina twierdzy na grani · ok. 72 studów · {int(TRIS):,} tri'.replace(',', ' '),
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  podejście drogą po grani'), (10, 690, '2  trzy czwarte (wodospad, zawalona wieża)'),
                (650, 690, '3  brama z oczu gracza (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
