# Montaż v01 z renderów: python3 montage.py
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 800, 500
TILES = [('1', '1  brama: dwa zamarznięte smoki (postać gracza: 5 st.)'), ('6', '2  całość z lotu ptaka'), ('2', '3  dziedziniec 1: ośnieżony plac ćwiczeń'),
         ('3', '4  dziedziniec 2: zamarznięta fontanna'), ('i', '5  dziedziniec 3: wielka sala bez dachu'), ('7', '6  miejsce Elity i lodowy tron'),
         ('4', '7  schody i donżon w koronie z lodu'), ('h', '8  boczny dziedziniec: rycerze w lodzie'), ('8', '9  dom straży'), ('5', '10  z góry')]
M = Image.new('RGB', (2 * W, 5 * H + 44), (14, 20, 32))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
d.text((14, 9), 'Lodowa Warownia  v01', font=fb, fill=(228, 240, 250))
d.text((310, 14), 'Lodowe Szczyty, teren drużynowy 90–95 · ok. 307 × 400 st. · donżon 186 st. · 4 pliki, 69 029 trójkątów', font=fs, fill=(170, 196, 220))
for i, (k, t) in enumerate(TILES):
    x, y = (i % 2) * W, 44 + (i // 2) * H
    M.paste(Image.open(os.path.join(HERE, 'v01_%s.png' % k)).convert('RGB').resize((W, H), Image.LANCZOS), (x, y))
    w = d.textlength(t, font=fs)
    d.rectangle((x + 6, y + 6, x + w + 18, y + 30), fill=(14, 20, 32))
    d.text((x + 12, y + 8), t, font=fs, fill=(228, 240, 250))
M.save(os.path.join(HERE, 'v01_montaz.png'))
