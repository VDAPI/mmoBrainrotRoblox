"""Montage 1920x1080 of the three renders: approach from the coast road and the player's eye at the captain's board
(top row), the 3/4 game camera and a description panel (bottom row), with labels.
    python3 montage.py [v01] [tri count]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else ''
im = {i: Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3)}
out = Image.new('RGB', (1920, 1080), (14, 18, 32))
# top row: approach (left) and the player's eye (right), 960x600 each; bottom left: 3/4 game camera 960x480
out.paste(im[1].resize((960, 600), Image.LANCZOS), (0, 0))
out.paste(im[3].resize((960, 600), Image.LANCZOS), (960, 0))
out.paste(im[2].resize((960, 600), Image.LANCZOS).crop((0, 40, 960, 520)), (0, 600))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
except OSError:
    f = fs = ImageFont.load_default()


def label(x, y, txt, font=f, fill=(244, 220, 170)):
    d.text((x + 1, y + 1), txt, font=font, fill=(0, 0, 0))
    d.text((x, y), txt, font=font, fill=fill)


label(12, 10, '1  Port Mgieł %s – podejście Nadmorskim Traktem' % VER)
label(972, 10, '3  przy tablicy rejsów, oczy gracza (postać 5 st.)')
label(12, 610, '2  3/4 z kamery gry (od morza)')
d.line([(960, 0), (960, 1080)], fill=(14, 18, 32), width=3)
d.line([(0, 600), (1920, 600)], fill=(14, 18, 32), width=3)
# info panel, bottom right
y0 = 628
lines = [
    ('Port Mgieł v01 – miasteczko na wodzie (Wybrzeże Mgieł)', f, (244, 220, 170)),
    ('• kamienne nabrzeże i promenada na palach, molo główne i boczne', fs, (214, 210, 200)),
    ('• 2 domy na palach, 2 magazyny (jeden z wyciągiem na skrzynie)', fs, (214, 210, 200)),
    ('• chata rybaka z sieciami, suszącymi się rybami i łodzią', fs, (214, 210, 200)),
    ('• chata kapitana z tablicą rejsów: mapa wysp, trasy zabite', fs, (214, 210, 200)),
    ('   deskami („Wkrótce”), dzwon, kotwica, koło sterowe', fs, (214, 210, 200)),
    ('• budka Mistrza Wędkarskiego (wędki, przynęty, szyld-ryba)', fs, (214, 210, 200)),
    ('• szkutnik: pochylnia ze szkieletem statku, wiata, rusztowania', fs, (214, 210, 200)),
    ('• statek dwumasztowy (34 st.) i slup przy molo, 3 łodzie', fs, (214, 210, 200)),
    ('• latarnia morska na skalistym cyplu, schody z promenady', fs, (214, 210, 200)),
    ('obrys ok. 126 × 89 st., pomost 3 nad wodą (= poziom lądu)', fs, (170, 190, 220)),
    ('%s trójkątów · 1 GLB, 26 siatek + znacznik __ref · 22 światła' % (TRIS or '?'), fs, (170, 190, 220)),
    ('łowienie: koniec mola (ławka, poręcz) i skały pod latarnią', fs, (170, 190, 220)),
]
y = y0
for txt, font, col in lines:
    label(984, y, txt, font, col)
    y += 36 if font is f else 32
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
