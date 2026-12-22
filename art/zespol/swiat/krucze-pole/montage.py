# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
INFO = 'Szepczące Łąki (8–12) · wrony, dziki, bandyci · 131 × 127 st., wys. 76 · 29 627 tri'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (2, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[4].crop((0, 80, 1280, 720)), (0, 40))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Krucze Pole  {V}', font=fb, fill=(230, 236, 250))
d.text((290, 12), INFO, font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  z oczu gracza na drodze: brama, strachy, martwy dąb z gniazdami'), (10, 690, '2  kamera gry: plac, pasy zboża, strachy, baszta'),
                (650, 690, '3  na placu: skała z dębem, rampa, baszta (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
