# Montaż 1280x1080 wersji v02 (karta odbioru): python3 montage_v02.py "32 9xx"
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE, SUB = 'Spalone Ruiny  v02', 'Spalone Pustkowia (55–61) · skala w grze 1,7 · dzwonnica 45 st. sztuki (76 w grze) · %s tri' % sys.argv[1]
LABELS = ('1  z drogi: ratusz w łuku bramy', '2  rynek', '3  miejsce Elity', '4  z góry')
im = [Image.open(os.path.join(HERE, 'v02_%d.png' % i)).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[0].crop((0, 32, 1280, 800)), (0, 40))
for k in range(3):
    M.paste(im[k + 1].resize((436, 272), Image.LANCZOS).crop((5, 0, 431, 272)), (k * 427, 808))
d = ImageDraw.Draw(M)
D = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
fb, fs = ImageFont.truetype(D % '-Bold', 20), ImageFont.truetype(D % '', 15)
d.text((14, 9), TITLE, font=fb, fill=(230, 236, 250))
d.text((262, 12), SUB, font=fs, fill=(170, 182, 210))
for (x, y), t in zip(((10, 50), (8, 814), (435, 814), (862, 814)), LABELS):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, 'v02_montaz.png'))
