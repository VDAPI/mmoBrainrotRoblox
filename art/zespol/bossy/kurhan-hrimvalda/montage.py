# Karta-montaż 1280x1838 z ośmiu renderów: python3 montage.py v3
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v1'
val = dict(p.split('=') for p in open(os.path.join(HERE, V + '_stats.txt')).readline().split() if '=' in p)
BG = (12, 18, 28)
im = [Image.open(os.path.join(HERE, f'{V}_{i}.jpg')).convert('RGB') for i in range(1, 9)]
M = Image.new('RGB', (1280, 1838), BG)
M.paste(im[1], (0, 40))                                                      # the way in, large
for k, (x, y) in {0: (0, 768), 4: (644, 768), 5: (0, 1126), 2: (644, 1126)}.items():
    M.paste(im[k].resize((636, 358), Image.LANCZOS).crop((0, 0, 636, 350)), (x, y))
for k, x, cx in ((3, 0, 0.5), (6, 428, 0.54), (7, 856, 0.5)):                 # three narrow ones
    w = 424 if x == 856 else 420
    c = int(cx * 640 - w / 2)
    M.paste(im[k].resize((640, 360), Image.LANCZOS).crop((c, 0, c + w, 354)), (x, 1484))
d = ImageDraw.Draw(M)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
fb, fs = ImageFont.truetype(F + '-Bold.ttf', 20), ImageFont.truetype(F + '.ttf', 15)
n = f"{int(val['placed']):,}".replace(',', ' ')
d.text((14, 9), f'Kurhan Hrimvalda  {V}', font=fb, fill=(226, 238, 246))
d.text((290, 12), f"boss świata, poziom 100 · korona z tronów martwych królów, 216 studów · {n} trójkątów, {val['scene_parts']} części, 10 lamp",
       font=fs, fill=(160, 182, 198))
for x, y, t in ((10, 50, '1  z oczu gracza w głównym wejściu (Hrimvald 68 studów)'), (10, 776, '2  droga znad jeziora, 460 studów: cała korona'),
                (654, 776, '3  boczne wejście, grupa 10 graczy'), (10, 1134, '4  ta sama droga, 326 studów'), (654, 1134, '5  z góry, próbne kręgi ciosów'),
                (10, 1492, '6  brama kurhanu i pęknięte wieko'), (438, 1492, '7  plecy tronu przy wejściu'), (866, 1492, '8  zamarznięty hołdownik')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=BG)
    d.text((x, y), t, font=fs, fill=(226, 238, 246))
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, f'{V}_karta.jpg')
M.save(out, quality=90)
