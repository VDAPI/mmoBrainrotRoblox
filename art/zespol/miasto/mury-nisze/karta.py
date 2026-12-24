"""Card: python3 karta.py -> /mnt/project-files/zespol/miasto/R28/v1_mury.jpg and v1_karta.jpg, from scene.py's renders in /tmp."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
ROWS = [([('wall', 'nisza z fontanną i sztandary na murze oporowym, wieczór')], (0, 70, 1280, 730)),
        ([('niche', 'nisza z bliska'), ('ban', 'sztandar z bliska')], None),
        ([('rock', 'skała: trzy sztuki obok siebie, wieczór')], (0, 90, 1280, 650)),
        ([('walld', 'dzień'), ('rockd', 'dzień')], None)]
c, y = Image.new('RGB', (1280, 660 + 400 + 560 + 400), (20, 24, 36)), 0
for shots, crop in ROWS:
    for i, (s, t) in enumerate(shots):
        im = Image.open(f'/tmp/mni_{s}.png').convert('RGB')
        im = im.crop(crop) if crop else im.resize((640, 400), Image.LANCZOS)
        c.paste(im, (i * 640, y))
        d = ImageDraw.Draw(c)
        d.rectangle((i * 640, y, i * 640 + d.textlength(t, F) + 20, y + 28), fill=(20, 24, 36))
        d.text((i * 640 + 10, y + 3), t, fill=(230, 220, 200), font=F)
    y += im.height
for p in ('/mnt/project-files/zespol/miasto/R28/v1_mury.jpg', os.path.join(HERE, 'v1_karta.jpg')):
    c.save(p, quality=90)
