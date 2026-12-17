"""Post for build_b.py renders (system python3 + PIL): bloom on the lava/lanterns, labels, 1280x1080 montage.

    python3 post.py <dir> <ver>
"""
import sys, os
from PIL import Image, ImageFilter, ImageChops, ImageDraw, ImageFont, ImageEnhance

d, ver = sys.argv[1], sys.argv[2]

def bloom(im):
    im = im.convert('RGB')
    gray = im.convert('L').point(lambda v: 255 if v > 200 else (0 if v < 150 else (v - 150) * 5))
    hot = Image.composite(im, Image.new('RGB', im.size), gray)
    b1 = hot.filter(ImageFilter.GaussianBlur(6))
    b2 = hot.filter(ImageFilter.GaussianBlur(22))
    out = ImageChops.add(im, ImageEnhance.Brightness(b1).enhance(0.55))
    return ImageChops.add(out, ImageEnhance.Brightness(b2).enhance(0.45))

def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

labels = {'1': '1  widok z miasta (ok. 2900 studów)', '2': '2  3/4 z południowego zachodu', '3': '3  na moście przed bramą-ustami (postać 5 st.)'}
ims = {}
for k in '123':
    p = os.path.join(d, f'{ver}_raw_{k}.png')
    if os.path.exists(p):
        ims[k] = bloom(Image.open(p).convert('RGB').resize((1280, 800), Image.LANCZOS))
        ims[k].save(os.path.join(d, f'{ver}_{k}.png'))

if len(ims) == 3:
    W = 1280
    M = Image.new('RGB', (W, 1080), (14, 16, 24))
    top = ims['1'].crop((0, 80, 1280, 720))          # 1280x640
    M.paste(top, (0, 40))
    M.paste(ims['2'].resize((640, 400), Image.LANCZOS), (0, 680))
    M.paste(ims['3'].resize((640, 400), Image.LANCZOS), (640, 680))
    dr = ImageDraw.Draw(M)
    dr.text((14, 9), f'swiat.wulkan {ver}  ·  Kuźnia w wulkanie (wariant B), Spalone Pustkowia (45–70)', font=font(20), fill=(235, 225, 210))
    for (x, y), k in (((10, 50), '1'), ((10, 690), '2'), ((650, 690), '3')):
        f = font(15)
        t = labels[k]
        w = dr.textlength(t, font=f)
        dr.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(10, 12, 18))
        dr.text((x, y), t, font=f, fill=(230, 220, 205))
    M.save(os.path.join(d, f'{ver}_montaz.png'))
    print('MONTAGE', os.path.join(d, f'{ver}_montaz.png'))
