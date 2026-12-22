"""Montage v1_karta.jpg 1280x1080: v1_1 (outside) on top, v1_2 (town) and v1_3 (loops) below."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
im = lambda s: Image.open(os.path.join(HERE, f'v1_{s}.png')).convert('RGB')
card = Image.new('RGB', (1280, 1080), (20, 24, 36))
card.paste(im(1).crop((0, 50, 1280, 716)), (0, 0))
for i, s in enumerate((2, 3)):
    card.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
d = ImageDraw.Draw(card)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
d.rectangle((0, 666, 1280, 700), fill=(20, 24, 36))
d.text((12, 673), 'mur v1   6 odcinków a/b na przemian między basztami   dół: od miasta, zbliżenie strzelnic (proste szczeliny)', fill=(230, 220, 200), font=f)
d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
card.save(os.path.join(HERE, 'v1_karta.jpg'), quality=90)
