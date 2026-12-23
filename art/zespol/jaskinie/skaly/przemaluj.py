"""Repaint the kit without rebuilding it.
    python przemaluj.py kit <palette> out_dir              the 13 GLBs in another palette (names stay)
For one entry of a place.json use its "paint" field instead (tools/maps/caveview.py).
In the game the palette is only Color + Material per part (palety.json); the meshes are imported once."""
import glob, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAL = json.load(open(os.path.join(HERE, 'palety.json')))['palety']


def repaint(src, pal, dst):
    b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n]); rest = b[20 + n:]
    for m in g['materials']:
        h = PAL[pal][m['name'].split('.')[0]]['kolor']
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        m['pbrMetallicRoughness']['baseColorFactor'] = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]
    j = json.dumps(g).encode(); j += b' ' * (-len(j) % 4)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(b[:8] + struct.pack('<III', 20 + len(j) + len(rest), len(j), 0x4E4F534A) + j + rest)


assert sys.argv[1] == 'kit', __doc__
for f in glob.glob(os.path.join(HERE, 'cave_rock_*.glb')):
    repaint(f, sys.argv[2], os.path.join(sys.argv[3], os.path.basename(f)))
