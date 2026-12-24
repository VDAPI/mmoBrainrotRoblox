"""Compares the art's meshes of the placed world models with what a player stands on in the game (2026-12-23):

    lune run tools/world_audit.luau <map> dump=<folder>
    python3 tools/world_audit_mesh.py <folder> [placement id part]

(numpy; the GLBs of art/zespol/swiat/do_importu.) For every point of a model a player walks to it prints, by mesh:
  SUNK   the player's feet are under a visible floor (terrain lower than a ground mesh that has no collision),
  AIR    the player stands on something invisible (a collision top with no mesh within a stud of it),
as clusters with their size, depth and place in the model's own frame."""
import glob
import json
import os
import struct
import sys
from collections import defaultdict

import numpy as np

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'zespol', 'swiat')
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def load(path):
    """[(mesh name, vertices in Blender axes, triangles)]"""
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[12:16])[0]
    j, blob = json.loads(data[20:20 + n]), data[28 + n:]
    out = []

    def read(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        w = WIDTH[a['type']]
        at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(blob, TYPES[a['componentType']], a['count'] * w, at).reshape(-1, w)

    def walk(i, m):
        node = j['nodes'][i]
        t = np.eye(4)
        if 'matrix' in node:
            t = np.array(node['matrix']).reshape(4, 4).T
        else:
            x, y, z, w = node.get('rotation', [0, 0, 0, 1])
            t[:3, :3] = np.array([
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]) * np.array(node.get('scale', [1, 1, 1]))
            t[:3, 3] = node.get('translation', [0, 0, 0])
        m = m @ t
        for p in j['meshes'][node['mesh']]['primitives'] if 'mesh' in node else []:
            v = read(p['attributes']['POSITION']).astype(float) @ m[:3, :3].T + m[:3, 3]
            out.append((node.get('name', ''), np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1),
                        read(p['indices']).reshape(-1, 3).astype(int)))
        for c in node.get('children', []):
            walk(c, m)

    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(r, np.eye(4))
    return out


def surfaces(g, meshes):
    """(x, y) of the model's 1-stud grid -> [(height, mesh name, how flat)] of every face over it"""
    out = defaultdict(list)
    a = np.radians(-g['yaw'])
    ox, oy, oz = g['origin']
    for name, v, tris in meshes:
        v = v * g.get('scale', 1)  # the dump is in world studs (Data/WorldModels scale)
        if '__ref' in name or not name.startswith(g['piece']):
            continue
        x, y = v[:, 0] - ox, v[:, 1] - oy
        v = np.stack([x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), v[:, 2] - oz], 1)
        for p, q, r in v[tris]:
            n = np.cross(q - p, r - p)
            size = np.linalg.norm(n)
            if size < 1e-9 or abs(n[2]) < 0.3 * size:
                continue
            lo, hi = np.minimum(np.minimum(p, q), r), np.maximum(np.maximum(p, q), r)
            for i in range(int(np.ceil(lo[0])), int(np.floor(hi[0])) + 1):
                for k in range(int(np.ceil(lo[1])), int(np.floor(hi[1])) + 1):
                    u = ((i - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (k - p[1])) / n[2]
                    w = ((q[0] - p[0]) * (k - p[1]) - (i - p[0]) * (q[1] - p[1])) / n[2]
                    if u >= -1e-6 and w >= -1e-6 and u + w <= 1 + 1e-6:
                        out[i, k].append((p[2] + u * (q[2] - p[2]) + w * (r[2] - p[2]), name, n[2] / size))
    return out


def clusters(points):
    left = set(points)
    while left:
        group = [left.pop()]
        for x, y in group:
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in left:
                    left.remove(q)
                    group.append(q)
        yield group


def main():
    cache = {}
    for path in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
        name = os.path.basename(path)[:-5]
        if len(sys.argv) > 2 and sys.argv[2] not in name:
            continue
        g = json.load(open(path))
        glb = os.path.join(ART, 'do_importu', g['model'] + '.glb')
        if not os.path.exists(glb):  # a prepared model's file waits in its own folder
            glb = (glob.glob(os.path.join(ART, '*', 'import', g['model'] + '.glb')) or [glb])[0]
        if not os.path.exists(glb):
            print('==', name, 'no GLB in do_importu')
            continue
        if glb not in cache:
            cache[glb] = load(glb)
        over = surfaces(g, cache[glb])
        sunk, air = {}, {}
        for (x, y), faces in over.items():
            i, k = y - g['y'], x - g['x']
            if not (0 <= i < len(g['walked']) and 0 <= k < len(g['walked'][i])):
                continue
            for feet in g['walked'][i][k]:
                # a floor seen between the player's ankles and chest, nothing of the kind at the feet
                if any(abs(z - feet) < 0.6 for z, _, _ in faces):
                    continue
                up = [(z, m) for z, m, flat in faces if 0.8 < z - feet < 4 and flat > 0.8]
                if up:
                    sunk[x, y] = (min(up)[0] - feet, min(up)[1])
        for i, row in enumerate(g['walked']):
            for k, floors in enumerate(row):
                x, y = k + g['x'], i + g['y']
                for feet in floors:
                    if feet > g['rows'][i][k] + 0.6 and not any(
                            abs(z - feet) < 1 for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                            for z, _, _ in over.get((x + dx, y + dy), [])):
                        air[x, y] = (feet - g['rows'][i][k], '')
        print('==', name)
        for label, found in (('SUNK', sunk), ('AIR', air)):
            for group in sorted(clusters(found), key=len, reverse=True)[:10]:
                if len(group) < 12:
                    continue
                depth = [found[p][0] for p in group]
                names = defaultdict(int)
                for p in group:
                    names[found[p][1]] += 1
                print('   %-4s %5d sq  mean %.1f max %.1f  x %d..%d y %d..%d  %s' % (
                    label, len(group), sum(depth) / len(depth), max(depth),
                    min(p[0] for p in group), max(p[0] for p in group),
                    min(p[1] for p in group), max(p[1] for p in group),
                    max(names, key=names.get)))


if __name__ == '__main__':
    main()
