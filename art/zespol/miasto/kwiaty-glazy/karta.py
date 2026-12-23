"""<v>_karta.jpg 1280x1080: python3 karta.py v1 v2"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TXT = {'v1': 'kwiaty i głazy v1   niskie pełne kępy, obłe pęknięte głazy, pałka wodna, białe lilie',
       'v2': 'kwiaty i głazy v2   wysokie rzadkie łodygi, pochylone płyty skalne, trzcina z wiechami, żółte grążele',
       'v3': 'kwiaty i głazy v3   niskie kępy z v1, łubin i płyty skalne z v2, pałka wodna, białe lilie'}
for v in sys.argv[1:] or ['v1', 'v2', 'v3']:
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    c = Image.new('RGB', (1280, 1080), (20, 24, 36))
    c.paste(im(1).crop((0, 90, 1280, 756)), (0, 0))
    for i, s in enumerate((2, 3)):
        c.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
    d = ImageDraw.Draw(c)
    d.text((12, 672), TXT[v], fill=(230, 220, 200), font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18))
    d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
    c.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=91)
