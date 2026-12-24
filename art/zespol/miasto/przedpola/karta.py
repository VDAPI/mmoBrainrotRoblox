"""python3 karta.py: v1_<yard>_1..3.png -> v1_<yard>_karta.jpg (1280 x 1080)."""
import os
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
for k in ('forge', 'ore', 'archery', 'arena'):
    im = [Image.open(os.path.join(H, 'v1_%s_%d.png' % (k, i))).convert('RGB') for i in (1, 2, 3)]
    out = Image.new('RGB', (1280, 1080), '#10141F')
    out.paste(im[0].resize((1280, 720), Image.LANCZOS), (0, 0))
    for i, x in ((1, 0), (2, 641)):
        out.paste(im[i].resize((639, 359), Image.LANCZOS), (x, 721))
    out.save(os.path.join(H, 'v1_%s_karta.jpg' % k), quality=90)
