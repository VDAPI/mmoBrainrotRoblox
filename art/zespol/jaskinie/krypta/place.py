"""Places the models in the Crypt of the Forgotten -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
PAL = {'skala': ['#55626A', 'Slate'], 'ciemna': ['#2A343A', 'Basalt'], 'nalot': ['#7A888C', 'Slate']}
FINE = {'rib', 'floorstrip', 'floorstrip_02', 'roundel', 'pavement', 'banner', 'bier', 'rock_rubble_01'}  # low graphics leave them out
WARM, COLD, SOUL = '#FFB35C', '#A8DCE8', '#4FE0D0'
OUT = []
W, E, N, S = 90, -90, 0, 180  # rot of a model standing at that wall, facing the room (W = the wall with the smallest x)


def put(glb, x, z, rot=0, s=1, lights=(), y=0, paint=None):
    kit = glb.startswith('rock_'); name = glb if glb[-1].isdigit() else glb + '_01'
    e = {'glb': f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if kit else f'art/zespol/jaskinie/krypta/cave_crypt_{name}.glb',
         'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if kit:
        e['paint'] = PAL
    if paint:
        e['paint'] = paint
    if glb in FINE:
        e['lod'] = 'fine'
    if lights:
        e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=0, side=0):
    """at bearing b of a room, d studs from its centre (`side` studs along the wall), facing the centre"""
    a = math.radians(b); r = R[room]; c, n = math.cos(a), math.sin(a)
    put(glb, r['x'] + c * d - n * side, r['z'] + n * d + c * side, math.degrees(math.atan2(-c, -n)) + turn, s, lights, y)


def ribs(room, xs, hz, glb='rib'):
    """the vault's transverse ribs: the model is drawn for a half span of 45 and a crown at 40 (rib_02: on wall piers in full sight)"""
    for x in xs:
        put(glb, x, R[room]['z'], 90, [round(hz / 45, 3), 1, round(R[room]['h'] / 40, 3)])


# 1 the entrance --------------------------------------------------------------------------------------------------
ribs(1, (-352, -314), 45.4)
put('gateway', -288, 0, E, [1, 1, .84])
for k in (-1, 1):
    put('mourner', -298, k * 23, E, 1.25, [((0, -4.6, 5), WARM, 28, 1.5)] if k < 0 else ())
    put('loculi', -333, k * 43.5, S if k > 0 else N, [1, 1, 1.05])
# the way out (Data/Portals: the game's own arch stands at -371): the great door behind it, two guards of the hall beside it
put('gateway', -385.6, 0, W, [1.05, 1, .84]); put('greatdoor', -385.6, 0, W, [1.05, 1, .84])
for k in (-1, 1):
    put('knight', -378.5, k * 28, W, .8, [((20, -24, 17), COLD, 40, 1.7)] if k > 0 else ())
put('floorstrip', -314, 0, 90)

# 2 the Hall of Columns -------------------------------------------------------------------------------------------
put('gateway', -241, 0, W, 1.05); put('gateway', -53.2, 0, E, [1.05, 1, 1.1])
for k, t in ((-1, N), (1, S)):
    put('gateway', -148.5, 90.4 if k > 0 else -88, t)
    for i, x in enumerate((-204, -93)):  # half a side in one model: three piers, two arches between them, two guards (one broken), the wall behind
        put('aisle_02' if (k, i) == (1, 0) else 'aisle', x, k * 73, t, 1, [((0, 3.5, 22.7), COLD, 38, 2.3)] if (k, x) in ((-1, -93), (1, -204)) else ())
    put('bay', -56.5, k * 55, E, [1, 1, 1.06])
    put('knight', -67, k * 30, E, 1.22, ())
    put('tomb', -232, k * 31, W, 1.1)
ribs(2, (-235, -204, -175.5, -124, -93, -62), 89.5)
for k in (-1, 1):  # the light falls on the two guards of the gate, the middle stays dim
    put('oculus', -73, k * 30, 0 if k < 0 else 180, 1, [((13 * k, 0, 27), COLD, 40, 2.6)])
put('roundel', -148.5, 0, -90, 1.3)
put('floorstrip_02', -205, 0, 90); put('floorstrip_02', -92, 0, 90)
put('candles', -72.5, -15, E, 1.5, [((0, -2, 5), WARM, 36, 2.4)])

# 3 the Family Crypt ----------------------------------------------------------------------------------------------
put('canopy', -212.6, -243.4, W - 38, [1.05, 1, .95], [((-10, -13.5, 8), WARM, 34, 1.7), ((3, -6, 17), SOUL, 26, 1.1)])
ribs(3, (-170, -128.5), 62, 'rib_02')
ring('nameless', 3, 270, 58.5, side=5, s=1.15, lights=[((0, -6, 9), COLD, 26, 1.6)])
for b in (45, 135, 315):
    ring('loculi', 3, b, 60, s=[1.12, 1, 1])
put('gateway', -148.5, -169.5, S, [1, 1, .82]); put('gateway', -84.5, -229.5, E, [1, 1, .84])
# the first king: the main thing of the room, left of the way in's axis (the axis belongs to the empty niche)
put('kingbay', -188, -272, 34, [1, .95, .96], [((4, -15, 25), COLD, 40, 2.4), ((-5, -9, 7), WARM, 26, 1.3)])
for b in (25, 335):
    ring('tomb', 3, b, 59.5, s=.95)

# 4 the Barracks of the Dead --------------------------------------------------------------------------------------
# the wall opposite the way in: the armoury in its apse, two banners beside the piers of the vault; the beds along the side walls
put('armory', -148.5, 287.4, S, [1.36, 1.36, 1.3], [((0, -12, 9.5), '#FFD29A', 38, 3.2)])  # the lamp stands before the great shield
for k in (-1, 1):
    put('banner', -148.5 + k * 43.5, 281, S, [1.45, 1, .84], paint={'cloth': ['#2F6266', 'Fabric']})
for x in (-185, -111.5):  # 9 studs from the beds
    # its light leans to the shields, away from the bare side wall
    put('brazier', x, 265, S, 1.25, [((-12 if x < -148 else 12, 3, 8), WARM, 28, 1.4)])
put('pavement', -148.5, 226, S)
ribs(4, (-181.5, -115.5), 57.5, 'rib_02')
put('loculi', -208.5, 229.5, W, [1.25, 1, 1.12])
put('bier', -202, 263.5, W); put('bier', -202, 195, W); put('bier', -95.5, 265, E)
put('gateway', -148.5, 174, N, [1, 1, .82]); put('gateway', -84.5, 229.5, E, [1, 1, .84])

# 5 the Well of Souls ---------------------------------------------------------------------------------------------
put('soulwell', 54, -303.5, 0, 1, [((0, -15, 10), SOUL, 40, 2.6), ((0, 0, 26), SOUL, 40, 1.8)])
put('spearhead', 59, -297, 30, .9, y=.3)
put('wellarch', 54, -291, N, [1.28, 1, 1.02])
for k in (-1, 1):
    ring('candles', 5, 270 + k * 31, 57, s=1.5); OUT[-1]['lod'] = 'fine'
# the main thing: the weeping faces, the sleeping king and two mourners in one group on the axis of the west door, lit by its own lamps
put('soulshrine', 112, -229.5, E, 1, [((-17, -15, 21), COLD, 36, 1.9), ((17, -15, 21), COLD, 36, 1.9), ((0, -11, 7), WARM, 26, 1.5)])
for b in (45, 135):
    ring('loculi', 5, b, 60, s=[.8, 1, 1], side=10 if b == 45 else 0)
put('gateway', 54, -169.5, S, [1, 1, .82]); put('gateway', -7.6, -229.5, W, [1, 1, .84])

# 6 the Ossuary ---------------------------------------------------------------------------------------------------
for b in (45, 135, 225, 315):
    ring('skullwall', 6, b, 68.5, s=[1.0, 1, 1.16])
for b in (0, 90, 180, 270):
    ring('ossarch', 6, b, 67.5, s=[1, 1, .95])
put('chandelier', 54, 0, 0, 1, [((0, 0, 9), WARM, 34, 1.5)])
put('roundel', 54, 0, -90, 1.2)
ring('candles', 6, 22, 64, s=1.2, lights=[((0, -1.5, 5), WARM, 26, 1.4)])

# 7 the Gallery of Tombs --------------------------------------------------------------------------------------------
put('cortege', 124.5, 229.5, E, 1.0, [((17, -17, 13), COLD, 38, 2.3), ((-13, -12, 6), WARM, 28, 1.5)])
ribs(7, (34, 74), 57.5)
for x in (13, 95):
    put('gallery', x, 175, N, [1, 1, .86]); put('gallery', x, 284 if x < 50 else 287.5, S, [1, 1, .86])
put('loculi', 54, 285, S, [1.15, 1, 1.05])
for x in (16, 54, 92):
    for k in (-1, 1):
        put('banner', x, 229.5 + k * 24, E, [1.15, 1, .93])
for x, z, t in ((-10.5, 197, W), (-10.5, 262, W), (118, 196, E), (118, 263, E)):
    put('tomb', x, z, t, 1.05)
put('gateway', 54, 174, N, [1, 1, .82]); put('gateway', -18, 229.5, W, [1, 1, .9])

# 8 the Sanctum -----------------------------------------------------------------------------------------------------
put('candles', 188.5, -50, -40, 1.3); OUT[-1]['lod'] = 'fine'
put('crownskull', 205.5, -68, N - 24, 1.17, [((-3, -14, 16), '#E8D6B4', 32, 1.0)])  # turned to the way in
put('library', 206, 55.5, S, [1.1, 1, 1.1], [((17, -13, 8), WARM, 22, 1.1)])
put('mourner_02', 226.5, -54, -12, 1.2)
ring('loculi', 8, 315, 57.5, s=[1.05, 1, 1])
ring('gallery', 8, 135, 56.6, s=[1, 1, .84])
# the archive of names, opposite the crowned skull's shelves: the second main thing of the room
ring('archive', 8, 225, 57.4, lights=[((0, -12, 9.5), WARM, 34, 1.9), ((0, -13, 21), COLD, 30, 1.2)])
ring('knight', 8, 33, 54, s=.8)  # (lower and nearer: his brow and crown stood in the ceiling, only the light of the visor came out)
put('gateway', 261.8, 0, E, [1, 1, .84]); put('gateway', 143.4, 0, W, [1, 1, .84])
put('roundel', 202.5, 0, 0, 1)

# 9 the antechamber of the seal: the gate and its lintel stay as they are ---------------------------------------------
for k, t in ((-1, N), (1, S)):
    put('columns', 320, k * 41, 0, [1, 1, 1.13])
    for x in (302.5, 337.5):
        put('gallery', x, k * 51.5, t, [.95, 1, 1.05])
    put('knight', 378, k * 30, E, 1.12, [((k * 10, -14, 18), COLD, 40, 2.6)] if k > 0 else ())
    put('candles', 368, k * 19, E, 1.2, [((0, -1.5, 5), WARM, 28, 1.6)] if k < 0 else ())
put('gateway', 266, 0, W, [1.05, 1, 1])
put('roundel', 353.7, 0, -90, 1); put('floorstrip_02', 303, 0, 90)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
import struct
per, mesh, fine = {}, 0, 0
for e in OUT:
    r = min((q for q in R.values() if q['i'] < 10), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
    b = open(os.path.join(HERE, '../../../..', e['glb']), 'rb').read(); n = len(json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])['meshes']); mesh += n; fine += n * (e.get('lod') == 'fine')
print(len(OUT), 'placements;', mesh, 'meshes,', fine, 'of them fine; lights', sum(per.values()), dict(sorted(per.items())))
