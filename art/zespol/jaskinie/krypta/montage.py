"""python3 montage.py renders_dir : the card v01_karta.jpg (o_* = today, w_* = v01)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 50 + 360 + 720 + 360 * 3 + 40), '#0C1418'); dr = ImageDraw.Draw(im)
dr.text((16, 11), 'Krypta Zapomnianych: wnętrze jaskini, v01', '#F2E6CC', f(23, '-Bold'))


def put(n, x, y, w, t):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 18, y + 27), '#0C1418'); dr.text((x + 9, y + 4), t, '#F2E6CC', f(16))


for i, (n, t) in enumerate((('o_today', 'DZIŚ: Sala Kolumn'), ('w_today', 'NOWE: ta sama kamera'), ('w_hall', 'Sala Kolumn: dwaj strażnicy bramy w zimnym świetle'), ('w_well', 'Studnia Dusz'),
                            ('w_oss', 'Ossuarium: ściany czaszek, żyrandol z kości'), ('w_skull', 'Sanktuarium: czaszka w koronie'), ('w_founder', 'Krypta Rodowa: grób założyciela'),
                            ('w_cortege', 'Galeria Grobów: kamienny kondukt'), ('w_ante', 'Przedsionek: brama bossa zostaje wolna'))):
    if i < 2: put(n, i * 640, 50, 640, t)
    elif i == 2: put(n, 0, 410, 1280, t)
    else: put(n, (i - 3) % 2 * 640, 1130 + (i - 3) // 2 * 360, 640, t)
dr.text((16, 2219), sys.argv[2], '#B9C6C8', f(17))
im.save(os.path.join(here, 'v01_karta.jpg'), quality=88); print(im.size)
