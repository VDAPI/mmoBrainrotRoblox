"""vN_karta.jpg 1280x1080: the street on top, willows and the model row below."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
TXT = {'v3': 'drzewa miejskie v3   v1 poprawione: brzoza o dwóch pniach, dąb o krzywym pniu, krzaki z kępkami kwiatów',
       'v1': 'drzewa miejskie v1   korony z dużych fasetowanych brył: 2 dęby, wierzba, brzoza, jabłoń, 2 krzaki',
       'v2': 'drzewa miejskie v2   korony z płaskich postrzępionych kęp w warstwach: 2 dęby, wierzba, brzoza, jabłoń, 2 krzaki'}
for v in sys.argv[1:] or ('v3',):
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    c = Image.new('RGB', (1280, 1080), (20, 24, 36))
    c.paste(im(1).crop((0, 80, 1280, 746)), (0, 0))
    c.paste(im(2).resize((640, 400), Image.LANCZOS).crop((0, 0, 640, 380)), (0, 700))
    c.paste(im(3).crop((0, 30, 1280, 790)).resize((640, 380), Image.LANCZOS), (640, 700))
    d = ImageDraw.Draw(c)
    d.text((12, 673), TXT[v], fill=(230, 220, 200), font=F)
    d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
    c.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=91)
