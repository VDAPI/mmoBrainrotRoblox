# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py v02
import os
import sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0]
im = [Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[0].crop((0, 14, 1280, 784)), (0, 36))
for k in range(3):
    M.paste(im[k + 1].resize((427, 267), Image.LANCZOS), (k * 427, 810))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
d.text((14, 7), f'Lodowa Strażnica  {V}', font=fb, fill=(230, 236, 250))
d.text((372, 10), 'Lodowe Szczyty (70–100) · 198 × 163 studów w grze · ' + f'{int(TRIS):,} trójkątów'.replace(',', ' '),
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 46, 'z drogi (czerwona postać = gracz)'), (8, 816, 'za donżonem: miejsce elity'), (435, 816, 'plac z zamarzniętymi rycerzami'), (862, 816, 'z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 18), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
