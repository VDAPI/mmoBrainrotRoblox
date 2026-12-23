# Montaż 1280x1080 z trzech renderów v02 (karta odbioru): python3 montage_v02.py "29 756"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TRIS = sys.argv[1] if len(sys.argv) > 1 else '29 756'
im = {i: Image.open(os.path.join(HERE, f'v02_{i}.png')).convert('RGB') for i in (1, 5, 3)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 60, 1280, 700)), (0, 40))
M.paste(im[5].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), 'Stara Sztolnia  v02', font=fb, fill=(230, 236, 250))
d.text((236, 12), f'skrót Łąki → Pustkowia (od 45) · hala powiększona: średnica 84, wys. 42 st. (było 48 / 24) · koło 50 st. · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  cała hala od strony Łąk: koło w szybie z żarem, wieża windy, tory na trzech poziomach'),
                (10, 690, '2  kryształowa ściana, skład zwisa z urwanego mostu'),
                (650, 690, '3  od strony Pustkowi: koło i wilgotna ściana Łąk')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
d.line((0, 680, 1280, 680), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, 'v02_montaz.png'))
print('ok')
