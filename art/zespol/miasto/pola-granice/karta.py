"""vN_karta.jpg 1280x1080: the path on top, the scarecrow and the model row below."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
TXT = {'v1': 'granice pól v1   dziki żywopłot z głogiem, murek z polnych kamieni, strach na wróble, przełaz, furtka z żerdzi',
       'v2': 'granice pól v2   żywopłot z plecionej wierzby, murek z płyt łupku, strach w słomkowym kapeluszu, furtka pleciona',
       'v3': 'granice pól v3   postrzępiony żywopłot z głogiem, murek z polnych kamieni, strach w kapeluszu ze słomy, przełaz, furtka'}
for v in sys.argv[1:] or ('v1', 'v2', 'v3'):
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    c = Image.new('RGB', (1280, 1080), (20, 24, 36))
    c.paste(im(1).crop((0, 134, 1280, 800)), (0, 0))
    c.paste(im(2).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (0, 700))
    c.paste(im(3).resize((640, 400), Image.LANCZOS).crop((0, 20, 640, 400)), (640, 700))
    d = ImageDraw.Draw(c)
    d.text((12, 673), TXT[v], fill=(230, 220, 200), font=F)
    d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
    c.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=91)
