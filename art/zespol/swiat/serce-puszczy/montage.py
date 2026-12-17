"""Montage 1280x1080: wide shot on top (1280x540 crop), 3/4 and player-height close-up below (640x540 each)."""
import sys, os
from PIL import Image, ImageDraw
here = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[1] if len(sys.argv) > 1 else 'v01'
a, b, c = (Image.open(os.path.join(here, '%s_%d.png' % (v, k))).convert('RGB') for k in (1, 2, 3))
out = Image.new('RGB', (1280, 1080), (12, 14, 20))
out.paste(a.crop((0, 120, 1280, 660)), (0, 0))
for k, im in enumerate((b, c)):
    s = im.resize((864, 540), Image.LANCZOS).crop((112, 0, 752, 540))
    out.paste(s, (k * 640, 540))
d = ImageDraw.Draw(out)
d.line([(0, 540), (1280, 540)], fill=(12, 14, 20), width=4)
d.line([(640, 540), (640, 1080)], fill=(12, 14, 20), width=4)
for (x, y, t) in ((14, 12, 'Serce Puszczy v01 - z daleka (~520 studow)'), (14, 552, '3/4, kamera gry'),
                  (654, 552, 'z oczu gracza; postac = 5 studow')):
    d.text((x + 1, y + 1), t, fill=(0, 0, 0))
    d.text((x, y), t, fill=(230, 232, 240))
out.save(os.path.join(here, '%s_montaz.png' % v))
