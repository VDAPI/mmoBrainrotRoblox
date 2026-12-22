"""Montage 1920x1080 of the renders: approach down the gully and the player's eye on the beach (top row), the 3/4
game camera and a description panel with the plan view and the footprint (bottom row).
    python3 montage.py [v01] [tri count]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else ''
im = {i: Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3, 4)}
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
out.paste(im[1].resize((960, 600), Image.LANCZOS), (0, 0))
out.paste(im[3].resize((960, 600), Image.LANCZOS), (960, 0))
out.paste(im[2].resize((960, 600), Image.LANCZOS).crop((0, 60, 960, 540)), (0, 600))
# plan view inset (orthographic, 150 studs across the 1280 px frame, centred on Blender (0, -10))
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


label(12, 10, '1  Zatoka Krabów %s – wejście wąwozem od lądu' % VER)
label(972, 10, '3  oczy gracza na plaży (postacie 5 st.), łuk skalny w tle')
label(12, 610, '2  3/4 z kamery gry (od morza)')
label(12, 1052, 'kraby, woda, płaskowyż nad klifami, sosny i postacie tylko w renderze', fx, (170, 190, 220))
d.line([(960, 0), (960, 1080)], fill=(14, 18, 32), width=3)
d.line([(0, 600), (1920, 600)], fill=(14, 18, 32), width=3)
# footprint frame on the plan: model x -69.2..69.2, y -71.2..51.0 (Blender, +Y = sea = up on the plan)
s = PW / 150.0
cx, cy = px0 + PW / 2, py0 + PH / 2 - 10.0 * s
d.rectangle([max(px0, cx - 69.2 * s), max(py0, cy - 51.0 * s), min(px0 + PW - 1, cx + 69.2 * s), min(py0 + PH - 1, cy + 71.2 * s)],
            outline=(244, 220, 170), width=1)
label(px0 + 6, py0 + 4, 'plan · obrys ok. 138 × 122 st. (z płycizną)', fx)
y = 622
lines = [
    ('Zatoka Krabów %s – expowisko 10–16, Wybrzeże Mgieł' % VER, f, (244, 220, 170)),
    ('osłonięta skalna zatoka, szeroki piasek pod stada krabów', fs, (170, 220, 170)),
    ('• plaża-półksiężyc w pierścieniu klifów, wąwóz od lądu', fs, (214, 210, 200)),
    ('• 7 olbrzymich nor, 5 kopców muszli, wielki pusty pancerz', fs, (214, 210, 200)),
    ('• opuszczony obóz rybaków: łodzie dnem do góry, podarte', fs, (214, 210, 200)),
    ('   sieci, rozbite więcierze, zawalona suszarnia, szałas', fs, (214, 210, 200)),
    ('• urwany pomost, 3 iglice skalne, naturalny łuk w płyciźnie', fs, (214, 210, 200)),
    ('• 5 sadzawek pływowych, ukwiały świecące o zmierzchu', fs, (214, 210, 200)),
    ('• wyrzucone drewno, kelp, ości ryb (bez krwi)', fs, (214, 210, 200)),
    ('woda z 0, tył plaży z 3, klify do z 30', fs, (170, 190, 220)),
    ('%s trójkątów (limit ~28k) · 14 siatek + __ref' % (TRIS or '?'), fs, (170, 190, 220)),
]
for txt, font, col in lines:
    label(978, y, txt, font, col)
    y += 34 if font is f else 30
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
