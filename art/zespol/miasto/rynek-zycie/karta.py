"""python3 karta.py [name,...]: v1_<name>_1..3.png -> v1_<name>_karta.jpg (razem -> v1_karta.jpg), 1280 x 1080."""
import os, sys
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
for n in (sys.argv[1] if len(sys.argv) > 1 else 'razem,ogrodek,herold,woz,owoce').split(','):
    im = [Image.open(os.path.join(H, 'v1_%s_%d.png' % (n, i))).convert('RGB') for i in (1, 2, 3)]
    out = Image.new('RGB', (1280, 1080), '#10141F')
    out.paste(im[0].resize((1280, 720), Image.LANCZOS), (0, 0))
    for i, x in ((1, 0), (2, 641)):
        out.paste(im[i].resize((640, 360), Image.LANCZOS).crop((0, 0, 639, 358)), (x, 722))
    out.save(os.path.join(H, 'v1_karta.jpg' if n == 'razem' else 'v1_%s_karta.jpg' % n), quality=90)
