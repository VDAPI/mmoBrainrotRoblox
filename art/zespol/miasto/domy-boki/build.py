"""miasto.domy-boki: sides and backs of the five townhouse models. Takes the GLBs that are in the game (zrodla/, see
WPISY.md) and appends flat shaded triangles to their own meshes; nodes, names, materials and the __ref marker are copied.
Only the small back window of the three row houses moves (makes room for the back door).

python3 art/zespol/miasto/domy-boki/build.py      writes v3_<name>.glb here and prints the counts and boxes

A wall's coordinates: u along the wall (Blender y on the left / right wall, x on the back), z up, d out of the wall.
"""
import json
import math
import os
import random
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_TRIS, MAX_GROW = 390, 0.3


# ------------------------------------------------------------------------------------------------------------- GLB file
class Glb:
    def __init__(self, path):
        d = open(path, 'rb').read()
        n = struct.unpack('<I', d[12:16])[0]
        self.g = json.loads(d[20:20 + n])
        b = d[28 + n:]
        self.raw = [b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in self.g['bufferViews']]
        self.mesh = {m['name']: m['primitives'][0] for m in self.g['meshes']}

    def read(self, i):
        a = self.g['accessors'][i]
        k = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        f = {5126: 'f', 5123: 'H', 5125: 'I'}[a['componentType']]
        assert not a.get('byteOffset')
        q = struct.unpack_from('<%d%s' % (k * a['count'], f), self.raw[a['bufferView']])
        return list(q) if k == 1 else [q[j:j + 3] for j in range(0, len(q), 3)]

    def write(self, i, vals):
        a = self.g['accessors'][i]
        if a['type'] == 'VEC3':
            self.raw[a['bufferView']] = b''.join(struct.pack('<3f', *v) for v in vals)
            if 'min' in a:
                f32 = [struct.unpack('<3f', struct.pack('<3f', *v)) for v in vals]
                a['min'], a['max'] = [[fn(v[k] for v in f32) for k in range(3)] for fn in (min, max)]
        else:
            assert max(vals) < 65535
            a['componentType'] = 5123
            self.raw[a['bufferView']] = struct.pack('<%dH' % len(vals), *vals)
        a['count'] = len(vals)

    def box(self):
        """Blender axes, without the marker."""
        lo, hi = [9e9] * 3, [-9e9] * 3
        for name, p in self.mesh.items():
            if name.endswith('__ref'):
                continue
            a = self.g['accessors'][p['attributes']['POSITION']]
            (x0, y0, z0), (x1, y1, z1) = a['min'], a['max']
            lo = [min(p, q) for p, q in zip(lo, (x0, -z1, y0))]
            hi = [max(p, q) for p, q in zip(hi, (x1, -z0, y1))]
        return lo, hi

    def tris(self):
        return sum(self.g['accessors'][p['indices']]['count'] // 3 for n, p in self.mesh.items() if not n.endswith('__ref'))

    def save(self, path):
        blob = b''
        for v, raw in zip(self.g['bufferViews'], self.raw):
            v['byteOffset'], v['byteLength'] = len(blob), len(raw)
            blob += raw + b'\0' * (-len(raw) % 4)
        self.g['buffers'][0]['byteLength'] = len(blob)
        js = json.dumps(self.g, separators=(',', ':')).encode()
        js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)))
            f.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)


# ----------------------------------------------------------------------------------------------------------------- house
class House:
    def __init__(self, name, left, right, back):
        self.name = name
        self.glb = Glb(os.path.join(HERE, 'zrodla', name + '.glb'))
        self.before = self.glb.box(), self.glb.tris()
        self.at = {'L': left, 'P': right, 'T': back}
        self.new = {}
        self.word = {n.split('__')[0].split('_', 1)[1]: n for n in self.glb.mesh if not n.endswith('__ref')}
        self.rnd = random.Random(name)

    def p(self, wall, u, z, d):
        w = self.at[wall]
        return {'L': (w - d, u, z), 'P': (w + d, u, z), 'T': (u, w + d, z)}[wall]

    def face(self, mesh, wall, pts, out):
        """A flat convex face from (u, z, d) corners, turned to `out` (a direction in u, z, d)."""
        q = [self.p(wall, *c) for c in pts]
        o = [a - b for a, b in zip(self.p(wall, *out), self.p(wall, 0, 0, 0))]
        for i in range(1, len(q) - 1):
            t = [q[0], q[i], q[i + 1]]
            a, b = ([t[k][c] - t[0][c] for c in range(3)] for k in (1, 2))
            n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
            k = math.sqrt(sum(c * c for c in n))
            assert k > 1e-6, (mesh, pts)
            if sum(c * e for c, e in zip(n, o)) < 0:
                t, n = t[::-1], [-c for c in n]
            self.new.setdefault(self.word[mesh], []).append((t, [c / k for c in n]))

    def box(self, mesh, wall, u0, u1, z0, z1, d1, faces='ftlr', d0=0.0, dl=None, dr=None):
        """Faces: f front, t top, b underside, l / r the ends at u0 / u1. dl / dr: another depth of the front at an end."""
        dl, dr = (d1 if q is None else q for q in (dl, dr))
        for c in faces:
            pts, out = {
                'f': (((u0, z0, dl), (u1, z0, dr), (u1, z1, dr), (u0, z1, dl)), (0, 0, 1)),
                't': (((u0, z1, d0), (u1, z1, d0), (u1, z1, dr), (u0, z1, dl)), (0, 1, 0)),
                'b': (((u0, z0, d0), (u1, z0, d0), (u1, z0, dr), (u0, z0, dl)), (0, -1, 0)),
                'l': (((u0, z0, d0), (u0, z1, d0), (u0, z1, dl), (u0, z0, dl)), (-1, 0, 0)),
                'r': (((u1, z0, d0), (u1, z1, d0), (u1, z1, dr), (u1, z0, dr)), (1, 0, 0))}[c]
            self.face(mesh, wall, pts, out)

    # -------------------------------------------------------------------------------------------------------- parts
    def shutters(self, wall, c, hw, z0, z1, mesh='okiennice', w=0.66, d=0.13):
        for s in (-1, 1):
            a, b = c + s * hw, c + s * (hw + w)
            drop = self.rnd.uniform(-0.05, 0.05)  # old hinges
            self.box(mesh, wall, min(a, b), max(a, b), z0 + drop, z1 + drop, d, 'fl' if s < 0 else 'fr')

    def window(self, wall, c, z0, z1, w=1.4, sill=0.28, shut='okiennice', stone='kamien', pane='okna'):
        """Pane, one upright bar, stone jambs, lintel and sill, a pair of shutters: 38 triangles."""
        h, j, d = w / 2, 0.26, 0.2
        self.box(pane, wall, c - h, c + h, z0, z1, 0.04, 'f')
        self.box('belki', wall, c - 0.07, c + 0.07, z0, z1, 0.08, 'f')
        self.box('kamien', wall, c - h - j, c - h, z0, z1, d, 'fr')
        self.box('kamien', wall, c + h, c + h + j, z0, z1, d, 'fl')
        self.box('kamien', wall, c - h - j - 0.12, c + h + j + 0.12, z1, z1 + 0.42, d + 0.03, 'ftblr')
        self.box(stone, wall, c - h - j - 0.12, c + h + j + 0.12, z0 - 0.3, z0, sill, 'ftlr')
        if shut:
            self.shutters(wall, c, h + j, z0, z1, shut, 0.62)

    def door(self, wall, c, w, z0, z1, d, leaf=None, straps='metal', j=0.34):
        """Stone jambs and a wide lintel cut at a slant round a door; `leaf` makes the door too."""
        h = w / 2
        if leaf:
            self.box(leaf, wall, c - h, c + h, z0, z1, 0.2, 'f')
        for z in (z0 + (z1 - z0) * 0.24, z0 + (z1 - z0) * 0.74):
            self.box(straps, wall, c - h, c + h * 0.55, z, z + 0.16, 0.23, 'f')
        self.box('kamien', wall, c - h - j, c - h, z0, z1, d, 'flr')
        self.box('kamien', wall, c + h, c + h + j, z0, z1, d, 'flr')
        a, b, zt, e = c - h - j, c + h + j, z1 + 0.56, d + 0.05
        self.face('kamien', wall, ((a, z1, e), (b, z1, e), (b + 0.24, zt, e), (a - 0.24, zt, e)), (0, 0, 1))
        self.face('kamien', wall, ((a, z1, 0), (b, z1, 0), (b, z1, e), (a, z1, e)), (0, -1, 0))
        self.face('kamien', wall, ((a - 0.24, zt, 0), (b + 0.24, zt, 0), (b + 0.24, zt, e), (a - 0.24, zt, e)), (0, 1, 0))
        self.face('kamien', wall, ((a, z1, 0), (a - 0.24, zt, 0), (a - 0.24, zt, e), (a, z1, e)), (-1, 0, 0))
        self.face('kamien', wall, ((b, z1, 0), (b + 0.24, zt, 0), (b + 0.24, zt, e), (b, z1, e)), (1, 0, 0))

    def quoins_end(self, wall, u, s, rows, d=0.15):
        """Side faces of the front's corner blocks. Each (z0, z1, length) runs from the front edge `u` to u + s * length;
        they rise from the wall at the front edge, so no open end shows from the front."""
        for z0, z1, ln in rows:
            a, b = u, u + s * ln
            self.box('kamien', wall, min(a, b), max(a, b), z0, z1, d, *(('fr', 0.0, 0.0) if s > 0 else ('fl', 0.0, None, 0.0)))

    def quoins_back(self, wall, rows, d=0.15):
        """Blocks round the corner of the side wall `wall` and the back."""
        s = -1 if wall == 'L' else 1
        w, y = self.at[wall], self.at['T']
        for z0, z1, a, b in rows:  # a along the side, b along the back
            under = 'b' if z0 > 4 else 't'  # what the street sees of a block above / below the eye
            self.box('kamien', wall, y - a, y + d, z0, z1, d, 'fl' + under)
            u = sorted((w + s * d, w - s * b))
            self.box('kamien', 'T', u[0], u[1], z0, z1, d, ('fr' if s < 0 else 'fl') + under)

    def band(self, mesh, z0, z1, d, front):
        """Plinth or string course round the three walls."""
        edge = 't' if z0 < 0 else 'b'  # the side the street sees
        for wall in 'LP':
            self.box(mesh, wall, front, self.at['T'] + d, z0, z1, d, 'fl', dl=0.1)
            self.box(mesh, wall, front, self.at['T'], z0, z1, d, edge, dl=0.1)
        self.box(mesh, 'T', self.at['L'] - d, self.at['P'] + d, z0, z1, d, 'f' + edge)

    def plinth_stones(self, mesh, wall, u0, u1, n, z1, d):
        """Darker facing stones on the old plinth."""
        cuts = [u0 + (u1 - u0) * (i + (self.rnd.uniform(-0.18, 0.18) if 0 < i < n else 0)) / n for i in range(n + 1)]
        for a, b in zip(cuts, cuts[1:]):
            self.box(mesh, wall, a + 0.04, b - 0.04, -0.5, z1 - self.rnd.uniform(0.06, 0.14), d, 'f')

    def move_back_window(self, dx):
        for w in ('kamien', 'metal'):
            acc = self.glb.mesh[self.word[w]]['attributes']['POSITION']
            v, n = self.glb.read(acc), 0
            for i, (x, z, y) in enumerate(v):
                if -y > 7.99 and abs(x) < 0.99 and 2.1 < z < 4.4:
                    v[i] = (x + dx, z, y)
                    n += 1
            assert n, w
            self.glb.write(acc, v)

    def finish(self):
        for mesh, ts in self.new.items():
            pr = self.glb.mesh[mesh]
            ia, pa, na = pr['indices'], pr['attributes']['POSITION'], pr['attributes']['NORMAL']
            assert set(pr['attributes']) == {'POSITION', 'NORMAL'}, pr
            pos, nor, idx = self.glb.read(pa), self.glb.read(na), self.glb.read(ia)
            for t, n in ts:
                for x, y, z in t:
                    idx.append(len(pos))
                    pos.append((x, z, -y))
                    nor.append((n[0], n[2], -n[1]))
            for i, v in ((pa, pos), (na, nor), (ia, idx)):
                self.glb.write(i, v)
        (lo0, hi0), t0 = self.before
        lo, hi = self.glb.box()
        grow = [round(a - b, 3) for a, b in zip(lo0 + hi, lo + hi0)]
        mid = [round((a + b - c - d) / 2, 4) for a, b, c, d in zip(lo, hi, lo0, hi0)]
        t = self.glb.tris()
        self.glb.save(os.path.join(HERE, 'v3_%s.glb' % self.name))
        fmt = lambda b, c: ' '.join('%.2f..%.2f' % q for q in zip(b, c))
        print('%s tris %d -> %d (+%d) meshes %d+ref\n  box %s -> %s\n  grow %s mid shift %s\n  new %s' % (
            self.name, t0, t, t - t0, len(self.word), fmt(lo0, hi0), fmt(lo, hi), grow, mid,
            {k: len(v) for k, v in self.new.items()}))
        assert t - t0 <= MAX_TRIS and max(grow) <= MAX_GROW and max(map(abs, mid[:2])) < 0.006 and lo[2] == lo0[2], 'LIMIT'


# ------------------------------------------------------------------------------------------------------- the row houses
FRONT = -7.2
LONG = [(1.72, 2.28), (2.96, 3.52), (4.20, 4.76), (5.44, 6.00)]  # the front's rows of long corner blocks


def row_house(name, half, front, sills, k=1.0):
    h = House(name, -half, half, 8.0)
    h.band('kamien_ciemny', -0.8, 1.04, 0.17, front)
    h.band('kamien', 6.12, 6.5, 0.2, front)
    r = h.rnd
    for wall in 'LP':
        h.quoins_end(wall, front, 1, [(a, b, 1.1 + r.uniform(-0.12, 0.12)) for a, b in LONG])
        h.quoins_back(wall, [(a, b, 1.15 + r.uniform(-0.12, 0.12), (0.95 + r.uniform(-0.1, 0.1)) * k) for a, b in LONG])
    h.sills = sills
    return h


def step(h, c, w, z, d=0.55):
    h.box('kamien', 'T', c - w / 2, c + w / 2, -0.3, z, d, 'ftlr')


def dom_2f():
    h = row_house('city_townhouse_2f_lt_01', 6.0, FRONT, None)
    for wall, y in (('L', -2.6), ('L', 3.2), ('P', -3.4), ('P', 2.3)):
        h.window(wall, y, 2.3, 4.5, sill=0.28 if wall == 'L' else 0.3, stone='kamien_ciemny',
                 pane='metal' if (y > 0) == (wall == 'L') else 'okna')  # one of the two stays dark at night
    h.move_back_window(-1.9)
    h.shutters('T', -1.9, 0.85, 2.4, 4.0)
    c = 2.9
    h.door('T', c, 1.9, 0.3, 4.1, 0.34, leaf='okiennice')
    step(h, c, 2.7, 0.3)
    # tiled canopy on two brackets
    a, b, w0, w1 = c - 1.65, c + 1.65, 5.72, 5.05
    h.face('dachowka', 'T', ((a, w0, 0), (b, w0, 0), (b, w1, 0.8), (a, w1, 0.8)), (0, 1, 0.5))
    h.face('dachowka', 'T', ((a, w1, 0.8), (b, w1, 0.8), (b, w1 - 0.17, 0.8), (a, w1 - 0.17, 0.8)), (0, 0, 1))
    h.face('belki', 'T', ((a, w0 - 0.17, 0), (b, w0 - 0.17, 0), (b, w1 - 0.17, 0.8), (a, w1 - 0.17, 0.8)), (0, -1, 0))
    for u, s in ((a, -1), (b, 1)):
        h.face('dachowka', 'T', ((u, w0, 0), (u, w1, 0.8), (u, w1 - 0.17, 0.8), (u, w0 - 0.17, 0)), (s, 0, 0))
    for u in (c - 1.42, c + 1.42):
        for s in (-1, 1):
            h.face('belki', 'T', ((u + s * 0.09, 5.5, 0), (u + s * 0.09, 4.95, 0.66), (u + s * 0.09, 4.1, 0)), (s, 0, 0))
        h.face('belki', 'T', ((u - 0.09, 4.1, 0), (u + 0.09, 4.1, 0), (u + 0.09, 4.95, 0.66), (u - 0.09, 4.95, 0.66)),
               (0, -0.6, 1))
    h.finish()


def bench(h, wall, c):
    h.box('belki', wall, c - 1.25, c + 1.05, 1.32, 1.5, 0.62, 'ftlr')
    for u in (c - 1.0, c + 0.6):
        h.box('belki', wall, u, u + 0.2, 0, 1.32, 0.52, 'flr')


def dom_3f():
    h = row_house('city_townhouse_3f_lt_01', 6.0, -6.6, None)
    for wall, y in (('L', -2.4), ('L', 3.2), ('P', -3.2), ('P', 2.1)):
        h.window(wall, y, 2.3, 4.5, sill=0.28, stone='kamien_ciemny',
                 pane='metal' if (y > 0) == (wall == 'L') else 'okna')  # one of the two stays dark at night
    h.move_back_window(1.9)
    h.shutters('T', 1.9, 0.85, 2.4, 4.0)
    h.door('T', -2.9, 1.9, 0.3, 4.1, 0.34, leaf='okiennice')
    step(h, -2.9, 2.7, 0.3)
    bench(h, 'T', 2.0)
    h.finish()


def dom_waska():
    h = row_house('city_townhouse_narrow_lt_01', 4.0, FRONT, None, 0.8)
    for wall, y in (('L', -2.6), ('L', 3.2), ('P', -1.7), ('P', 4.1)):
        h.window(wall, y, 2.3, 4.5, sill=0.28, stone='kamien_ciemny', shut='belki',
                 pane='metal' if (y > 0) == (wall == 'L') else 'okna')
    h.move_back_window(-1.65)
    h.door('T', 1.35, 1.7, 0.3, 4.1, 0.34, leaf='belki', j=0.28)
    step(h, 1.35, 2.3, 0.3)
    bench(h, 'T', -1.7)
    h.finish()


# ---------------------------------------------------------------------------------------------- the corner and patrician
def dom_narozny():
    h = House('city_corner_lt_01', -7.0, 7.0, 7.0)
    rows = [(0.84 + 0.95 * i, 1.71 + 0.95 * i) for i in range(6)]
    h.quoins_end('L', -7.0, 1, [(a, b, (0.85, 1.5)[i % 2]) for i, (a, b) in enumerate(rows)], 0.22)
    h.quoins_end('T', 7.0, -1, [(a, b, (0.85, 1.5)[i % 2]) for i, (a, b) in enumerate(rows)], 0.22)
    h.quoins_back('L', [(a, b, (1.5, 0.85)[i % 2], (0.85, 1.5)[i % 2]) for i, (a, b) in enumerate(rows)], 0.22)
    h.plinth_stones('kamien', 'L', -7.2, 7.3, 4, 0.8, 0.33)
    h.plinth_stones('kamien', 'T', -7.3, 7.2, 4, 0.8, 0.33)
    for y in (-3.55, 0.2):
        h.window('L', y, 2.7, 5.2, w=1.5, sill=0.42, pane='metal' if y > 0 else 'okna')
    h.shutters('T', -1.0, 1.2, 2.6, 5.4, w=0.75)
    c = 3.8
    h.door('T', c, 2.4, 0.8, 5.4, 0.34)
    h.box('kamien', 'T', c - 1.7, c + 1.7, -0.3, 0.83, 0.5, 'ftlr')
    h.box('kamien', 'T', c - 1.95, c + 1.95, -0.3, 0.4, 0.8, 'ftlr')
    # a firewood store under a tiled lean-to
    a, b = 2.3, 5.3
    h.face('dachowka', 'L', ((a - 0.2, 4.3, 0), (b + 0.2, 4.3, 0), (b + 0.2, 3.75, 0.8), (a - 0.2, 3.75, 0.8)), (0, 1, 0.5))
    h.box('dachowka', 'L', a - 0.2, b + 0.2, 3.58, 3.75, 0.8, 'f')
    for u, s in ((a - 0.2, -1), (b + 0.2, 1)):
        h.face('belki', 'L', ((u, 4.3, 0), (u, 3.75, 0.8), (u, 3.58, 0.8), (u, 4.13, 0)), (s, 0, 0))
    for u in (a, b - 0.2):
        h.box('belki', 'L', u, u + 0.2, 0, 3.7, 0.73, 'flr')
    h.box('belki', 'L', a + 0.2, b - 0.2, 0.0, 2.72, 0.5, 'ft')
    r = h.rnd
    for i in range(3):
        for j in range(3):
            u, z = a + 0.62 + j * 0.86 + (0.1, -0.06, 0.04)[i], 0.46 + i * 0.84
            q, t, d = r.uniform(0.37, 0.43), r.uniform(0, 1), 0.62 + r.uniform(-0.05, 0.06)
            h.face('brud', 'L', [(u + q * math.cos(t + k * math.pi / 4), z + q * r.uniform(0.92, 1) * math.sin(t + k * math.pi / 4), d)
                                 for k in range(8)], (0, 0, 1))
    # the timber frame of the bare storey over it
    for wall, u in (('L', -3.3), ('L', 3.3), ('T', 0.25)):
        h.box('belki', wall, u - 0.19, u + 0.19, 8.1, 13.05, 0.16, 'flr')
    h.finish()


def dom_patrycjusz():
    h = House('city_patrician_lt_01', -8.0, 8.0, 10.0)
    rows = [(1.04 + 0.9 * i, 1.86 + 0.9 * i) for i in range(7)]
    for wall in 'LP':
        h.quoins_end(wall, -10.0, 1, [(a, b, 1.5) for a, b in rows[1::2]], 0.18)
        h.quoins_back(wall, [(a, b, (1.6, 0.9)[i % 2], (0.9, 1.6)[i % 2]) for i, (a, b) in enumerate(rows)], 0.18)
        h.plinth_stones('kamien', wall, -10.2, 10.3, 4, 1.0, 0.33)
        h.window(wall, 5.0, 2.8, 5.9, w=1.7, sill=0.5)
    h.plinth_stones('kamien', 'T', -8.3, 8.3, 3, 1.0, 0.33)
    h.shutters('L', -2.0, 1.22, 2.8, 5.9, w=0.7)
    h.shutters('P', 0.0, 1.22, 2.8, 5.9, w=0.7)
    h.shutters('T', 3.5, 1.2, 2.8, 5.8, w=0.7)
    c = -3.3
    h.door('T', c, 2.6, 1.0, 5.0, 0.36)
    h.box('kamien', 'T', c - 1.8, c + 1.8, -0.3, 1.03, 0.5, 'ftlr')
    h.box('kamien', 'T', c - 2.05, c + 2.05, -0.3, 0.5, 0.8, 'ftlr')
    for z0, z1 in ((8.6, 14.2), (14.6, 20.0)):  # a post between the windows of the two bare storeys
        h.box('belki', 'T', -0.2, 0.2, z0, z1, 0.18, 'flr')
    # cellar hatch: stone cheeks, two sloping leaves with iron straps
    a, b, z0, z1, d0 = -7.6, -4.8, 0.55, 2.3, 0.74
    slope = lambda u, t, o=0.0: (u, z1 + (z0 - z1) * t + o, d0 * t + o)
    for u0, u1 in ((a + 0.24, (a + b) / 2 - 0.03), ((a + b) / 2 + 0.03, b - 0.24)):
        h.face('belki', 'L', (slope(u0, 0.02), slope(u1, 0.02), slope(u1, 0.98), slope(u0, 0.98)), (0, 0.5, 1))
    for t in (0.28, 0.72):
        h.face('metal', 'L', (slope(a + 0.3, t, 0.02), slope(b - 0.3, t, 0.02), slope(b - 0.3, t + 0.07, 0.02),
                              slope(a + 0.3, t + 0.07, 0.02)), (0, 0.5, 1))
    for u0, u1, s in ((a, a + 0.24, -1), (b - 0.24, b, 1)):
        o = 0.05
        h.face('kamien', 'L', (slope(u0, 0, o), slope(u1, 0, o), slope(u1, 1, o), slope(u0, 1, o)), (0, 0.5, 1))
        u = u0 if s < 0 else u1
        h.face('kamien', 'L', ((u, 0, 0), slope(u, 0, o), slope(u, 1, o), (u, 0, d0 + o)), (s, 0, 0))
    h.box('kamien', 'L', a, b, 0.0, z0 + 0.05, d0 + 0.05, 'f')
    h.finish()


for f in (dom_narozny, dom_3f, dom_2f, dom_waska, dom_patrycjusz):
    f()
