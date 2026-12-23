"""Montages <v>_karta.jpg 1280x1080: the stairs from below on top, from above and the Royal Ramp under it."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = {'v1': 'zejścia v1   Schody Lecznicze: pełne balustrady, kule-latarnie, zioła     u dołu: widok z góry, Rampa Królewska z tralkami',
        'v2': 'zejścia v2   Schody Lecznicze: żywopłot w korytach, kosze z ogniem     u dołu: widok z góry, Rampa Królewska z żywopłotem'}
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
for v, t in TEXT.items():
    im = lambda s: Image.open(os.path.join(HERE, f'{v}_{s}.png')).convert('RGB')
    card = Image.new('RGB', (1280, 1080), (20, 24, 36))
    card.paste(im(1).crop((0, 90, 1280, 756)), (0, 0))
    for i, s in enumerate((2, 3)):
        card.paste(im(s).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), (i * 640, 700))
    d = ImageDraw.Draw(card)
    d.text((12, 673), t, fill=(230, 220, 200), font=f)
    d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
    card.save(os.path.join(HERE, f'{v}_karta.jpg'), quality=90)
