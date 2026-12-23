# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01 "25 623"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '25 623'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 90, 1280, 730)), (0, 40))
M.paste(im[4].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Stara Sztolnia  {V}', font=fb, fill=(230, 236, 250))
d.text((232, 12), f'skrót Łąki → Pustkowia (od 45) · wnętrze prawdziwej hali: średnica 48, wys. 24 st. · koło 30 st. · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  hala kołowrotu od strony Łąk: koło w szybie z żarem, zerwany most, zawał ze światłem'),
                (10, 690, '2  z oczu gracza: wejście tunelem z Łąk'),
                (650, 690, '3  od strony Pustkowi: chata na palach, wykolejone wózki')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
d.line((0, 680, 1280, 680), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
