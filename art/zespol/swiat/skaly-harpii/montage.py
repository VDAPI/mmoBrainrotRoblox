"""Montage 1920x1080 from build.py renders (system python3 + PIL): python3 montage.py [v01]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v01'
ST = open(os.path.join(HERE, 'stats.txt')).read()
TRIS = int(ST.split('tris=')[1].split()[0])
SIZE = ST.split('size=')[1].split()[0]
sx, sy, sz = [float(v) for v in SIZE.split('x')]
BG = (16, 20, 34)
FG = (230, 236, 250)
DIM = (170, 182, 210)


def font(sz_, bold=False):
    p = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else '')
    return ImageFont.truetype(p, sz_)


im = [Image.open(os.path.join(HERE, '%s_%d.png' % (V, i))).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1920, 1080), BG)
M.paste(im[0], (0, 44))
M.paste(im[1].resize((640, 400), Image.LANCZOS), (1280, 44))
M.paste(im[2].resize((640, 400), Image.LANCZOS), (1280, 444))
d = ImageDraw.Draw(M)

# plan (top-down ortho, scale 150 studs over 800 px, centre (0, 2)), zone letters
PS = 232
plan = im[3].resize((PS, PS), Image.LANCZOS)
px0, py0 = 1290, 846
M.paste(plan, (px0, py0))


def P(x, y):
    return px0 + (x / 150 + 0.5) * PS, py0 + (0.5 - (y - 2) / 150) * PS


ZONES = [('A', 0, -40, 'plac u podnóża (otwarty, potwory)'), ('B', -12, -15, 'kręta rampa na płaskowyż'),
         ('C', 4, 8, 'płaskowyż bitwy (46×36, wys. 14.6)'), ('D', -6, 23, 'gniazdo matki: 3 jaja, łupy, sztandar'),
         ('E', -42, 2, 'zamarznięty wodospad i staw'), ('F', -17, 44, 'skalny łuk z gniazdem'),
         ('G', 2, 52, 'najwyższa iglica (46 + gniazdo)')]
fz = font(13, True)
for k, x, y, _ in ZONES:
    cx, cy = P(x, y)
    d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=(250, 196, 90), outline=(20, 20, 30))
    d.text((cx - 4.5, cy - 8), k, font=fz, fill=(20, 20, 30))
d.rectangle((px0, py0, px0 + PS, py0 + PS), outline=(90, 100, 130))
# legend next to the plan
fl = font(14)
for i, (k, _, _, t) in enumerate(ZONES):
    d.text((px0 + PS + 12, py0 + 4 + i * 22), '%s  %s' % (k, t), font=fl, fill=FG)
d.text((px0 + PS + 12, py0 + 4 + 7 * 22 + 6), 'plan z góry, wejście od dołu (−Z gry)', font=font(12), fill=DIM)

# header
d.text((14, 10), 'Skały Harpii  %s' % V, font=font(22, True), fill=FG)
d.text((250, 14), 'Lodowe Szczyty (70–100) · gniazda harpii, harpie nurkują stadem z iglic · obrys %.0f×%.0f studów, '
       'wys. %.0f · %s tri · world_harpy_rocks_01' % (sx, sy, sz - 1.4, '{:,}'.format(TRIS).replace(',', ' ')),
       font=font(16), fill=DIM)
# shot labels
for x, y, t in ((10, 54, '1  podejście drogą do stóp rampy (postać 5 st. przy rampie i na placu)'),
                (1290, 54, '2  3/4 z góry (kamera gry)'),
                (1290, 454, '3  z oczu gracza na płaskowyżu (gniazdo matki, łuk)')):
    f = font(15)
    w = d.textlength(t, font=f)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=BG)
    d.text((x, y), t, font=f, fill=FG)
# bottom-left text panel
lines = [
    ('Co jest w modelu', True),
    ('· 12 skalnych iglic ze stopniami śniegu i soplami (18–46 studów), 6 wąskich półek, naturalny łuk między iglicami', False),
    ('· 12 gniazd z gałęzi, kości i podartych szmat: na iglicach, półkach, łuku, płaskowyżu i u podnóża', False),
    ('· 13 olbrzymich jaj, kradzione błyskotki (złote kielichy, stosy monet, korona, srebrne talerze, klejnoty), pióra wszędzie', False),
    ('· zamarznięty wodospad ze stawem, kryształy lodu, szkielety ofiar i stosy kości (bez krwi), znaki z kości i szmat na rampie', False),
    ('· latarnia i totem myśliwych u stóp rampy; skradziony sztandar Lodowej Strażnicy w gnieździe matki', False),
    ('Tylko w renderze: teren, droga, sosny, dalekie szczyty, sylwetki harpii na niebie, postacie 5 st.', False),
]
y = 852
for t, b in lines:
    d.text((14, y), t, font=font(16 if b else 14, b), fill=FG if b or not t.startswith('Tylko') else DIM)
    y += 30 if b else 25
d.line((1280, 44, 1280, 1080), fill=BG, width=3)
d.line((1280, 444, 1920, 444), fill=BG, width=3)
M.save(os.path.join(HERE, '%s_montaz.png' % V))
print('ok')
