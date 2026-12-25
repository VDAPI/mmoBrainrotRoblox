# Montaż 1280x1080 z czterech renderów (karta odbioru): python3 montage.py v02 "30 500"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 90, 1280, 770)), (0, 40))
for k, i in enumerate((2, 3, 4)):
    M.paste(im[i].resize((576, 360), Image.LANCZOS).crop((75, 0, 501, 360)), (k * 427, 720))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
d.text((14, 9), f'Gawra Czarnych Niedźwiedzi  {V}', font=fb, fill=(230, 236, 250))
d.text((404, 13), f'Mroczny Bór (21–27) · w grze ×1.7 · czerwony gracz 5 st. (tylko na renderach) · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  od drogi: wydrążony olbrzym, barć, leże Elity, wodospad'),
                (8, 728, '2  z placu: pień, przez który się przechodzi'), (435, 728, '3  otwarte leże Elity'), (862, 728, '4  z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 18), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
for x in (426, 853):
    d.line((x, 720, x, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('MONTAGE ok')
