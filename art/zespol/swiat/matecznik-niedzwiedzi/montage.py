# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01 "24 848"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (2, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[2].crop((0, 40, 1280, 680)), (0, 40))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[4].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Niedźwiedzi Jar  {V}', font=fb, fill=(230, 236, 250))
d.text((262, 12), f'Szepczące Łąki (16–20) · 139 × 132 st., klify 45–62 st., wodospad 41 st. · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  jar od wejścia: wodospad, gawra, Jaskinia Mchów, dąb z miodem, most z pnia'),
                (10, 690, '2  z placu: gawra pod nawisem i wodospad'),
                (650, 690, '3  z oczu gracza na drodze (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('MONTAGE ok')
