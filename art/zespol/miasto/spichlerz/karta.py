"""Montage 1280x1080: shot 1 large on top (1280x720), shots 2 and 3 below (640x360 each), with a caption strip."""
import sys
from PIL import Image, ImageDraw
v = sys.argv[1]
here = __file__.rsplit('/', 1)[0]
W, H = 1280, 1080


def fit(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


out = Image.new('RGB', (W, H), (20, 24, 34))
out.paste(fit(Image.open('%s/%s_1.png' % (here, v)).convert('RGB'), 1280, 720), (0, 0))
out.paste(fit(Image.open('%s/%s_2.png' % (here, v)).convert('RGB'), 638, 358), (0, 722))
out.paste(fit(Image.open('%s/%s_3.png' % (here, v)).convert('RGB'), 638, 358), (642, 722))
d = ImageDraw.Draw(out)
d.text((14, 12), 'miasto.spichlerz %s' % v, fill=(255, 220, 170))
out.save('%s/%s_karta.jpg' % (here, v), quality=90)
print('saved', v)
