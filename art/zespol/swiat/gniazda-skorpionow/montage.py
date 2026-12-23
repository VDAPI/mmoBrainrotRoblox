# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage.py v01 "25 134" "138 × 133 st."
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
FOOT = sys.argv[3] if len(sys.argv) > 3 else '?'
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3)}
M = Image.new('RGB', (1280, 1080), (24, 18, 22))
M.paste(im[3].crop((0, 110, 1280, 750)), (0, 40))
M.paste(im[1].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Gniazda Skorpionów  {V}', font=fb, fill=(246, 232, 214))
d.text((320, 12), f'Wydmy Skorpionów, Spalone Pustkowia (55–63) · {FOOT}, skały do 63 st. · {TRIS} tri', font=fs, fill=(208, 186, 164))
for x, y, t in ((10, 50, '1  w niecce: zrzucony pancerz z kleszczami jak łuk (żywe skorpiony i postać tylko dla skali)'),
                (10, 690, '2  trzy czwarte znad drogi do obozu'), (650, 690, '3  kamera gry: niecka z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(24, 18, 22))
    d.text((x, y), t, font=fs, fill=(246, 232, 214))
d.line((640, 680, 640, 1080), fill=(24, 18, 22), width=3)
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
