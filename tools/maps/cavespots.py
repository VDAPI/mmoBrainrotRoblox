"""Where a cave model may stand (export: tools/maps/caveview.luau).
    python tools/maps/cavespots.py view.json                    rooms, and per bearing: wall distance, free depth, height
    python tools/maps/cavespots.py view.json --check place.json every placed GLB against the free zones
Bearing: 0 = +x, 90 = +z (game studs). `rot` turns the model's front (Blender -Y) to the room's centre.
A placement is reported when a part of it lower than 14 studs (and higher than 0.5) reaches a room's core, a spawner,
a kept point (exit, respawn, gate), a corridor or an ore vein. Ceiling-hung models: everything over 14 is free.
"""
import json, math, struct, sys

D = json.load(open(sys.argv[1]))
half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False:
        return F[j][i], C[j][i], D['liquid'][j][i]
    return None


def glb(path):
    """mesh vertices of a GLB in game axes (x, y up, z), by node"""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n]); blob = b[28 + n:]
    out = []

    def mat(nd):
        if 'matrix' in nd:
            m = nd['matrix']; return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
        t = nd.get('translation', [0, 0, 0]); x, y, z, w = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1] * 3)
        R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
             [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
             [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        return [[R[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]

    def mul(a, b):
        return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]

    def walk(i, M):
        nd = g['nodes'][i]; M = mul(M, mat(nd))
        if 'mesh' in nd and '__ref' not in nd.get('name', ''):
            for p in g['meshes'][nd['mesh']]['primitives']:
                ac = g['accessors'][p['attributes']['POSITION']]; bv = g['bufferViews'][ac['bufferView']]
                o = bv.get('byteOffset', 0) + ac.get('byteOffset', 0); stp = bv.get('byteStride', 12)
                for k in range(ac['count']):
                    v = struct.unpack_from('<3f', blob, o + k * stp)
                    out.append([M[r][0] * v[0] + M[r][1] * v[1] + M[r][2] * v[2] + M[r][3] for r in range(3)])
        for c in nd.get('children', []):
            walk(c, M)
    I = [[float(r == c) for c in range(4)] for r in range(4)]
    for r in g['scenes'][g.get('scene', 0)]['nodes']:
        walk(r, I)
    tris = sum(g['accessors'][p['indices']]['count'] // 3 for m in g['meshes'] for p in m['primitives'] if 'indices' in p)
    return out, tris


if '--check' in sys.argv:
    bad = 0; libs = {}; total = 0
    for p in json.load(open(sys.argv[sys.argv.index('--check') + 1])):
        if not p.get('glb'):
            continue
        if p['glb'] not in libs:
            libs[p['glb']] = glb(p['glb'])
        vs, tris = libs[p['glb']]; total += tris
        a = math.radians(p.get('rot', 0)); c, s = math.cos(a), math.sin(a)
        k = p.get('s', 1); k = k if isinstance(k, list) else [k] * 3
        X, Y, Z = p['p']; hits, low, over = set(), 1e9, 0
        for vx, vy, vz in vs:
            vx, vy, vz = vx * k[0], vy * k[2], vz * k[1]
            x, y, z = X + c * vx + s * vz, Y + vy, Z - s * vx + c * vz
            f = cell(x, z); base = f[0] if f else Y
            low = min(low, y - base if f else 1e9)
            if f and y > f[1] + 3:
                over += 1
            h = y - base
            if not 0.5 < h < 14 or not f:
                continue
            for r in D['rooms']:
                if r['core'] and math.hypot(x - r['x'], z - r['z']) < r['core']:
                    hits.add(f"core of room {r['i']}")
            for q in D['spawners']:
                if math.hypot(x - q['x'], z - q['z']) < q['r'] + 4:
                    hits.add('spawner')
            for q in D['keep']:
                if math.hypot(x - q['x'], z - q['z']) < q['r']:
                    hits.add('exit / respawn / gate')
            for q in D['nodes']:
                if math.hypot(x - q['x'], z - q['z']) < 3:
                    hits.add('ore vein')
            for t in D['tunnels']:
                dx, dz = t['bx'] - t['ax'], t['bz'] - t['az']; L2 = dx * dx + dz * dz
                u = max(0, min(1, ((x - t['ax']) * dx + (z - t['az']) * dz) / L2))
                if math.hypot(x - t['ax'] - u * dx, z - t['az'] - u * dz) < t['w'] / 2 - 1:
                    hits.add('corridor')
        name = p['glb'].split('/')[-1]
        print(('BAD ' if hits else 'ok  ') + f"{name} at {p['p']} rot {p.get('rot', 0)}: {tris} tris, foot {low:+.1f} over the floor"
              + (f', {over} vertices in the ceiling' if over else '') + (': ' + ', '.join(sorted(hits)) if hits else ''))
        bad += bool(hits)
    print(f'{bad} bad; {total} triangles placed, {sum(t for _, t in libs.values())} unique')
    sys.exit(bad > 0)

for r in D['rooms']:
    print(f"room {r['i']} {r['role']}: centre ({r['x']:.0f}, {r['z']:.0f}) r {r['r']:.0f} core {r['core']:.0f} h {r['h']:.0f}")
    for b in range(0, 360, 20):
        a = math.radians(b); d = 0; w = None; top = 0
        while d < r['r'] + 40:
            q = cell(r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d)
            if not q or q[1] - q[0] < 6:
                break
            w = q; d += 1
        m = cell(r['x'] + math.cos(a) * (r['core'] + 3), r['z'] + math.sin(a) * (r['core'] + 3))
        x, z = r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d
        gap = any(math.hypot(x - t['ax'] - u * (t['bx'] - t['ax']), z - t['az'] - u * (t['bz'] - t['az'])) < t['w'] * 0.8
                  for t in D['tunnels'] for u in [k / 40 for k in range(41)])
        rot = math.degrees(math.atan2(-math.cos(a), -math.sin(a)))
        print(f"   {b:3d} deg: wall at {d:3.0f} ({x:.0f}, {z:.0f}), free depth {d - r['core']:.0f}, "
              f"height by the core {min(m[1], 999) - m[0]:.0f}, floor {m[0]:.1f}, rot {rot:.0f}" + ('  <- PASSAGE' if gap else '')
              if m else f'   {b:3d} deg: rock')
