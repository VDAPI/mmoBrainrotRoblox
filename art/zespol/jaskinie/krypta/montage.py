"""python3 montage.py renders_dir : the card v02_karta.jpg (o_* = today, w_* 1280x720, x_* small)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 50 + 360 + 510 + 360 * 4 + 40), '#0C1418'); dr = ImageDraw.Draw(im)
dr.text((16, 11), 'Krypta Zapomnianych: wnętrze jaskini, v02', '#F2E6CC', f(23, '-Bold'))


def put(n, x, y, w, t, crop=None):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS).crop(crop or (0, 0, w, w * 9 // 16)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 18, y + 27), '#0C1418'); dr.text((x + 9, y + 4), t, '#F2E6CC', f(16))


for i, (n, t) in enumerate((('o_today', 'DZIŚ: Sala Kolumn'), ('x_today', 'NOWE: ta sama kamera'), ('w_hall', 'Sala Kolumn: strażnicy bramy, nisze królów, arkady'), ('w_alley', 'Sala Kolumn: aleja filarów z rycerzami'),
                            ('w_barr', 'Koszary Martwych: zbrojownia rodu'), ('w_founder', 'Krypta Rodowa: śpiący założyciel i król w niszy'), ('x_well', 'Studnia Dusz: wir w wyższym łuku'), ('x_weep', 'Studnia Dusz: płaczące twarze (nowe)'),
                            ('x_skull', 'Sanktuarium: pęknięta czaszka w ścianie'), ('x_cortege', 'Galeria Grobów: kamienny kondukt'), ('x_oss', 'Ossuarium: żyrandol bez środkowej czaszki'))):
    if i < 2: put(n, i * 640, 50, 640, t)
    elif i == 2: put(n, 0, 410, 1280, t, (0, 70, 1280, 580))
    else: put(n, (i - 3) % 2 * 640, 920 + (i - 3) // 2 * 360, 640, t)
dr.text((16, 2369), sys.argv[2], '#B9C6C8', f(17))
im.save(os.path.join(here, 'v02_karta.jpg'), quality=88); print(im.size)
