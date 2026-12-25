"""Montage 1280x1080 of the renders (system python3 + PIL): python3 montage.py [v02]  (v01's own layout: git history)"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
NAME = {'turnie-wywern': 'Turnie Wywern', 'skaly-harpii': 'Skały Harpii'}[os.path.basename(HERE)]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
for i, (box, label) in enumerate((((0, 0, 1280, 780), '%s %s  ·  droga dojścia' % (NAME, V)), ((0, 784, 424, 1080), 'gniazdo matki'),
                                  ((428, 784, 852, 1080), 'miejsce Elity'), ((856, 784, 1280, 1080), 'z góry')), 1):
    im = Image.open(os.path.join(HERE, '%s_%d.png' % (V, i))).convert('RGB')
    w, h = box[2] - box[0], box[3] - box[1]
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    M.paste(im.crop((x, y, x + w, y + h)), box[:2])
    d = ImageDraw.Draw(M)
    f = ImageFont.truetype(F, 20 if i == 1 else 14)
    d.rectangle((box[0], box[1], box[0] + d.textlength(label, font=f) + 16, box[1] + f.size + 10), fill=(16, 20, 34))
    d.text((box[0] + 8, box[1] + 4), label, font=f, fill=(230, 236, 250))
M.save(os.path.join(HERE, '%s_montaz.png' % V))
