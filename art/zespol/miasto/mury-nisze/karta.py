"""Card: python3 karta.py -> /mnt/project-files/zespol/miasto/R28/v2_mury.jpg and v2_karta.jpg, from scene.py's renders in /tmp."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
ROWS = [([('rock', 'skała 01 | 02 | 01 | 02, na końcu dzisiejszy słupek, wieczór')], (0, 120, 1280, 640)),
        ([('rockd', 'to samo w dzień')], (0, 120, 1280, 640)),
        ([('rclosed', '01, styk i 02 z bliska'), ('rgamed', 'z kamery gry')], None),
        ([('wall', 'nisza i sztandary, wieczór')], (0, 90, 1280, 710)),
        ([('niche', 'nisza z bliska, wieczór'), ('niched', 'dzień')], None),
        ([('band', 'sztandar z bliska'), ('walld', 'mur w dzień')], None)]
c, y = Image.new('RGB', (1280, 520 * 2 + 400 + 620 + 800), (20, 24, 36)), 0
for shots, crop in ROWS:
    for i, (s, t) in enumerate(shots):
        im = Image.open(f'/tmp/mni_{s}.png').convert('RGB')
        im = im.crop(crop) if crop else im.resize((640, 400), Image.LANCZOS)
        c.paste(im, (i * 640, y))
        d = ImageDraw.Draw(c)
        d.rectangle((i * 640, y, i * 640 + d.textlength(t, F) + 20, y + 28), fill=(20, 24, 36))
        d.text((i * 640 + 10, y + 3), t, fill=(230, 220, 200), font=F)
    y += im.height
for p in ('/mnt/project-files/zespol/miasto/R28/v2_mury.jpg', os.path.join(HERE, 'v2_karta.jpg')):
    c.save(p, quality=90)
