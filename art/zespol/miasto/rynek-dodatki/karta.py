"""python3 karta.py 1|2: vN_1..3.png -> vN_karta.jpg (1280 x 1080)."""
import os, sys
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
v = 'v' + sys.argv[1]
im = [Image.open(os.path.join(H, '%s_%d.png' % (v, i))).convert('RGB') for i in (1, 2, 3)]
out = Image.new('RGB', (1280, 1080), '#10141F')
w, h = im[0].size
out.paste(im[0].crop((0, h - int(w * 678 / 1280), w, h)).resize((1280, 678), Image.LANCZOS), (0, 0))
for i, x in ((1, 0), (2, 641)):
    out.paste(im[i].resize((639, 399), Image.LANCZOS), (x, 681))
out.save(os.path.join(H, v + '_karta.jpg'), quality=90)
