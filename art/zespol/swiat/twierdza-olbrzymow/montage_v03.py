# Montaż v03 z sześciu renderów: python3 montage_v03.py (v03_1..6 = shots 5,2,3,4,6,7 z build_v03.py)
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
T = ('1  wejście: głowa króla olbrzymów', '2  dziedziniec: schody, żebra bestii, palenisko', '3  miejsce Elity: siedzisko czempiona (gracz ma 5 studów)',
     '4  z góry', '5  miejsce Elity: palenisko w murze tarasu', '6  zagroda i topór olbrzyma')
M = Image.new('RGB', (1600, 1500), (16, 20, 34))
d = ImageDraw.Draw(M)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
for i, t in enumerate(T):
    x, y = i % 2 * 800, i // 2 * 500
    M.paste(Image.open(os.path.join(HERE, 'v03_%d.png' % (i + 1))).convert('RGB').resize((800, 500), Image.LANCZOS), (x, y))
    d.rectangle((x, y, x + d.textlength(t, font=f) + 14, y + 24), fill=(16, 20, 34))
    d.text((x + 7, y + 3), t, font=f, fill=(230, 236, 250))
M.save(os.path.join(HERE, 'v03_montaz.png'))
