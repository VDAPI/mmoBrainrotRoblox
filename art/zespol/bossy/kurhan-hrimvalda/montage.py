# Karta-montaż 1280x1440 z czterech renderów: python3 montage.py v1
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v1'
val = dict(p.split('=') for p in open(os.path.join(HERE, V + '_stats.txt')).readline().split() if '=' in p)
BG = (12, 18, 28)
im = [Image.open(os.path.join(HERE, f'{V}_{i}.jpg')).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1440), BG)
M.paste(im[1], (0, 40))                                                      # the way in, large
M.paste(im[0].crop((0, 0, 1280, 660)).resize((620, 320), Image.LANCZOS), (0, 768))
M.paste(im[2].crop((0, 0, 1280, 660)).resize((620, 320), Image.LANCZOS), (0, 1096))
M.paste(im[3].crop((290, 0, 1023, 720)).resize((652, 641), Image.LANCZOS), (628, 768))
d = ImageDraw.Draw(M)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
fb, fs = ImageFont.truetype(F + '-Bold.ttf', 20), ImageFont.truetype(F + '.ttf', 15)
n = f"{int(val['placed']):,}".replace(',', ' ')
d.text((14, 9), f'Kurhan Hrimvalda  {V}', font=fb, fill=(226, 238, 246))
d.text((290, 12), f"boss świata, poziom 100 · korona z tronów martwych królów, 190 studów · {n} trójkątów, {val['scene_parts']} części, 10 lamp",
       font=fs, fill=(160, 182, 198))
for x, y, t in ((10, 50, '1  z oczu gracza w głównym wejściu (Hrimvald 68 studów)'), (10, 776, '2  z daleka, drogą znad jeziora'),
                (10, 1104, '3  z góry, próbne kręgi ciosów'), (638, 776, '4  pęknięte wieko i brama kurhanu')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=BG)
    d.text((x, y), t, font=fs, fill=(226, 238, 246))
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, f'{V}_karta.jpg')
M.save(out, quality=90)
