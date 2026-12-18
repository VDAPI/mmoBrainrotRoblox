"""Montage 1920x1080 of the renders: approach past the wagon stop and the player's eye on the jetty (top row), the
3/4 game camera and a description panel with the plan view and the footprint (bottom row).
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
# plan view inset (orthographic, 176 studs across the 1280 px frame, centred on Blender (-1.5, -9.5))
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


label(12, 10, '1  Przystań Rybaka %s – wjazd drogą obok przystanku wozu' % VER)
label(972, 10, '3  oczy gracza na głowicy pomostu (postać 5 st.)')
label(12, 610, '2  3/4 z kamery gry (od stawu)')
d.line([(960, 0), (960, 1080)], fill=(14, 18, 32), width=3)
d.line([(0, 600), (1920, 600)], fill=(14, 18, 32), width=3)
# footprint frame on the plan: model x -58.4..55.0, y -59.9..40.8 (Blender, +Y = pond = up on the plan)
s = PW / 176.0
cx, cy = px0 + PW / 2 + 1.5 * s, py0 + PH / 2 - 9.5 * s
d.rectangle([cx - 58.4 * s, max(py0, cy - 40.8 * s), cx + 55.0 * s, min(py0 + PH - 1, cy + 59.9 * s)], outline=(244, 220, 170), width=1)
label(px0 + 6, py0 + 4, 'plan · obrys ok. 113 × 101 st. (z wodą)', fx)
y = 622
lines = [
    ('Przystań Rybaka %s – osada rybacka nad Młyńskim Stawem' % VER, f, (244, 220, 170)),
    ('posterunek z wozem na Szepczących Łąkach (bezpieczny)', fs, (170, 220, 170)),
    ('• chata rybaka (strzecha, ganek) + wędzarnia z żarem', fs, (214, 210, 200)),
    ('• 3 chaty sąsiadów z ogródkami, sznur z praniem', fs, (214, 210, 200)),
    ('• pomost 43 st. z głowicą T i 4 miejscami łowienia', fs, (214, 210, 200)),
    ('   (ławka, stojak z wędką, wiadro, latarenka, rybka)', fs, (214, 210, 200)),
    ('• szopa na łodzie na palach z pochylnią, 6 łodzi', fs, (214, 210, 200)),
    ('• sieci na stojakach, suszarnie ryb, jaz z więcierzem', fs, (214, 210, 200)),
    ('• trzciny, grzybienie, beczki, skrzynie, 18 latarni', fs, (214, 210, 200)),
    ('• przystanek wozu (koło), poidło, drogowskaz, tablica', fs, (214, 210, 200)),
    ('woda z 0, ląd i pomost z 3 · podstawowa wędka', fs, (170, 190, 220)),
    ('%s trójkątów (limit ~28k) · 21 siatek + __ref' % (TRIS or '?'), fs, (170, 190, 220)),
]
for txt, font, col in lines:
    label(978, y, txt, font, col)
    y += 34 if font is f else 30
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
