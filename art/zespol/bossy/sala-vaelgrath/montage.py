# Montaż 1280x1440 z czterech renderów: python3 montage.py v1
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v1'
ST = open(os.path.join(HERE, V + '_stats.txt')).readline()
val = dict(p.split('=') for p in ST.split() if '=' in p)
BG = (12, 18, 28)
im = [Image.open(os.path.join(HERE, f'{V}_{i}.jpg')).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1440), BG)
M.paste(im[0], (0, 40))
M.paste(im[1].crop((0, 60, 1280, 720)).resize((620, 320), Image.LANCZOS), (0, 768))
M.paste(im[2].crop((0, 60, 1280, 720)).resize((620, 320), Image.LANCZOS), (0, 1096))
M.paste(im[3].crop((170, 0, 907, 720)).resize((656, 641), Image.LANCZOS).crop((0, 0, 652, 641)), (628, 768))
d = ImageDraw.Draw(M)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
fb, fs = ImageFont.truetype(F + '-Bold.ttf', 20), ImageFont.truetype(F + '.ttf', 15)
d.text((14, 9), f'Leże Vaelgratha  {V}', font=fb, fill=(226, 238, 246))
d.text((290, 12), f"finał gry, poziom 100 · walka w żebrach smoka-przodka · {int(val['placed']):,} trójkątów, {val.get('scene_parts', '?')} części, 10 lamp".replace(f"{int(val['placed']):,}", f"{int(val['placed']):,}".replace(',', ' ')),
       font=fs, fill=(160, 182, 198))
for x, y, t in ((10, 50, '1  z oczu gracza przy wejściu: Vaelgrath czeka w szczęce przodka'), (10, 776, '2  kamera walki, próbne kręgi ciosów'),
                (10, 1104, '3  półlot nad wejściem'), (638, 776, '4  gniazdo z jajami w szczęce')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=BG)
    d.text((x, y), t, font=fs, fill=(226, 238, 246))
M.save(os.path.join(HERE, f'{V}_karta.jpg'), quality=90)
