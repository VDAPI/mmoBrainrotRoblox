"""Parse the Studio dumps of Assets.Mounts (mesh in model space of the mount's pivot, studs; Roblox axes)."""
import base64, os, numpy as np
DUMP = os.environ.get('MG_DUMP', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'mounts', 'dump'))

def cf(vals):
    v = [float(x) for x in vals.split(',')]
    m = np.eye(4); m[:3, 3] = v[:3]; m[:3, :3] = np.array(v[3:12]).reshape(3, 3); return m

def load(name):
    s = open(f'{DUMP}/{name}.txt').read()
    head, rest = s.split('\n#V\n', 1)
    vb, rest = rest.split('\n#F\n', 1)
    fb, rest = rest.split('\n#T\n', 1)
    tb = rest.split('\n#END', 1)[0]
    out = {'name': name, 'bones': [], 'bone_by': {}}
    for line in head.split('\n'):
        if line.startswith('MESH '):
            _, mp, c, sc, tex = line.split(' ')
            out['part'] = mp; out['part_cf'] = cf(c); out['tex_id'] = tex
        elif line.startswith('BONE '):
            n, p, w, l = line[5:].split('|')
            b = {'name': n, 'parent': p, 'world': cf(w), 'local': cf(l)}
            out['bones'].append(b); out['bone_by'][n] = b
        elif line.startswith('EMBONES '):
            out['em_bones'] = line[8:].split('|')
    raw = base64.b64decode(vb)
    dt = np.dtype([('x', '<i2'), ('y', '<i2'), ('z', '<i2'), ('b1', 'u1'), ('b2', 'u1'), ('w', 'u1'), ('u', '<u2'), ('v', '<u2')])
    a = np.frombuffer(raw, dtype=dt)
    out['pos'] = np.stack([a['x'], a['y'], a['z']], 1).astype(np.float64) / 2000.0
    out['b1'] = a['b1'].astype(int); out['b2'] = a['b2'].astype(int); out['w1'] = a['w'].astype(float) / 255.0
    out['uv'] = np.stack([a['u'], a['v']], 1).astype(np.float64) / 65535.0
    out['faces'] = np.frombuffer(base64.b64decode(fb), dtype='<u2').reshape(-1, 3).astype(int)
    t = base64.b64decode(tb)
    out['tex'] = np.frombuffer(t, dtype='u1').reshape(128, 128, 3) if len(t) == 128 * 128 * 3 else None
    return out

NAMES = ['mount_horse', 'mount_azgor', 'mount_grimrok', 'mount_morvane', 'mount_vaelgrath', 'mount_royal']

if __name__ == '__main__':
    for n in NAMES:
        d = load(n)
        p = d['pos']
        print(n, len(p), len(d['faces']), 'min', p.min(0).round(2), 'max', p.max(0).round(2), 'bones', len(d['bones']), 'tex', d['tex'] is not None)
        print('  ', [b['name'].replace('tripo::', '') for b in d['bones']])
