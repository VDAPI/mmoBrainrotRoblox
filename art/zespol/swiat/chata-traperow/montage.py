"""Montage 1280x1080: from the lake (top); below: the common fire, the road's side, from above.
    python3 montage.py [v02]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v02'
im = [Image.open(os.path.join(HERE, '%s_%d.png' % (VER, i))).convert('RGB') for i in (1, 2, 3, 4)]
out = Image.new('RGB', (1280, 1080), (14, 18, 32))
out.paste(im[0].crop((0, 80, 1280, 740)), (0, 0))
H = 418
for src, at, W in zip(im[1:], (0, 442, 854), (440, 410, 426)):
    cut = round(800 * W / H)
    x = (1280 - cut) // 2
    out.paste(src.crop((x, 0, x + cut, 800)).resize((W, H), Image.LANCZOS), (at, 662))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
except OSError:
    f = ImageFont.load_default()
for (x, y), txt in (((12, 10), '1  Obóz Traperów %s – od zamarzniętego jeziora' % VER),
                    ((12, 32), 'czerwona postać = gracz 5 st.'), ((10, 670), '2  wspólne ognisko'),
                    ((452, 670), '3  od strony drogi'), ((864, 670), '4  z góry')):
    d.text((x + 1, y + 1), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=(244, 220, 170))
out.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('ok')
