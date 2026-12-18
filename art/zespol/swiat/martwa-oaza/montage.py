"""Montage 1920x1080 for build.py renders: 3/4 game camera (big), approach + player eye (right), top-down footprint
with zone labels and an info panel (bottom).    python3 montage.py [v01]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = '27 746'
FOOT = '132 × 122 st.'


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def label(d, xy, t, sz, fill=(238, 222, 196)):
    f = font(sz)
    x, y = xy
    w = d.textlength(t, font=f)
    d.rectangle((x - 5, y - 4, x + w + 6, y + sz + 5), fill=(12, 12, 18))
    d.text((x, y), t, font=f, fill=fill)


im = {k: Image.open(os.path.join(HERE, '%s_%d.png' % (VER, k))).convert('RGB') for k in (1, 2, 3, 4)}
M = Image.new('RGB', (1920, 1080), (16, 15, 22))
M.paste(im[2].crop((0, 40, 1280, 760)), (0, 0))
M.paste(im[1].crop((0, 40, 1280, 760)).resize((638, 359), Image.LANCZOS), (1282, 0))
M.paste(im[3].crop((0, 40, 1280, 760)).resize((638, 359), Image.LANCZOS), (1282, 361))
top = im[4].crop((0, 40, 1280, 760)).resize((638, 359), Image.LANCZOS)
M.paste(top, (1282, 721))
d = ImageDraw.Draw(M)

# zone labels on the top-down view (ortho 215 studs wide, camera at x = 2)
S = 1280 / 215.0


def tp(x, y):
    return 1282 + (640 + (x - 2) * S) / 2, 721 + (400 - y * S - 40) / 2


for (x, y), t in (((-6, 8), 'niecka'), ((31, 3), 'studnia'), ((44, -30), 'postój karawan'), ((-44, 42), 'brama-ruina'),
                  ((-30, -33), 'szkielet'), ((38, 38), 'gniazda'), ((-50, -42), 'gniazda'), ((-2, -46), 'pole'),
                  ((-52, -2), 'pole'), ((12, 46), 'pole')):
    px, py = tp(x, y)
    label(d, (px - 20, py - 7), t, 12, (255, 214, 150) if t != 'pole' else (170, 220, 200))
x0, y0 = tp(-62, -58)
d.rectangle((x0, y0 - 2, x0 + 50 * S / 2, y0 + 2), fill=(240, 230, 210))
label(d, (x0, y0 - 24), '50 st.', 12)

# info panel
P = (0, 721, 1280, 1080)
d.rectangle(P, fill=(20, 19, 27))
label(d, (24, 744), 'swiat.martwa-oaza %s  ·  Martwa Oaza, Spalone Pustkowia (45–70)  ·  expowisko' % VER, 24)
lines = [
    'obrys %s (cel ~130 × 120), wys. 21 st. (filar bramy), %s trójkątów (limit ~30 000), 9 obiektów + znacznik __ref' % (FOOT, TRIS),
    'niecka: wyschnięty staw 52 × 38 st. zapadnięty 2.4 st., spękane płyty błota, ostatnia mętna kałuża, trzciny, łódź',
    'palmy: 18 spalonych i uschniętych palm daktylowych, 3 powalone, 4 pniaki (2 tlą się), suche krzaki',
    'postój karawan (SE): mury z cegły mułowej, podarta i zawalona markiza, 3 rozbite wozy, skrzynie, dzbany, worki',
    'studnia (E): sucha kamienna cembrowina, złamany kołowrót, lina, wiadro, pęknięte koryto',
    'brama-ruina (NW): stojący filar z wymyślonymi glifami wody i turkusowym pasem, złamany filar, zwalone nadproże',
    'kości: wielki szkielet bestii, 10 czaszek, szkielet juczaka;  gniazda skorpionów/żuków: 12 nor w 4 skupiskach',
    'zielone „pole” = szerokie otwarte połacie piasku pod spawn potworów (S, W, NE); wydmy popiołu na N i W',
]
f = font(17)
for i, t in enumerate(lines):
    d.text((24, 790 + i * 34), t, font=f, fill=(214, 204, 186))

label(d, (14, 12), '2  3/4 z góry (kamera gry)', 18)
label(d, (1294, 10), '1  podejście szlakiem karawan', 15)
label(d, (1294, 371), '3  z oczu gracza: brzeg niecki, postać 5 st.', 15)
label(d, (1294, 731), '4  z góry: obrys i strefy', 15)
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok')
