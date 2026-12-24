"""python3 montage.py renders_dir "footer": the card v02_karta.jpg (o_* = today, f_* = new, the same camera), v02_1..11.jpg and the side views v02_boki.jpg."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)


def put(im, n, x, y, w, t, h=None):
    dr = ImageDraw.Draw(im); p = Image.open(f'{d}/{n}.jpg'); p = p.resize((w, w * 9 // 16), Image.LANCZOS); h = h or p.height; c = (p.height - h) // 2
    im.paste(p.crop((0, c, w, c + h)), (x, y)); q = dr.textlength(t, f(16))
    dr.rectangle((x, y, x + q + 16, y + 26), '#121215'); dr.text((x + 8, y + 3), t, '#F2E6CC', f(16))


im = Image.new('RGB', (1280, 2400), '#121215'); dr = ImageDraw.Draw(im); dr.text((16, 12), 'Lodowa Grota: wnętrze jaskini, v02', '#F2E6CC', f(22, '-Bold')); y = 50
for row in ((('o_falls2', 'DZIŚ: Lodospady'), ('f_falls2', 'NOWE: ta sama kamera')), (('f_falls2', 'Lodospady: trzy różne lodospady, światło ze szczelin, jezioro z krą'),),
            (('f_mam', 'Mamut w lodzie i trzej zaginieni traperzy'), ('f_throne', 'Tron Króla Yeti: ciosy, skóry, zrabowane latarnie')), (('f_chim2', 'Komin Harpii: najwyższe gniazdo na tle nieba'), ('f_needle', 'Iglice z gniazdami i obóz wspinaczy')),
            (('f_den', 'Wilcze Legowisko: nora watahy pod nawisem lodu'), ('f_cond', 'Zamarznięty strumień i nory')), (('f_in', 'Wejście: obóz traperów, w głębi lodospady'), ('f_king', 'Leże: tron i ściana z mamutem'))):
    for i, (n, t) in enumerate(row):
        put(im, n, i * 640, y, 1280 if len(row) == 1 else 640, t, 510 if len(row) == 1 else None)
    y += 510 if len(row) == 1 else 360
dr.text((16, 2368), sys.argv[2], '#C9C2B0', f(16)); im.save(os.path.join(here, 'v02_karta.jpg'), quality=90)
for k, n in enumerate('falls2 near king mam throne chim2 needle den cond in exitc'.split(), 1):
    Image.open(f'{d}/f_{n}.jpg').save(os.path.join(here, f'v02_{k}.jpg'), quality=88)
im = Image.new('RGB', (1280, 1080), '#121215')
for k, (n, t) in enumerate((('sice', 'icicles_01 z boku'), ('sice2', 'icicles_02 z boku'), ('sneed', 'needles z boku'), ('sbiv', 'bivouac z boku'), ('sarch', 'arch z boku i lodospady'), ('fright', 'prawy lodospad z bliska'))):
    put(im, 'f_' + n, k % 2 * 640, k // 2 * 360, 640, t)
im.save(os.path.join(here, 'v02_boki.jpg'), quality=88)
