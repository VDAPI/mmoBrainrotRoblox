"""v3_karta.jpg 1280x1080 with a caption: the road view, below it the side and the view out of the gate."""
import os
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__))
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', s)
im = lambda i: Image.open(f'{D}/v3_{i}.png').convert('RGB')
k = Image.new('RGB', (1280, 1080), (20, 24, 36))
k.paste(im(1).crop((0, 90, 1280, 756)), (0, 0))
for i in (2, 3):
    k.paste(im(i).resize((640, 400), Image.LANCZOS).crop((0, 10, 640, 390)), ((i - 2) * 640, 700))
d = ImageDraw.Draw(k)
d.text((12, 673), 'mosty zwodzone v3   starszy kamień, ciemniejsze deski, błoto tylko przy drodze, droga na osi mostu',
       fill=(230, 220, 200), font=F(18))
d.line((640, 700, 640, 1080), fill=(20, 24, 36), width=3)
k.save(f'{D}/v3_karta.jpg', quality=91)
