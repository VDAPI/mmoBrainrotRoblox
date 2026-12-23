"""python3 montage.py renders_dir "footer": the card v01_karta.jpg (o_* = today, f_* = new, the same cameras) and v01_1..11.jpg."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 2400), '#121215'); dr = ImageDraw.Draw(im)
dr.text((16, 12), 'Lodowa Grota: wnętrze jaskini, v01', '#F2E6CC', f(22, '-Bold'))


def put(n, x, y, w, t, h=None):
    p = Image.open(f'{d}/{n}.jpg'); p = p.resize((w, w * 9 // 16), Image.LANCZOS); h = h or p.height; c = (p.height - h) // 2
    im.paste(p.crop((0, c, w, c + h)), (x, y)); q = dr.textlength(t, f(16))
    dr.rectangle((x, y, x + q + 16, y + 26), '#121215'); dr.text((x + 8, y + 3), t, '#F2E6CC', f(16))


y = 50
for row in ((('o_falls', 'DZIŚ: Lodospady'), ('f_falls', 'NOWE: ta sama kamera')), (('f_falls', 'Lodospady: trzy zamarznięte wodospady, łuk lodu, jezioro z przeręblem'),),
            (('o_king', 'DZIŚ: Leże Króla Yeti'), ('f_king', 'NOWE: tron i ściana z mamutem')), (('f_mam', 'Mamut w lodzie i trzej zaginieni traperzy'), ('f_throne', 'Tron z ciosów i lodu, zrabowane latarnie')),
            (('f_chim', 'Komin Harpii: iglice z gniazdami pod szybem'), ('f_needle', 'Wiszący obóz wspinaczy')), (('f_den', 'Wilcze Legowisko: nora watahy, strumień'), ('f_in', 'Wejście: obóz traperów'))):
    for i, (n, t) in enumerate(row):
        put(n, i * 640, y, 1280 if len(row) == 1 else 640, t, 510 if len(row) == 1 else None)
    y += 510 if len(row) == 1 else 360
dr.text((16, 2368), sys.argv[2], '#C9C2B0', f(16)); im.save(os.path.join(here, 'v01_karta.jpg'), quality=90)
for k, n in enumerate('falls lake king mam throne chim needle wolf den in exit'.split(), 1):
    Image.open(f'{d}/f_{n}.jpg').save(os.path.join(here, f'v01_{k}.jpg'), quality=88)
