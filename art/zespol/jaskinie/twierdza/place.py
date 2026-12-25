"""Places the models in the Frozen Hold -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, CE = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
FINE = {'pennant', 'crest', 'armourstand', 'windlass', 'snowfield', 'steps', 'rosette', 'oathring', 'floe', 'hang', 'rubble', 'mess', 'rack', 'well', 'floeb', 'floec', 'snowfieldb', 'snowfieldc', 'lane', 'pennantb', 'seam', 'causeway'}  # low graphics leave them out (never a model with lights)
TEAL, VIOLET, COLD, BLUE, WARM, FIRE = '#4CB2E6', '#8C78FF', '#B4CCF0', '#6A96FF', '#FFB35C', '#FF8A3A'
OUT = []
W, E, N, S = 90, -90, 0, 180  # rot of a model standing at that wall, facing the room (W = the wall with the smallest x, N = smallest z)


def cell(G, x, z):
    return G[round((z + half) / st)][round((x + half) / st)]


def put(glb, x, z, rot=0, s=1, lights=(), y=0, fine=False):
    e = {'glb': f'art/zespol/jaskinie/twierdza/cave_hold_{glb}_01.glb', 'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if lights:
        e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]
    elif glb in FINE or fine:
        e['lod'] = 'fine'
    OUT.append(e)


def ring(glb, room, b, d, side=0, turn=0, s=1, lights=(), y=0):
    """at bearing b of a room, d studs from its centre (`side` studs along the wall), facing the centre"""
    a = math.radians(b); r = R[room]; c, n = math.cos(a), math.sin(a)
    put(glb, r['x'] + c * d - n * side, r['z'] + n * d + c * side, math.degrees(math.atan2(-c, -n)) + turn, s, lights, y)


def gate(glb, room, other, d, y=0, s=1):
    """the frame of the passage from a room to another one, d studs from its centre along the corridor"""
    a, b = R[room], R[other]; put(glb, a['x'] + (b['x'] - a['x']) * d / math.dist((a['x'], a['z']), (b['x'], b['z'])), a['z'] + (b['z'] - a['z']) * d / math.dist((a['x'], a['z']), (b['x'], b['z'])),
                                  math.degrees(math.atan2(a['x'] - b['x'], a['z'] - b['z'])), s, y=y)


def hang(x, z, s=1, turn=0):
    put('hang', x, z, turn, s, y=min(80, cell(CE, x, z)) - 1.5)


def light(x, y, z, c, r, b):
    OUT.append({'p': [x, y, z], 'lights': [{'p': [0, 0, 0], 'c': c, 'range': r, 'b': b}]})


# 1 the Gate under the Ice ------------------------------------------------------------------------------------------
put('portgate', -290.2, 0, W, 1, [((0, 1.0, 12), COLD, 32, 2.0)])
put('curtainx', -252, -36, N, [1.0, 1, 1.05], [((0, -9, 9), TEAL, 34, 2.4)]); put('sentinel', -221, -33, N - 12, 1.1); put('sentinel', -282, -33, N + 24, 1.0)
put('curtain', -203.5, -14, E, [.8, 1, 1.05]); put('curtainb', -256, 36.5, S, [1, 1, 1.05]); put('windlass', -284, 33, S + 20)
put('lantern', -280, 21.5, S + 30, 1.1, [((1.8, -1, 7), WARM, 34, 2.4)])
ring('crest', 1, 33.6, 56); put('truss', -268, 0, 90, [.8, 1, .97]); put('truss', -238, 0, 90, [.8, 1, .97]); hang(-280, -14, .8)

# 2 the Giants' Breach ----------------------------------------------------------------------------------------------
ring('wave', 2, 45, 83, lights=[((-12, -23, 17), TEAL, 40, 3.0)])
put('gapwall', -59.5, 19.8, E)  # the slot between the halls 2 and 3, over the gate
light(-82, 15, 46, COLD, 40, 3.2); light(-128, 14, 41, COLD, 40, 2.6)  # the walls and the two gates at the left of the way in
put('bonfire', -118.5, 145.5, S + 22, 1, [((0, -7, 9), '#FF9A52', 40, 4.0)]); put('lean', -162.5, 156, S - 4, .97); put('seat', -185, 125, W + 8, 1.05)
put('curtain', -174, 18.5, N, [1, 1, 1.1]); put('curtain', -88, 18.5, N, [1.0, 1, 1.1]); put('curtainx', -57.8, 70, E, [.76, 1, 1.12]); put('curtainb', -192.5, 73, W, [.95, 1, 1.12]); light(-141, 13, 126, '#FFB88C', 40, 3.0)

# 3 the Courtyard under the Glacier ---------------------------------------------------------------------------------
X, Z = R[3]['x'], R[3]['z']
put('flower', X, Z, -56, .88, [((0, 0, 38), TEAL, 36, 3.0), ((0, -33, 36), '#7ED4F2', 40, 5.0)], y=2); put('roots', X, Z, 0, y=-2); put('rosette', X, Z, 0)
ring('keep', 3, 315, 74, lights=[((-14, -24, 14), TEAL, 40, 2.2), ((8, -16, 32), COLD, 40, 2.8)])
for b, k, g, w in ((0, 16.8, 'arcade', .88), (45, -14, 'arcade', 1), (45, 14, 'arcadex', 1), (90, -17.6, 'arcade', .8), (90, 7.2, 'arcade', 1), (135, -12.4, 'arcadex', .8), (180, -11, 'arcade', 1), (225, 8.5, 'arcade', .8), (270, -10, 'arcade', 1), (270, 16.6, 'arcadex', 1)):  # (gaps for the ore)
    ring(g, 3, b, 60.5, k, s=[w, 1, 1])
ring('lantern', 3, 45, 60, -9.5, s=1.0); OUT[-1]['lod'] = 'fine'; light(X + 38.5, 7, Z + 47, WARM, 30, 2.6)
ring('well', 3, 180, 63, 14)
for b, k, w in ((0, 16.8, .88), (45, -14, 1), (180, -11, 1), (270, -10, 1))[1:3]:
    ring('pennant' if b in (0, 180) else 'pennantb', 3, b, 60.5, k + 4.5 * w)

# 4 the hall of oaths -----------------------------------------------------------------------------------------------
put('bigshield', 236.5, -35, E, 1.25, [((0, -13, 22), COLD, 34, 2.4)]); put('oathwin', 236.5, -72, E, 1.25, [((0, -9, 17), VIOLET, 34, 4.2)]); put('oathwinb', 236.5, 2, E, 1.25, [((-3, -15, 9), TEAL, 34, 1.6)])
put('oathsword', 175, -114, N, 1.1, [((-4, -14, 16), COLD, 38, 2.6)]); put('oathring', R[4]['x'], R[4]['z'], 0)
put('tower', 125, -98, W, 1.0); put('curtainb', 117.5, -66, W, [.9, 1, 1.15]); put('curtain', 146, 39, S, [1.0, 1, 1.2]); put('dado', 117.5, 18, W, [.8, 1, 1.1]); put('towerx', 227, 34, S + 40, .95); put('standards', 219, -107, N, 1.0)
for x, z in ((160, 8), (196, -72)): hang(x, z, .9, x)
ring('brazier', 4, 222, 66, s=1.0, lights=[((0, -1, 9), BLUE, 32, 2.4)])

# 5 the Barracks ----------------------------------------------------------------------------------------------------
put('breakout', -148.5, -157.5, N, 1, [((-4, 5, 21), '#8FD8F4', 40, 2.7)]); put('torch', -115.5, -139.5, N, 1.0, [((2, -4, 13), WARM, 38, 2.8)])
put('bunks', -205.2, -104, W + 3); put('bunks', -204.6, -75, W - 3); put('bunksx', -198.5, -45.5, W - 16); put('bunksx', -94.5, -126, E + 8, fine=True); put('rack', -83.5, -86, E)
for i, x in ((0, -209), (2, -201)): put('armourstand', x, -146, N + (i - 1) * 9, 1.1)
put('curtain', -183, -28, S, [1.05, 1, 1.05]); put('curtain', -100, -28, S, [.95, 1, 1.05]); put('mess', -198, -133, N + 48); put('standards', -203.5, -152, N, [.84, 1, 1.1])
for x in (-183, -100): put('trussb', x, R[5]['z'], 90, [1.3, 1.1, 1.08])
for x, z, t in ((-143, -134, 6), (-150, -108, 170)): put('steps', x, z, t)
light(-148, 40, -132, COLD, 40, 3.4)
put('hoarwall', -212.3, -89, W, y=-1); put('hoarwall', -84.2, -89, E, y=-1); put('hoarseam', -150, -89, N, y=-1.3)

# 6 the Commander's Hall --------------------------------------------------------------------------------------------
put('fallen', 213, 197, S, 1, [((5, 8.4, 20), '#7FD2EE', 40, 3.4), ((-25, 4.5, 28), TEAL, 36, 1.1)], y=2)
put('highchair', 281.5, 129, E, 1.35, [((-4, -14, 16), COLD, 36, 1.5)], y=2.6); ring('maptable', 6, 44, 70, y=2, s=1.15, lights=[((6, -2, 9), WARM, 30, 1.7)]); put('archive', 284.5, 160, E, [.86, 1, 1], y=2); put('dado', 159, 188.5, S, [.72, 1, 1.05], y=2); put('dado', 268, 188.5, S, [.7, 1, 1.05], y=2); ring('brazier', 6, 24, 60, y=2, lights=[((0, -1, 9), BLUE, 36, 3.0)])
put('archive', 141, 128, W, 1.05, y=2); put('dado', 141, 163, W, [.86, 1, 1.15], y=2); put('curtain', 247, 73.5, N, [1.05, 1, 1.15], y=2); put('tower', 145, 87, W, 1.0, y=2); put('curtain', 285, 92, E, [.8, 1, 1.25], y=2)
for x in (170,): put('trussc', x, R[6]['z'], 90, [1.26, 1.1, 1.14], y=2)
put('armourstand', 152, 186, S - 35, 1.2, y=2)

# the passages: a gate at each end ----------------------------------------------------------------------------------
gate('gate', 1, 2, 56); gate('gatex', 2, 1, 85); gate('gate', 2, 3, 86); gate('gatex', 3, 2, 72); gate('gate', 3, 4, 71, s=[1.05, 1, 1]); gate('gate', 4, 3, 64, s=[1.05, 1, 1.05]); gate('gatex', 3, 5, 73); gate('gate', 5, 3, 78, s=[.95, 1, 1])
gate('gatex', 2, 5, 67); gate('gate', 5, 2, 66); gate('gate', 4, 6, 79); gate('gatex', 6, 4, 64, y=2)

for a, b, d in ((3, 4, 71), (2, 3, 86), (4, 6, 79)):
    gate('crest', a, b, d)
# paved ways from the thresholds, drifts at the feet of the walls, frozen melt that ran out from under them
for x, z, t, k in ((-141.6, -58, 4, 1.05), (-146.2, -108.5, 4, 1.07), (-262, 0, 90, 1), (131, -27.5, 80, .62)):
    put('lane', x, z, t, [1, k, 1], y=2 if x > 200 else 0)
for g, x, z, t, k in (('b', -252, -33, N, .72), ('', -254, 33.5, S, .8), ('', -174, 21.5, N, .8), ('b', -88, 21.5, N, .7), ('b', 146, 36, S, .7), ('c', 158, -108, N, .9), ('', -186, -31, S, .8), ('c', -101, -31.5, S, 1.0),
                      ('c', 145, 107, W, .9), ('', 250, 77, N, .8), ('c', 281, 111, E, .8)):
    put('snowfield' + g, x, z, t, [k, 1, 1], y=2 if z > 70 and x > 130 else 0)
for b_, d_, k in ((180, 61, .42), (90, 61, .6), (52, 60, .4)):
    ring('snowfieldb', 3, b_, d_, s=[k, .8, 1])
for g, x, z, t, k in (('b', -246, -21, 8, 1.0), ('c', 141, -62, 40, 1.2), ('b', 212, 14, 60, 1.0), ('', -104, -106, 30, .9), ('c', 40, -46, 60, 1.2)):
    put('floe' + g, x, z, t, [k, k, 1], y=2 if z > 90 and x > 150 else 0)

put('causeway', 208, 130, S - 6, y=2)
put('wreck', -141.75, 148, S + 2)
ring('brow', 3, 315, 63, s=[.86, 1, 1], y=45.8)
gate('pier', 5, 3, 78, s=[.95, 1, 1])
# a crag behind every vein of ore (Logic/CaveDress `ores`: the streaks stand 3 studs from their node towards the wall); the camp's crag is part of `wreck`, the vein by the gate of the courtyard leans on its turret
V = [p for p in D['pieces'] if p['b'] == 'OreVeins'][2::5]
for n, v in zip(D['nodes'], V):
    dx, dz = v['p'][0] - n['x'], v['p'][2] - n['z']; k = math.hypot(dx, dz)
    if (n['x'], n['z']) not in ((-144, 162), (-55, 27)): put('seam', v['p'][0], v['p'][2], math.degrees(math.atan2(-dx / k, -dz / k)), y=cell(F, n['x'], n['z']) or 0)
# the lips of the alcoves: ice and torn masonry over their straight edges
put('brow', 213, 190, S, [1.36, 1, 1], y=39.2); put('brow', 175.5, -108, N, [.77, 1, 1], y=31); put('browb', 232.5, -35.1, E, [.97, 1, 1], y=42.5)
# the floor of the Breach: the tongue of ice from the wave to the middle, broken paving from the way in, the giants' tracks to their fire
ring('floeb', 2, 45, 24, turn=94, s=[2.2, 3.1, 1]); ring('floec', 2, 100, 34, 0, s=[2.0, 1.6, 1])
put('lane', -164, 32, 57, [1.3, 1, 1]); put('lane', -131, 58, 48, [1.1, .7, 1]); put('steps', -139, 122, 12, [1.7, 1.25, 1])

# the game draws the walls thicker than the plan in places (tools/maps/cavebury.luau): these come out of the rock, studs
# towards the room; (model, x, z) of the entry
OUTWARD = {('portgate', -290, 0): 3, ('curtainx', -252, -36): 1, ('curtain', -204, -14): 2, ('wave', -67, 141): 2, ('seat', -185, 125): 2,
           ('arcadex', 26, -67): 1, ('oathsword', 175, -114): 1, ('standards', 219, -107): 1, ('rack', -84, -86): 3,
           ('standards', -204, -152): 2, ('fallen', 213, 197): 3, ('gate', -203, 31): 2, ('crest', -203, 31): 2, ('gatex', -51, 33): 1,
           ('gatex', -55, -40): 1, ('gate', -79, -53): 1, ('pier', -79, -53): 1, ('gate', -140, -24): 1, ('gatex', 199, 69): 2,
           ('snowfieldc', 158, -108): 3, ('snowfieldc', 145, 107): 1, ('brow', 176, -108): 1}
for e in OUT:
    k = (e['glb'].split('cave_hold_')[1][:-7], round(e['p'][0]), round(e['p'][2])) if e.get('glb') else None
    if k in OUTWARD:
        d, a = OUTWARD.pop(k), math.radians(e['rot']); e['p'][0] = round(e['p'][0] + d * math.sin(a), 2); e['p'][2] = round(e['p'][2] + d * math.cos(a), 2)
assert not OUTWARD, OUTWARD

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
per, mesh, fine = {}, 0, 0
for e in OUT:
    r = min((q for q in R.values() if q['i'] < 7), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']; per[r] = per.get(r, 0) + len(e.get('lights', []))
    if e.get('glb'):
        b = open(os.path.join(HERE, '../../../..', e['glb']), 'rb').read(); n = len(json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])['meshes']); mesh += n; fine += n * (e.get('lod') == 'fine')
print(len(OUT), 'placements;', mesh, 'meshes,', mesh - fine, 'without fine; lights', sum(per.values()), dict(sorted(per.items())))
