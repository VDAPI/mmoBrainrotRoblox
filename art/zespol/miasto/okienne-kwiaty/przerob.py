"""miasto.okienne-kwiaty: the red blocks in the window boxes of three townhouses become small clumps of flowers.

Reads ../lzejsze/dom_{2f,3f,waska}.glb and writes the same files here. Only the `*_kwiaty__*` mesh changes: every block
standing in a box (a piece over the `*_liscie__*` mesh) becomes three faceted clumps of different size just above the
leaves. Everything else in the file (other meshes, names, materials, nodes) is copied byte for byte, and so are the
pieces of `kwiaty` that are not in a box (the shop banner of dom_2f).

python3 art/zespol/miasto/okienne-kwiaty/przerob.py [--render]     (--render: the before / after sheet po.jpg)
"""
import json, math, os, random, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'lzejsze')
HOUSES = ('2f', '3f', 'waska')


def load(path):
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    m = struct.unpack('<I', d[20 + n:24 + n])[0]
    return json.loads(d[20:20 + n]), d[28 + n:28 + n + m]


def view(g, b, i):
    v = g['bufferViews'][i]
    o = v.get('byteOffset', 0)
    return b[o:o + v['byteLength']]


def read(g, b, i):
    a = g['accessors'][i]
    raw = view(g, b, a['bufferView'])[a.get('byteOffset', 0):]
    k = {'SCALAR': 1, 'VEC3': 3}[a['type']]
    f = {5126: 'f', 5123: 'H', 5125: 'I'}[a['componentType']]
    q = struct.unpack_from('<%d%s' % (k * a['count'], f), raw)
    return q if k == 1 else [q[j:j + 3] for j in range(0, len(q), 3)]


def triangles(g, b, word):
    me = next(m for m in g['meshes'] if '_%s__' % word in m['name'])
    pr = me['primitives'][0]
    p, ix = read(g, b, pr['attributes']['POSITION']), read(g, b, pr['indices'])
    return pr, [tuple(p[i] for i in ix[j:j + 3]) for j in range(0, len(ix), 3)]


def pieces(tris):
    """Triangles grouped by shared corners."""
    key = lambda v: tuple(round(c, 3) for c in v)
    out = []
    for t in tris:
        ks = {key(v) for v in t}
        hit = [o for o in out if o[0] & ks]
        for o in hit:
            ks |= o[0]
            out.remove(o)
        out.append((ks, sum((o[1] for o in hit), []) + [t]))
    return [o[1] for o in out]


def bounds(tris):
    vs = [v for t in tris for v in t]
    return [min(v[a] for v in vs) for a in range(3)], [max(v[a] for v in vs) for a in range(3)]


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def normal(t):
    (ax, ay, az), (bx, by, bz) = sub(t[1], t[0]), sub(t[2], t[0])
    n = (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)
    k = math.sqrt(sum(c * c for c in n)) or 1.0
    return tuple(c / k for c in n)


def clump(c, r, h, seg, r0, lo, hi):
    """Cut faceted dome: a wide ring in the leaves, a narrower tilted ring, a low off-centre tip or a flat cut."""
    x, y, z = c
    a0 = r0.uniform(0, 6.28)
    tilt = r0.uniform(0, 6.28)
    m = r * 1.1  # the whole clump stays over the leaves: it has no underside
    x, z = min(hi[0] - m, max(lo[0] + m, x)), min(hi[2] - m, max(lo[2] + m, z))

    def ring(k, dy, off, lean):
        out = []
        for i in range(seg):
            a = a0 + off - 2 * math.pi * i / seg + r0.uniform(-0.14, 0.14)
            q = r * k * r0.uniform(0.9, 1.1)
            out.append((x + math.cos(a) * q, y + dy + lean * math.cos(a - tilt) + r0.uniform(-0.012, 0.012),
                        z + math.sin(a) * q))
        return out
    low, up = ring(1.0, 0.0, 0.0, 0.0), ring(0.8 if seg > 4 else 0.7, h * (0.64 if seg > 4 else 0.92), -math.pi / seg, h * 0.09)
    ts = []
    for i in range(seg):
        j = (i + 1) % seg
        ts += [(low[i], low[j], up[i]), (low[j], up[j], up[i])]
    if seg > 4:  # the two bigger ones get a blunt tip
        tip = (x + r * 0.12, y + h, z - r * 0.08)
        ts += [(up[i], up[(i + 1) % seg], tip) for i in range(seg)]
    else:
        ts += [(up[0], up[i], up[i + 1]) for i in range(1, seg - 1)]
    assert all(sum(n * (q - o) for n, q, o in zip(normal(t), t[0], (x, y - 0.05, z))) > 0 for t in ts), 'face turned in'
    return ts


def flowers(block, box, rnd):
    """Three clumps in the place of one block: a big one, a middle one, a small one, inside the leaf box."""
    lo, hi = bounds(block)
    w = hi[0] - lo[0]
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    leaf = box[1][1] - 0.035  # the clumps grow out of the leaves
    top = hi[1]
    s = rnd.choice((-1, 1))
    t = rnd.choice((-1, 1))
    L = [c + 0.02 for c in box[0]]
    H = [c - 0.02 for c in box[1]]
    ts = clump((cx + s * w * 0.2, leaf, cz + t * 0.05), rnd.uniform(0.2, 0.225), top - leaf + 0.0, 5, rnd, L, H)
    ts += clump((cx - s * w * 0.4, leaf, cz - t * 0.09), rnd.uniform(0.145, 0.17), (top - leaf) * rnd.uniform(0.6, 0.75), 5,
                rnd, L, H)
    ts += clump((cx - s * w * 0.12, leaf, cz + t * 0.15), rnd.uniform(0.115, 0.135), (top - leaf) * rnd.uniform(0.38, 0.5), 4,
                rnd, L, H)
    return ts


def convert(name):
    g, b = load(os.path.join(SRC, 'dom_%s.glb' % name))
    pr, tris = triangles(g, b, 'kwiaty')
    boxes = [bounds(p) for p in pieces(triangles(g, b, 'liscie')[1])]
    rnd = random.Random('kwiaty' + name)
    out, n = [], 0
    for p in sorted(pieces(tris), key=lambda p: bounds(p)[0]):
        lo, hi = bounds(p)
        box = next((x for x in boxes if hi[0] > x[0][0] and lo[0] < x[1][0] and abs(lo[1] - x[1][1]) < 0.3), None)
        out += flowers(p, box, rnd) if box else p
        n += box is not None
    # flat shaded, three own corners per triangle; the first part keeps its accessors' places in the file
    pos = [v for t in out for v in t]
    nor = [k for t in out for k in [normal(t)] * 3]
    A = g['accessors']
    new = {}
    for acc, vals in ((pr['attributes']['POSITION'], pos), (pr['attributes']['NORMAL'], nor)):
        new[A[acc]['bufferView']] = b''.join(struct.pack('<3f', *v) for v in vals)
        A[acc]['count'] = len(vals)
    pa = A[pr['attributes']['POSITION']]
    f32 = [struct.unpack('<3f', struct.pack('<3f', *v)) for v in pos]
    pa['min'], pa['max'] = [min(v[a] for v in f32) for a in range(3)], [max(v[a] for v in f32) for a in range(3)]
    ia = A[pr['indices']]
    new[ia['bufferView']] = struct.pack('<%dH' % len(pos), *range(len(pos)))
    ia['count'], ia['componentType'] = len(pos), 5123
    blob = b''
    for i, v in enumerate(g['bufferViews']):
        raw = new.get(i, view(g, b, i))
        v['byteOffset'], v['byteLength'] = len(blob), len(raw)
        blob += raw + b'\0' * (-len(raw) % 4)
    g['buffers'][0]['byteLength'] = len(blob)
    js = json.dumps(g, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(os.path.join(HERE, 'dom_%s.glb' % name), 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
    print(name, 'blocks', n, 'kwiaty', len(tris), '->', len(out), 'kwiaty box', pa['min'], pa['max'])


def render():
    import bpy
    from mathutils import Vector
    from PIL import Image, ImageDraw
    shots = {'2f': ((0.3, -12.6, 8.9), (0.15, -8.3, 7.85)), '3f': ((3.3, -11.4, 8.9), (3.7, -7.6, 7.95)),
             'waska': ((0.6, -13.6, 8.9), (0.0, -9.7, 7.95))}
    W, H = 600, 400
    sheet = Image.new('RGB', (2 * W, 3 * H))
    for row, name in enumerate(HOUSES):
        for col, d in enumerate((SRC, HERE)):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=os.path.join(d, 'dom_%s.glb' % name))
            sc = bpy.context.scene
            sc.render.engine = 'CYCLES'
            sc.cycles.samples, sc.cycles.use_denoising = 12, True
            sc.render.threads_mode, sc.render.threads = 'FIXED', 4
            sc.render.resolution_x, sc.render.resolution_y = W, H
            sc.view_settings.view_transform = 'Standard'
            sc.world = bpy.data.worlds.new('w')
            sc.world.use_nodes = True
            bg = sc.world.node_tree.nodes['Background']
            bg.inputs[0].default_value, bg.inputs[1].default_value = (0.45, 0.55, 0.8, 1), 0.7
            sd = bpy.data.lights.new('s', 'SUN')
            sd.energy, sd.color = 2.6, (1, 0.8, 0.62)
            so = bpy.data.objects.new('s', sd)
            so.rotation_euler = (math.radians(48), 0, math.radians(35))
            sc.collection.objects.link(so)
            cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
            cam.location = Vector(shots[name][0])
            cam.rotation_euler = (Vector(shots[name][1]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            cam.data.lens = 34
            sc.collection.objects.link(cam)
            sc.camera = cam
            tmp = os.path.join('/tmp', 'kwiaty_%s_%d.png' % (name, col))
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            im = Image.open(tmp).convert('RGB')
            ImageDraw.Draw(im).text((8, 8), 'dom_%s %s' % (name, ('przed', 'po')[col]), fill='white')
            sheet.paste(im, (col * W, row * H))
            os.remove(tmp)
    sheet.save(os.path.join(HERE, 'po.jpg'), quality=85)


for h in HOUSES:
    convert(h)
if '--render' in sys.argv:
    render()
