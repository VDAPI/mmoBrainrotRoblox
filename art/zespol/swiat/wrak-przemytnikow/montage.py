"""Montage 1920x1080: approach along the beach and the player's eye in the bow hold (top row), the 3/4 game camera
(bottom left), a description panel with the plan view (footprint) and a look into the smugglers' cave (bottom right).
    python3 montage.py [v01] [tri count]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
im = {i: Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3, 4, 6)}
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
out.paste(im[1].resize((960, 600), Image.LANCZOS), (0, 0))
out.paste(im[3].resize((960, 600), Image.LANCZOS), (960, 0))
out.paste(im[2].resize((960, 600), Image.LANCZOS).crop((0, 60, 960, 540)), (0, 600))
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


# plan view inset (orthographic, 170 studs across the 1280 px frame, centred on Blender (-4, 2))
PW, PH = 400, 250
px0, py0 = 960 + 14, 1080 - PH - 12
out.paste(im[4].resize((PW, PH), Image.LANCZOS), (px0, py0))
s = PW / 170.0
cx, cy = px0 + PW / 2 + 4.0 * s, py0 + PH / 2 + 2.0 * s
# footprint: x -75.3..58.5, y -47.2..52.8 (+Y = sea = up on the plan)
d.rectangle([cx - 75.3 * s, cy - 52.8 * s, cx + 58.5 * s, cy + 47.2 * s], outline=(244, 220, 170), width=1)
label(px0 + 6, py0 + 4, 'plan · obrys ok. 134 × 100 st.', fx)
# the cave inset
CW, CH = 400, 250
cx0 = 1920 - CW - 14
out.paste(im[6].resize((CW, CH), Image.LANCZOS), (cx0, py0))
label(cx0 + 6, py0 + 4, 'ukryta przystań w jaskini (od morza)', fx)

label(12, 10, '1  Wrak Przemytników %s – z plaży (Wybrzeże Mgieł, lvl 14–20)' % VER)
label(972, 10, '3  ładownia dziobu, oczy gracza (postać 5 st.)')
label(12, 610, '2  3/4 z kamery gry')
d.line([(960, 0), (960, 1080)], fill=(14, 18, 32), width=3)
d.line([(0, 600), (1920, 600)], fill=(14, 18, 32), width=3)
y = 618
lines = [
    ('Wrak Przemytników %s – expowisko nadmorskie' % VER, f, (244, 220, 170)),
    ('• statek ~70 st. przełamany na pół: dziób w piasku, rufa na rafie', fs, (214, 210, 200)),
    ('• otwarte ładownie (podłoga ~1:10), schody na pokłady, kładka nad szczeliną', fs, (214, 210, 200)),
    ('• jaskinia z przystanią, pomost na wylocie, most linowy na rufę', fs, (214, 210, 200)),
    ('• czatownia z latarnią sygnałową, kontrabanda, sieci, glony, kałuże', fs, (214, 210, 200)),
    ('%s trójkątów · 13 siatek + __ref · woda z 0, ląd z 3' % TRIS, fs, (170, 190, 220)),
]
for txt, font, col in lines:
    label(978, y, txt, font, col)
    y += 34 if font is f else 26
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
