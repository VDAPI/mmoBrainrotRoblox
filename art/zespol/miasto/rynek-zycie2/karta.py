"""python3 karta.py: v2_rynek.jpg = every scene at dusk (left) and by day (right) from a player's camera, 1920 x 1620;
v2_<name>_karta.jpg = the dusk view over the back and the close look, 1280 x 1080."""
import os
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
pic = lambda n: Image.open(os.path.join(H, n)).convert('RGB')
out = Image.new('RGB', (1924, 1628), '#10141F')
for r, k in enumerate(('bard', 'flowers', 'cider')):
    for c, v in enumerate(('1', '1d')):
        out.paste(pic('v2_%s_%s.jpg' % (k, v)), (c * 964, r * 544))
    o2 = Image.new('RGB', (1280, 1080), '#10141F')
    o2.paste(pic('v2_%s_1.jpg' % k).resize((1280, 720), Image.LANCZOS), (0, 0))
    for v, x in ((2, 0), (3, 641)):
        o2.paste(pic('v2_%s_%d.jpg' % (k, v)).resize((639, 359), Image.LANCZOS), (x, 721))
    o2.save(os.path.join(H, 'v2_%s_karta.jpg' % k), quality=88)
out.save(os.path.join(H, 'v2_rynek.jpg'), quality=90)
