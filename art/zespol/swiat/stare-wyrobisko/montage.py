# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01 "23 468"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
top = 100 if V == 'v01' else 60
M.paste(im[1].crop((0, top, 1280, top + 640)), (0, 40))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[4].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Stare Wyrobisko  {V}', font=fb, fill=(230, 236, 250))
SUB = ('3 tarasy po 7 st.' if V == 'v01' else '4 tarasy po 8 st. + urwisko, krawędź 44–49')
d.text((262, 12), f'Szepczące Łąki · kamieniołom (kobold-górnicy) · 140 × 140 st., {SUB} · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  trzy czwarte z góry: podkowa tarasów, sztolnia, plac' if V == 'v01' else
                 '1  trzy czwarte z góry: tarasy, urwisko z nawisami, strumyk, plac'),
                (10, 690, '2  od południowego wschodu: chata przy wylocie'),
                (650, 690, '3  z oczu gracza na drodze (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
