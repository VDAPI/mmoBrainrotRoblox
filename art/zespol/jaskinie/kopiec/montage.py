"""v02_karta.jpg: 'dziś' beside 'nowe' from the same camera, then the rooms. python3 montage.py <dir with dzis_r2.jpg>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__))
W = 1280
F = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)
rows = [('v02_1.jpg', 'Sala 2: wioska goblinów (beczka-dom, chatka pod wozem, kocioł, kładki)'), ('v02_2.jpg', 'Sala 3: wykopy koboldów (rusztowanie, wyciąg, tory)'),
        ('v02_3.jpg', 'Sala 5: jama pająków (wylinka matki, kokony, jaja)')]
h = 560
im = Image.new('RGB', (W, 60 + 360 + 3 * (h + 6) + 6 + 200), '#14120E')
d = ImageDraw.Draw(im)
d.text((16, 14), 'Gobliński Kopiec: wnętrze, wersja 2', font=F(28), fill='#FFD9A0')


def cap(x, y, t, n=20):
    d.rectangle([x, y, x + d.textlength(t, F(n)) + 20, y + n + 14], fill='#14120E')
    d.text((x + 10, y + 5), t, font=F(n), fill='#F2E8D2')


y = 60
for i, (p, t) in enumerate(((os.path.join(sys.argv[1], 'dzis_r2.jpg'), 'dziś'), (os.path.join(H, 'v02_1.jpg'), 'nowe'))):
    im.paste(Image.open(p).resize((637, 358)), (i * 643, y)); cap(i * 643, y, t)
y += 364
for p, t in rows:
    q = Image.open(os.path.join(H, p)); q = q.crop((0, 60, 1280, 60 + h))
    im.paste(q, (0, y)); cap(0, y, t); y += h + 6
for i, (p, t) in enumerate((('v02_4.jpg', 'Sala 4: tron, szyb i gniazdo strażnika'), ('v02_5.jpg', 'Sala 1: brama ze śmieci'), )):
    q = Image.open(os.path.join(H, p)).resize((637, 358)).crop((0, 80, 637, 280))
    im.paste(q, (i * 643, y)); cap(i * 643, y, t, 16)
y += 200
im = im.crop((0, 0, W, y)); print(im.size); im.save(os.path.join(H, 'v02_karta.jpg'), quality=88)
