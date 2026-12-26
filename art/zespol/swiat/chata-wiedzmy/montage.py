# Montaż czterech widoków z widoki.py (karta odbioru): python3 montage.py "31 706"
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TRIS = sys.argv[1] if len(sys.argv) > 1 else '?'
VIEWS = [('1_wejscie', '1  wejście pod powaloną wierzbą (postać 5 st.)'), ('2_plac', '2  plac wiedźm i wielki kocioł'),
         ('3_elita', '3  miejsce Elity: krąg Trzech Sióstr'), ('4_z_gory', '4  z góry')]
W, H = 800, 500
M = Image.new('RGB', (W * 2, H * 2 + 40), (16, 20, 34))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), 'Chata Wiedźmy  v03', font=fb, fill=(230, 236, 250))
d.text((262, 12), f'Mroczny Bór, Wiedźmie Moczary · w grze 188 × 134 st., wys. 73 · {TRIS} tri', font=fs, fill=(170, 182, 210))
for i, (name, t) in enumerate(VIEWS):
    x, y = i % 2 * W, 40 + i // 2 * H
    M.paste(Image.open(os.path.join(HERE, f'v03_{name}.png')).convert('RGB').resize((W, H), Image.LANCZOS), (x, y))
    d.rectangle((x + 6, y + 6, x + 18 + d.textlength(t, font=fs), y + 29), fill=(16, 20, 34))
    d.text((x + 12, y + 9), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, 'v03_montaz.png'))
