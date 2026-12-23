"""python3 montage.py renders_dir : the card v02_karta.jpg (o_* = today, w_* = v02, the same cameras)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 56 + 360 * 3 + 720 + 360), '#10131F')
dr = ImageDraw.Draw(im)
dr.text((16, 13), 'Kryjówka Przemytników: wnętrze jaskini, v02', '#F2E6CC', f(24, '-Bold'))


def put(n, x, y, w, t):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS), (x, y))
    q = dr.textlength(t, f(17))
    dr.rectangle((x, y, x + q + 18, y + 28), '#10131F')
    dr.text((x + 9, y + 4), t, '#F2E6CC', f(17))


for i, (n, t) in enumerate((('s3', 'Sala Rady'), ('s2', 'Przystań'), ('s4', 'Komnata Herszta'))):
    put('o_' + n, 0, 56 + i * 360, 640, f'dziś: {t}')
    put('w_' + n, 640, 56 + i * 360, 640, f'nowe: {t}')
put('w_s3b', 0, 1136, 1280, 'Sala Rady: mosty linowe do budki pod stropem, galerie, księżyc przez dziurę w skale')
put('w_s1', 0, 1856, 640, 'Wejście: strażnica nad drogą')
put('w_s5', 640, 1856, 640, 'Zagroda Dzików: boksy i ogrodzenia')
im.save(os.path.join(here, 'v02_karta.jpg'), quality=90)
print(im.size)
