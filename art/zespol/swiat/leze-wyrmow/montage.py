# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py [v02]
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
OUT = sys.argv[2] if len(sys.argv) > 2 else HERE
TRIS = int(open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0])
im = {i: Image.open(os.path.join(OUT, f'{V}_{i}.png')).convert('RGB').resize((1280, 800), Image.LANCZOS) for i in (1, 2, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 60, 1280, 700)), (0, 40))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)


def label(x, y, t):
    d.rectangle((x - 4, y - 3, x + d.textlength(t, font=fs) + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))


d.text((14, 9), f'Leże Lodowych Wyrmów  {V}', font=fb, fill=(230, 236, 250))
d.text((378, 12), f'Lodowe Szczyty, poziomy 94–100 · 265 × 257 st., do 156 wys. · {TRIS // 1000} {TRIS % 1000:03d} tri', font=fs, fill=(170, 182, 210))
label(10, 50, '1  od strony drogi: postać gracza (czerwona) ma 5 studów')
for k, (i, w, cut, t) in enumerate(((2, 480, (0, 1012), '2  z oczu gracza na placu'), (4, 398, (190, 1029), '3  schody tarasu smoczych'), (3, 398, (270, 1109), '4  z góry'))):
    x = (0, 483, 884)[k]
    a, b = cut
    h = 397
    q = im[i].crop((a, 0, b, 800))
    q = q.resize((round(h * q.width / 800), h), Image.LANCZOS).crop((0, 0, w, h))
    M.paste(q, (x, 683))
    label(x + 8, 1054, t)
M.save(os.path.join(OUT, f'{V}_montaz.png'))
print('ok')
