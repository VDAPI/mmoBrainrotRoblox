# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01 "15 001" "134 × 131 st."
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
FOOT = sys.argv[3] if len(sys.argv) > 3 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 85, 1280, 725)), (0, 40))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[4].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Kryształy Zamarzniętego Jeziora  {V}', font=fb, fill=(230, 236, 250))
d.text((500, 12), f'Lodowe Szczyty (82–90), dom lodowych żywiołaków · {FOOT}, wys. 76 st. · {TRIS} tri',
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  trzy czwarte od wejścia (postacie, żywiołaki z oczami i mamut tylko dla skali)'), (10, 690, '2  kamera gry: plac, pętla po krach, kuter w lodzie, dziób widokowy'),
                (650, 690, '3  z oczu gracza na dojściu od brzegu (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
