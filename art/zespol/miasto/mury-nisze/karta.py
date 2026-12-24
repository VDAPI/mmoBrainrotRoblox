"""Card: python3 karta.py -> /mnt/project-files/zespol/miasto/R28/v3_skala.jpg and v3_karta.jpg, from scene.py's renders in /tmp/mni_v3."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
ROWS = [([('reyed', 'skała v3: 01 | 02 | 01 | 02, oczy gracza 30 studów od ściany, dzień')], (0, 60, 1280, 660)),
        ([('reye', 'to samo, wieczór')], (0, 60, 1280, 660)),
        ([('rcamd', 'z kamery gry, 38 studów')], (0, 60, 1280, 660)),
        ([('rclosed', '02, styk i 01 z bliska'), ('rclose2d', '01, styk i 02')], None),
        ([('rend', 'koniec ciągu przy słupku, wieczór'), ('rjointd', 'styk 02 | 01 z 15 studów')], None),
        ([('niched', 'nisza: pełne oczy, grubszy pysk'), ('headd', 'baran z bliska')], None)]
c, y = Image.new('RGB', (1280, 600 * 3 + 400 * 3), (20, 24, 36)), 0
for shots, crop in ROWS:
    for i, (s, t) in enumerate(shots):
        im = Image.open(f'/tmp/mni_v3/{s}.png').convert('RGB')
        im = im.crop(crop) if crop else im.resize((640, 400), Image.LANCZOS)
        c.paste(im, (i * 640, y))
        d = ImageDraw.Draw(c)
        d.rectangle((i * 640, y, i * 640 + d.textlength(t, F) + 20, y + 28), fill=(20, 24, 36))
        d.text((i * 640 + 10, y + 3), t, fill=(230, 220, 200), font=F)
    y += im.height
for p in ('/mnt/project-files/zespol/miasto/R28/v3_skala.jpg', os.path.join(HERE, 'v3_karta.jpg')):
    c.save(p, quality=90)
