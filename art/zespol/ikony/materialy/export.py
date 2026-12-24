# Raw renders + unique items -> 512 px icons in the owner's folder layout (tools/icons/import_graphics.py --src) and
# the contact sheet podglad.png.   python export.py [name...]
import os, sys
from PIL import Image, ImageDraw
import uniq
from parts import ALL
from fish import SP
from post import finish
from settings import POST

OUT = '/tmp/ikony/materialy'
MAT = list(SP) + ['fish_cuttlefish'] + [f.__name__ for f in ALL]
UNI = list(uniq.GRADES)
for sub in ('Graphics/tylko_2d/materialy', 'Graphics/tylko_2d/unikaty', 'inna_wersja'):
    os.makedirs(f'{OUT}/{sub}', exist_ok=True)
want = sys.argv[1:]
for k in MAT + UNI:
    if want and k not in want:
        continue
    im = uniq.make(k) if k in UNI else finish(Image.open(f'{OUT}/raw/{k}.png'), **POST.get(k, {}))
    im.save(f"{OUT}/Graphics/tylko_2d/{'unikaty' if k in UNI else 'materialy'}/{k}.png", optimize=True)
uniq.make_ember_bow().save(f'{OUT}/inna_wersja/unique_vaelgrath_bow_ogien.png')
A = MAT + UNI
N = 9
o = Image.new('RGB', (N * 150, (len(A) + N - 1) // N * 206), (38, 34, 32))
d = ImageDraw.Draw(o)
for i, k in enumerate(A):
    im = Image.open(f"{OUT}/Graphics/tylko_2d/{'unikaty' if k in UNI else 'materialy'}/{k}.png")
    x, y = i % N * 150 + 11, i // N * 206 + 4
    b = im.resize((128, 128), Image.LANCZOS)
    o.paste(b, (x, y), b)
    s = im.resize((48, 48), Image.LANCZOS)
    o.paste(s, (x + 40, y + 130), s)
    d.text((x - 8, y + 182), k.replace('unique_', 'u_'), fill=(230, 220, 200))
o.save(f'{OUT}/podglad.png')
print(len(MAT), len(UNI))
# Ready 128 px cells for art/icons/src (what import_graphics.py would write; it refuses pet_treat_honey: group "other")
sys.path.insert(0, '/home/user/mmobrainrotroblox/tools/icons')
import import_png
for k in A:
    g, f = ('uniq', 'unikaty') if k in UNI else ('mat', 'materialy')
    os.makedirs(f'{OUT}/src/{g}', exist_ok=True)
    c = import_png.cells_of(f'{g}/{k}', {'b': f'{OUT}/Graphics/tylko_2d/{f}/{k}.png'})[0][1]
    import_png.save_png(c, f'{OUT}/src/{g}/{k}.png')
