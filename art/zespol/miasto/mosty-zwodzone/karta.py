import sys, os
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
for v in sys.argv[1:]:
    I = [Image.open(f'{D}/v{v}_{i}.png').convert('RGB') for i in (1, 2, 3)]
    k = Image.new('RGB', (1280, 1080), '#10141F')
    a = I[0].resize((1280, 800)).crop((0, 60, 1280, 740))
    k.paste(a, (0, 0))
    for i in (1, 2):
        k.paste(I[i].resize((636, 398)).crop((0, 1, 636, 397)), ((i - 1) * 644, 684))
    k.save(f'{D}/v{v}_karta.jpg', quality=90)
