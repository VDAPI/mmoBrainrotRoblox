"""Montage <v>_karta.jpg 1280x1080: <v>_1 (from the town, on the water) on top, <v>_2 (outside) and <v>_3 (the walk) below."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TXT = {'v1': 'brama wodna v1   trzy łuki na filarach, strażnica kołowrotu krat   dół: od zewnątrz, z chodnika muru',
       'v2': 'brama wodna v2   jeden szeroki łuk, dwie okrągłe basztki   dół: od zewnątrz, z chodnika muru',
       'v3': 'brama wodna v3   zacieki spod wsporników, krokwie ganku, ciemniejsza dachówka   dół: od zewnątrz, z chodnika muru'}
v = sys.argv[1]
im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
card = Image.new('RGB', (1280, 1080), (20, 24, 36))
card.paste(im(1).crop((0, 40, 1280, 706)), (0, 0))
for i, s in enumerate((2, 3)):
    card.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
d = ImageDraw.Draw(card)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
d.rectangle((0, 666, 1280, 700), fill=(20, 24, 36))
d.text((12, 673), TXT[v], fill=(230, 220, 200), font=f)
d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
card.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=90)
