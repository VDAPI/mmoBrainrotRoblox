"""Card <v>_karta.jpg 1280x1080: python3 karta.py v1 v2 v3"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TXT = {'v1': 'mur oporowy v1   ciosy w warstwach, przypory, ślepa arkada, otwory z zaciekami, bluszcz',
       'v2': 'mur oporowy v2   łamany kamień między ciosami, łaty z cegły, drewniane ściągi, ceglana arkada',
       'v3': 'mur oporowy v3   jak v1: nierówne zacieki, mech w spoinie, mniej otworów, nowy słupek narożny'}
for v in sys.argv[1:] or ['v1', 'v2', 'v3']:
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    c = Image.new('RGB', (1280, 1080), (20, 24, 36))
    c.paste(im(1).crop((0, 60, 1280, 726)), (0, 0))
    small = [s for s in (2, 3, 4) if os.path.exists(os.path.join(HERE, f'{v}_{s}.png'))]
    W = 1280 // len(small)
    for i, s in enumerate(small):
        q = im(s).resize((640, 400), Image.LANCZOS)
        c.paste(q.crop(((640 - W) // 2, 10, (640 + W) // 2, 390)), (i * W, 700))
    d = ImageDraw.Draw(c)
    d.text((12, 672), TXT[v], fill=(230, 220, 200), font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18))
    for i in range(1, len(small)):
        d.line((i * W, 700, i * W, 1080), fill=(20, 24, 36), width=3)
    c.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=90)
