# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py v02 "33 000"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 14, 1280, 786)), (0, 0))
for k, i in enumerate((2, 3, 4)):
    M.paste(im[i].resize((424, 265), Image.LANCZOS), (k * 428, 776))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
for x, y, t, f in ((0, 0, f'Latarnia na Cyplu {V}  ·  od drogi (czerwona postać: gracz 5 st.)  ·  {TRIS} trójkątów', fb),
                   (0, 776, 'plac i wieża', fs), (428, 776, 'podwórze latarnika', fs), (856, 776, 'z góry', fs)):
    w = d.textlength(t, font=f)
    d.rectangle((x, y, x + w + 14, y + f.size + 11), fill=(12, 15, 26))
    d.text((x + 7, y + 5), t, font=f, fill=(236, 240, 250))
d.text((10, 1050), 'Brama ze szczęk wieloryba, schody i bruk do drzwi, warsztat lamp, skład oliwy, dzwon; po schodach wokół baszty wchodzi się na balkon.',
       font=fs, fill=(200, 208, 226))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
