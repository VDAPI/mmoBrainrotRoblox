# Contact sheets: sheet.py out.png name... (new icons at 128 and 48 px next to painted icons of the game)
import sys
sys.path.insert(0, '/tmp/ikony/materialy/work')
from PIL import Image, ImageDraw
from cells import cell, C
from post import finish
from settings import POST


def done(k):
    if k.startswith('unique_'):
        import uniq
        return uniq.make_ember_bow() if k.endswith('ember') else uniq.make(k)
    return finish(Image.open(f'/tmp/ikony/materialy/raw/{k}.png'), **POST.get(k, {}))


if __name__ == '__main__':
    big = '-b' in sys.argv
    a = [q for q in sys.argv[2:] if q != '-b']
    S = 300 if big else 128
    N = 5 if big else 10
    W, H = S + 14, S + 74
    o = Image.new('RGB', (N * W, (len(a) + N - 1) // N * H), (38, 34, 32))
    d = ImageDraw.Draw(o)
    for i, k in enumerate(a):
        im = cell(k).resize((S, S), 3) if k in C else done(k).resize((S, S), 1)
        x, y = i % N * W + 7, i // N * H + 4
        o.paste(im, (x, y), im)
        s = im.resize((48, 48), 1)
        o.paste(s, (x, y + S + 2), s)
        d.text((x + 52, y + S + 10), k[:26], fill=(230, 220, 200))
    o.save(sys.argv[1])
