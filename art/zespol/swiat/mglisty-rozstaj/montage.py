# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py v02 "31 933"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 0, 1280, 772)), (0, 40))
for k, i in enumerate((2, 3, 4)):
    M.paste(im[i].resize((426, 266), Image.LANCZOS), (k * 427, 814))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
d.text((14, 9), f'Mglisty Rozstaj  {V}', font=fb, fill=(230, 236, 250))
d.text((262, 12), f'Mroczny Bór · Kamienny Przewodnik (47 st.) na skrzyżowaniu, podwórze kultystów za kręgiem · {TRIS} trójkątów',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  ze wschodniej drogi (czerwona postać: gracz, 5 st.)'), (8, 822, '2  na skrzyżowaniu'),
                (435, 822, '3  miejsce Elity i tron'), (862, 822, '4  z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
