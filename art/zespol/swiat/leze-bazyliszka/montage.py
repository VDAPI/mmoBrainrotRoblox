# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v02
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
INFO = 'Szlak Popiołu, Spalone Pustkowia (61–69) · bazyliszki, wywerny · 173 × 201 st. w świecie, wys. 83 · 30 136 tri'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 3, 4)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 80, 1280, 720)), (0, 40))
M.paste(im[4].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Leże Bazyliszka  {V}', font=fb, fill=(230, 236, 250))
d.text((290, 12), INFO, font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  wejście: podwórze, scena Elity, kamienny wąż na murze'), (10, 690, '2  z góry: podwórze, scena, tarasy, wylinka'),
                (650, 690, '3  scena Elity i paszcza (postać 5 st.)')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
