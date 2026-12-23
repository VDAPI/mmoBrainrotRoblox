# Karta-montaż z siedmiu renderów v4: python3 montage.py v4 [plik]. Opisuje też rzut z góry (2 piksele na stud).
import math
import os
import re
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v4'
val = dict(p.split('=') for p in open(os.path.join(HERE, V + '_stats.txt')).readline().split() if '=' in p)
BG, FG, ICE, OR = (12, 18, 28), (226, 238, 246), (140, 214, 255), (255, 168, 90)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
font = lambda n, b=False: ImageFont.truetype(F + ('-Bold.ttf' if b else '.ttf'), n)
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.jpg')).convert('RGB') for i in range(1, 8)}


def tag(d, x, y, t, f, fill=FG):
    w = d.textlength(t, font=f)
    d.rectangle((x - 5, y - 3, x + w + 6, y + f.size + 5), fill=BG)
    d.text((x, y), t, font=f, fill=fill)


# the plan: Blender (x, y) -> pixel; labels, the scale bar, a ring round every player
g = im[2].copy()
d = ImageDraw.Draw(g)
P = lambda x, y: (620 + 2 * x, 620 - 2 * (y - 30))
f = font(19, True)
src = open(os.path.join(HERE, 'build.py')).read()
for x, y, _ in eval(re.search(r'fight = (\[.*?\])\n', src, re.S).group(1)):
    a, b = P(x, y)
    d.ellipse((a - 9, b - 9, a + 9, b + 9), outline=(255, 236, 130), width=2)
a, b = P(-135, 0), P(135, 0)
y = P(0, -20)[1]
d.line((a[0], y, b[0], y), fill=ICE, width=3)
for x, s in ((a[0], 1), (b[0], -1)):
    d.polygon([(x, y), (x + 14 * s, y - 7), (x + 14 * s, y + 7)], fill=ICE)
tag(d, 700, y - 32, 'plac 270 studów', f, ICE)
tag(d, 14, 40, 'przerywana linia: stary plac v3, 156', font(17, True), OR)
tag(d, P(0, 14)[0] - 78, P(0, 44)[1] - 8, 'Hrimvald, 68 wys.', font(17, True))
tag(d, 14, 72, 'żółte kółka: 20 graczy', font(17, True), (255, 236, 130))
tag(d, 548, 214, 'tron króla', f)
tag(d, 568, 1150, 'wejście 62', f)
tag(d, 1076, 560, 'wejście 52', f)
tag(d, 60, 560, 'wejście 50', f)
tag(d, 1010, 1010, 'Lodowa Strażnica', font(17))
tag(d, 20, 1205, 'Twierdza Lodowych Olbrzymów', font(17))
d.rectangle((900, 1186, 1230, 1232), fill=BG)
for i in range(5):
    d.rectangle((915 + 40 * i, 1212, 955 + 40 * i, 1222), fill=FG if i % 2 == 0 else (90, 110, 130))
d.text((915, 1190), '0', font=font(15), fill=FG)
d.text((1100, 1190), '100 studów', font=font(15), fill=FG)
g.save(os.path.join(HERE, f'{V}_2_opis.jpg'), quality=90)

S = 8
M = Image.new('RGB', (1600, 2392), BG)
M.paste(im[1].resize((1600, 900), Image.LANCZOS), (0, 44))
y1 = 44 + 900 + S
M.paste(g.resize((796, 796), Image.LANCZOS), (0, y1))                          # the plan
h = 394
fit = lambda i, w, hh: (lambda r: r.crop(((r.width - w) // 2, (r.height - hh) // 2, (r.width - w) // 2 + w, (r.height - hh) // 2 + hh)))(
    im[i].resize((max(w, round(hh * 16 / 9)), round(max(w, round(hh * 16 / 9)) * 9 / 16)), Image.LANCZOS))
M.paste(fit(3, 796, h), (804, y1))
M.paste(fit(6, 796, h), (804, y1 + h + S))
y2 = y1 + 796 + S
r = 2392 - y2
w3 = 528
for k, i in enumerate((4, 5, 7)):
    M.paste(fit(i, w3, r // 1 if r < 300 else 297), (k * (w3 + S), y2))
d = ImageDraw.Draw(M)
n = f"{int(val['placed']):,}".replace(',', ' ')
d.text((16, 9), f'Kurhan Hrimvalda  {V}', font=font(23, True), fill=FG)
d.text((325, 13), f"plac 270 studów (było 156) · 9 tronów, najwyższy 392 (było 216) · brama 108 × 120 · {n} trójkątów, {val['scene_parts']} części, 10 lamp", font=font(16), fill=(160, 182, 198))
f = font(17)
for x, y, t in ((10, 54, '1  z oczu gracza w głównym wejściu: Hrimvald na środku, 15 graczy'), (10, y1 + 2, '2  z góry'),
                (814, y1 + 8, '3  z drogi znad jeziora, 513 studów'), (814, y1 + h + S + 8, '6  gracz w biegu tuż przy bossie, za nim wolne miejsce'),
                (10, y2 + 8, '4  boczne wejście, grupa 10 graczy'), (w3 + S + 10, y2 + 8, '5  brama: król z niej wychodzi'), (2 * (w3 + S) + 10, y2 + 8, '7  plecy tronów przy wejściu')):
    tag(d, x, y, t, f)
M = M.crop((0, 0, 1600, y2 + 297))
M.save(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, f'{V}_karta.jpg'), quality=89)
print(M.size)
