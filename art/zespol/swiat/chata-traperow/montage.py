"""Montage 1920x1080: approach along the road and the player's eye on the ice (top row), the 3/4 game camera and a
description panel with the plan view and the footprint (bottom row).
    python3 montage.py [v01]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
st = open(os.path.join(HERE, 'stats.txt')).readline().split()
TRIS = int(st[1].split('=')[1])
bx = [float(v) for v in st[3].split('=')[1].split('..')]
by = [float(v) for v in st[4].split('=')[1].split('..')]
im = {i: Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3, 4)}
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
out.paste(im[1].resize((960, 600), Image.LANCZOS), (0, 0))
out.paste(im[3].resize((960, 600), Image.LANCZOS), (960, 0))
out.paste(im[2].resize((960, 600), Image.LANCZOS).crop((0, 60, 960, 540)), (0, 600))
# plan inset (orthographic, 176 studs across 1280 px, centred on Blender (0, -4); +Y = lake = up)
PW, PH = 400, 250
px0, py0 = 1920 - PW - 14, 1080 - PH - 14
out.paste(im[4].resize((PW, PH), Image.LANCZOS), (px0, py0))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
    fx = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
except OSError:
    f = fs = fx = ImageFont.load_default()


def label(x, y, txt, font=f, fill=(244, 220, 170)):
    d.text((x + 1, y + 1), txt, font=font, fill=(0, 0, 0))
    d.text((x, y), txt, font=font, fill=fill)


label(12, 10, '1  Obóz Traperów %s – podejście drogą od przystanku wozu' % VER)
label(972, 10, '3  oczy gracza na lodzie przy przeręblu (postać 5 st.)')
label(12, 610, '2  3/4 z kamery gry (od jeziora)')
d.line([(960, 0), (960, 1080)], fill=(14, 18, 32), width=3)
d.line([(0, 600), (1920, 600)], fill=(14, 18, 32), width=3)
s = PW / 176.0
cx, cy = px0 + PW / 2, py0 + PH / 2 - 4.0 * s
d.rectangle([cx + bx[0] * s, max(py0, cy - by[1] * s), cx + bx[1] * s, min(py0 + PH - 1, cy - by[0] * s)],
            outline=(244, 220, 170), width=1)
d.line([(cx + bx[0] * s, cy), (cx + bx[1] * s, cy)], fill=(170, 190, 220), width=1)
W, D = bx[1] - bx[0], by[1] - by[0]
label(px0, py0 - 20, 'plan · obrys ok. %.0f × %.0f st. (z lodem)' % (W, D), fx)
label(px0 + 6, py0 + PH - 20, 'linia = brzeg; u góry lód', fx, (170, 190, 220))
y = 622
lines = [
    ('Chata nad Zamarzniętym Jeziorem %s' % VER, f, (244, 220, 170)),
    ('Obóz Traperów, Lodowe Szczyty 70–100 (bezpieczny posterunek)', fs, (170, 220, 170)),
    ('• duża chata z bali: ganek z futrami, kamienny komin, skrzydło', fs, (214, 210, 200)),
    ('• 2 mniejsze chaty + spiżarnia na palach', fs, (214, 210, 200)),
    ('• suszarnia futer z obręczami, 3 budy psów, sanie, stosy drewna', fs, (214, 210, 200)),
    ('• wieża obserwacyjna na brzegu, sosny, schodki na lód', fs, (214, 210, 200)),
    ('• lód: 4 przeręble (stołek, wędka, chorągiewka, wiatrochron,', fs, (214, 210, 200)),
    ('   namiot ze skór), łódź wmarznięta w lód, pęknięcia, kry', fs, (214, 210, 200)),
    ('• wóz (znak z kołem), tablica ogłoszeń, ognisko, latarnie', fs, (214, 210, 200)),
    ('lód z 0, ląd z 2 · łowienie: woda „ice” (fishing_frostpeak)', fs, (170, 190, 220)),
    ('%s trójkątów (limit ~28k) · 8 siatek + __ref' % format(TRIS, ',').replace(',', ' '), fs, (170, 190, 220)),
]
for txt, font, col in lines:
    label(978, y, txt, font, col)
    y += 34 if font is f else 30
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok', W, D)
