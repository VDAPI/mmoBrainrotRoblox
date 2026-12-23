"""Montage <ver>_karta.jpg 1280x1080: the whole graveyard on top, the gate and the graves below."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TXT = {'v1': 'cmentarz v1   Pod okiem kruka: brama z gontem, krypta z klepsydrą, rzędy grobów',
       'v2': 'cmentarz v2   Ogród pamięci: łuk z różami, kolumbarium, urny w murze, jeleń',
       'v3': 'cmentarz v3   Pod okiem kruka: starszy kamień, mur z niszami na urny, światło świec w krypcie, 50 grobów',
       'v4': 'cmentarz v4   Prawie 2 razy większy (109 x 44 i aleja urn): stary dąb, mauzoleum, kwatery, 90 grobów'}
for v in sys.argv[1:] or ('v1', 'v2', 'v3', 'v4'):
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    card = Image.new('RGB', (1280, 1080), (20, 24, 36))
    card.paste(im(1).crop((0, 60, 1280, 726)), (0, 0))
    for i, s in enumerate((2, 3)):
        card.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
    d = ImageDraw.Draw(card)
    d.text((12, 673), TXT[v], fill=(230, 220, 200), font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18))
    d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
    card.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=90)
