"""Montage 1920x1080 of the renders: approach from the coast road and the player's eye on the market square
(top row), the 3/4 game camera and a description panel with the plan view and the footprint (bottom row).
    python3 montage.py [v02] [tri count]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else ''
im = {i: Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3, 4)}
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
out.paste(im[1].resize((960, 600), Image.LANCZOS), (0, 0))
out.paste(im[3].resize((960, 600), Image.LANCZOS), (960, 0))
out.paste(im[2].resize((960, 600), Image.LANCZOS).crop((0, 70, 960, 550)), (0, 600))
# plan view inset (orthographic, 272 studs across the 1280 px frame, centred on Blender (2, -15))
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


label(12, 10, '1  Port Mgieł %s – wjazd Nadmorskim Traktem' % VER)
label(972, 10, '3  rynek z kramami, oczy gracza (postać 5 st.)')
label(12, 610, '2  3/4 z kamery gry (od morza)')
d.line([(960, 0), (960, 1080)], fill=(14, 18, 32), width=3)
d.line([(0, 600), (1920, 600)], fill=(14, 18, 32), width=3)
# footprint frame on the plan: model x -106.4..111.7, y -97.0..66.5 (Blender, +Y = sea = up on the plan)
s = PW / 272.0
cx, cy = px0 + PW / 2 - 2.0 * s, py0 + PH / 2 - 15.0 * s
d.rectangle([cx - 106.4 * s, cy - 66.5 * s, cx + 111.7 * s, cy + 97.0 * s], outline=(244, 220, 170), width=1)
label(px0 + 6, py0 + 4, 'plan · obrys ok. 218 × 163 st.', fx)
y = 622
lines = [
    ('Port Mgieł %s – miasteczko portowe (Wybrzeże Mgieł)' % VER, f, (244, 220, 170)),
    ('v01 → v02: obrys 126×89 → ok. 218×163 st.; 7 → 18 budynków', fs, (170, 220, 170)),
    ('• rynek: 5 kramów (przyprawy, tkaniny, ceramika, skarby', fs, (214, 210, 200)),
    ('   morza, nawigacja), studnia, ulica nabrzeżna, droga', fs, (214, 210, 200)),
    ('• karczma „Pod Mglistą Kotwicą”, kapitanat', fs, (214, 210, 200)),
    ('   z wieżyczką, 6 nowych domów, 2 nowe magazyny', fs, (214, 210, 200)),
    ('• 4 mola, targ rybny na palach, 2 dźwigi', fs, (214, 210, 200)),
    ('• 4 statki przy molo, 2 na redzie, 7 łodzi', fs, (214, 210, 200)),
    ('• falochron z latarenką, latarnia na cyplu,', fs, (214, 210, 200)),
    ('   szkutnik, tablica rejsów „Wkrótce”, wędkarz', fs, (214, 210, 200)),
    ('woda z 0, pomosty i ląd z 3 (jak v01)', fs, (170, 190, 220)),
    ('%s trójkątów · 62 siatki + __ref' % (TRIS or '?'), fs, (170, 190, 220)),
]
for txt, font, col in lines:
    label(978, y, txt, font, col)
    y += 34 if font is f else 30
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
