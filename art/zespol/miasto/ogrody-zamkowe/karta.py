"""python3 karta.py <ver>: vN_1..3.png -> vN_karta.jpg 1280 x 1080 (big render on top, two small ones below)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
H, v = os.path.dirname(os.path.abspath(__file__)), sys.argv[1]
T = {'1': 'v1 · kamienny lew, zegar na balasku, kula i spirala', '2': 'v2 · jeleń z brązu, pochyły zegar, dwie kule i stopnie',
     '3': 'v3 · jeleń ze śniedzią, winorośl z przewężeniami, ciemniejsza rabata'}
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
o = Image.new('RGB', (1280, 1080), '#12182A')
im = [Image.open(os.path.join(H, f'v{v}_{k}.png')).convert('RGB') for k in (1, 2, 3)]
o.paste(im[0].resize((1280, 800), Image.LANCZOS).crop((0, 60, 1280, 700)), (0, 40))
for k in (1, 2):
    o.paste(im[k].resize((638, 399), Image.LANCZOS).crop((0, 0, 638, 398)), ((k - 1) * 642, 682))
d = ImageDraw.Draw(o)
d.text((16, 8), 'Ogrody zamkowe ' + T[v], font=F(20), fill='#EAD9B0')
for x, t in ((10, 'Winnica i zioła przy chacie'), (652, 'Wszystkie modele (postać 5 studów)')):
    w = d.textlength(t, font=F(14))
    d.rectangle((x - 4, 1052, x + w + 6, 1074), fill='#12182A')
    d.text((x, 1055), t, font=F(14), fill='#FFC673')
o.save(os.path.join(H, f'v{v}_karta.jpg'), quality=90)
