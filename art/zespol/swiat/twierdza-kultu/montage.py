# Montaż v01 z renderów: python3 montage.py
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 800, 500
TILES = [('1', '1  brama od strony drogi (postać gracza: 5 st.)'), ('6', '2  całość z lotu ptaka'), ('2', '3  dziedziniec 1: plac palisady'),
         ('3', '4  dziedziniec 2: fioletowy ogień'), ('4', '5  dziedziniec 3 i donżon'), ('7', '6  miejsce Elity'),
         ('8', '7  namioty'), ('5', '8  z góry')]
M = Image.new('RGB', (2 * W, 4 * H + 44), (16, 14, 24))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
d.text((14, 9), 'Twierdza Kultu  v01', font=fb, fill=(236, 228, 250))
d.text((290, 14), 'Mroczny Bór, teren drużynowy 35–40 · 311 × 392 st. · donżon 201 st. · 4 pliki, 69 621 trójkątów', font=fs, fill=(186, 174, 210))
for i, (k, t) in enumerate(TILES):
    x, y = (i % 2) * W, 44 + (i // 2) * H
    M.paste(Image.open(os.path.join(HERE, 'v01_%s.png' % k)).convert('RGB').resize((W, H), Image.LANCZOS), (x, y))
    w = d.textlength(t, font=fs)
    d.rectangle((x + 6, y + 6, x + w + 18, y + 30), fill=(16, 14, 24))
    d.text((x + 12, y + 8), t, font=fs, fill=(236, 228, 250))
M.save(os.path.join(HERE, 'v01_montaz.png'))
