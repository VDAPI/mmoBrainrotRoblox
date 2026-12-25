# Montaż 1280x1080 z pięciu renderów (karta odbioru): python3 montage.py v02 "31 964"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in range(1, 6)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
d = ImageDraw.Draw(M)
M.paste(im[1].crop((0, 150, 1280, 710)), (0, 40))
W, H = 638, 238
for i, (k, x, y) in enumerate(((3, 0, 602), (4, 642, 602), (5, 0, 842), (2, 642, 842))):
    q = im[k].resize((W, round(W * 800 / 1280)), Image.LANCZOS)
    top = (q.height - H) // 2
    M.paste(q.crop((0, top, W, top + H)), (x, y))
d.text((14, 9), f'Wiszący Most  {V}', font=fb, fill=(230, 236, 250))
d.text((240, 12), f'Mroczny Bór → Spalone Pustkowia · 117 × 162 st., przepaść 48 st. · {TRIS} tri · czerwony gracz: 5 st.', font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 48, 'droga z Boru: strażnicy, lina przechodzi w łańcuch'), (10, 608, 'obronny plac na iglicy'), (652, 608, 'taras Pustkowi, miejsce elity'),
                (10, 848, 'przez poręcz w dół: lawa, żmij, stary most'), (652, 848, 'z góry (ściany kanionu przycięte)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 18), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
