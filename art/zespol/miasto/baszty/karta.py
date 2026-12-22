"""Montage v<N>_karta.jpg 1280x1080: render 1 on top (both variants), renders 2 and 3 below.  python3 karta.py 1|2"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[1]
LABEL = {'1': 'baszty v1   a: okrągła, blanki, stożek z łupka, proporzec   b: czworoboczna, drewniany ganek, daszek',
         '3': 'baszty v3 (v1 + poprawki)   a: okrągła, okienko na pole   b: czworoboczna, ganek, 2 okna do miasta',
         '2': 'baszty v2   a: ośmioboczna z szachulcowym piętrem, hełm   b: półokrągła otwarta od miasta, stropy, drabiny'}[v]
card = Image.new('RGB', (1280, 1080), (20, 24, 36))
top = Image.open(os.path.join(HERE, f'v{v}_1.png')).convert('RGB').crop((0, 0, 1280, 700))
card.paste(top, (0, 0))
for i, s in enumerate(('2', '3')):
    im = Image.open(os.path.join(HERE, f'v{v}_{s}.png')).convert('RGB').resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390))
    card.paste(im, (i * 640, 700))
d = ImageDraw.Draw(card)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
except OSError:
    f = ImageFont.load_default()
d.rectangle((0, 666, 1280, 700), fill=(20, 24, 36))
d.text((12, 672), LABEL, fill=(230, 220, 200), font=f)
d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
d.line((0, 700, 1280, 700), fill=(20, 24, 36), width=3)
card.save(os.path.join(HERE, f'v{v}_karta.jpg'), quality=90)
