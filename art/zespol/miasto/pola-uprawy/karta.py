"""<v>_karta.jpg 1280x1080: python3 karta.py v1 v2"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TXT = {'v1': 'pola uprawne v1   łan jako jedna falista bryła, kłosy w rzędach, mendel w koronie kłosów',
       'v2': 'pola uprawne v2   łan w pięciu osobnych rzędach z przejściami, mendel z czapą ze snopa',
       'v3': 'pola uprawne v3   gęste kłosy w pięciu krzywych rzędach, smuklejszy mendel, szerokie skiby'}
for v in sys.argv[1:] or ['v1', 'v2']:
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    c = Image.new('RGB', (1280, 1080), (20, 24, 36))
    c.paste(im(1).crop((0, 90, 1280, 756)), (0, 0))
    for i, s in enumerate((2, 3)):
        c.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
    d = ImageDraw.Draw(c)
    d.text((12, 672), TXT[v], fill=(230, 220, 200), font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18))
    d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
    c.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=91)
