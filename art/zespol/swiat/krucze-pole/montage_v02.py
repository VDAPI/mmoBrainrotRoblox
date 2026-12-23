# Montaż 1280x1080 z trzech renderów (karta odbioru): python3 montage_v02.py
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
im = {i: Image.open(os.path.join(HERE, f'v02_{i}.png')).convert('RGB') for i in (1, 2, 3)}
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[1].crop((0, 88, 1280, 728)), (0, 40))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (0, 680))
M.paste(im[3].resize((640, 400), Image.LANCZOS), (640, 680))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), 'Krucze Pole  v02', font=fb, fill=(230, 236, 250))
d.text((250, 12), 'Szepczące Łąki (8–12) · 13 osobnych pól na ok. 280 × 225 st. (v01: 131 × 127)', font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  pola po obu stronach drogi, na prawdziwym terenie gry (postać 5 st.; wrony = potwory, nie część modelu)'),
                (10, 690, '2  z oczu gracza, w zbożu'), (650, 690, '3  z góry: rozrzucone pola, miedze, rowy, ścieżki')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
d.line((640, 680, 640, 1080), fill=(16, 20, 34), width=3)
M.save(os.path.join(HERE, 'v02_montaz.png'))
print('ok')
