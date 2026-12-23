"""Places the models in the Forge of the Deep -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, CE = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
PAL = {'skala': ['#4A4C55', 'Basalt'], 'ciemna': ['#26272D', 'Basalt'], 'nalot': ['#6C6F78', 'Slate']}
FINE = {'seal', 'runs', 'road', 'ingots', 'hammers', 'bellows', 'swag', 'castfloor', 'paving', 'rock_rubble_01'}  # low graphics leave them out
WARM, HOT, COLD = '#FFB35C', '#FF7A2A', '#A9C2E6'
OUT = []
W, E, N, S = 90, -90, 0, 180  # rot of a model standing at that wall, facing the room (W = smallest x, N = smallest z)


def put(glb, x, z, rot=0, s=1, lights=(), y=0):
    kit = glb.startswith('rock_')
    e = {'glb': f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if kit else f'art/zespol/jaskinie/kuznia/cave_forge_{glb}_01.glb',
         'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if kit:
        e['paint'] = PAL
    if lights:
        e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]
    elif glb in FINE:
        e['lod'] = 'fine'
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=0, side=0):
    """at bearing b of a room, d studs from its centre (`side` studs along the wall), facing the centre"""
    a = math.radians(b); r = R[room]; c, n = math.cos(a), math.sin(a)
    put(glb, r['x'] + c * d - n * side, r['z'] + n * d + c * side, math.degrees(math.atan2(-c, -n)) + turn, s, lights, y)


def hall(i, y=0, lights=(), skip=(), vault='vault', rot=0):
    """the vault of an octagon hall with its eight wall piers"""
    r = R[i]; k, h = r['r'] / 83.7, r['h'] / 56.4
    put(vault, r['x'], r['z'], rot, [round(k, 3), round(k, 3), round(h, 3)], lights, y)
    for b in range(8):
        if b not in skip:
            ring('pier', i, 22.5 + 45 * b, 80 * k + .6, s=[.92, .92, round(h, 3)], y=y)


# 1 the Gate of the Deep --------------------------------------------------------------------------------------------
put('gateway', -286, 0, E, [1, 1, .92]); put('doors', -287, 0, E, [1, 1, .92])
for x in (-356, -318):
    for k in (-1, 1):
        put('pillar', x, k * 27, 0, [.95, .95, .79])
for k in (-1, 1):
    put('brazier', -299.5, k * 21, 0, 1.1, [((0, 0, 11), WARM, 34, 1.9)] if k < 0 else ())
    put('swag', -337, k * 27, 0, [1.25, 1, .85])
put('road', -326, 0, 90); put('ingots', -340, -40, 14, 1.2); put('hammers', -326, -45, N, .95)

# 2 the Great Forge -------------------------------------------------------------------------------------------------
put('vault', -135, 0, E)  # (its two signs: over the way in and opposite)
for b in range(8):
    ring('atlantb' if b % 2 else 'atlant', 2, 22.5 + 45 * b, 79.5)
put('crucible', -135, 0, E, [.74, .74, .85], [((0, 0, 11), HOT, 40, 2.4), ((0, 0, 46), COLD, 40, 2.6)], y=6.6)
put('seal', -135, 0, E); put('runs', -135, 0, 0)
for b in (45, 135, 225, 315):
    ring('hearth', 2, b, 89 if b == 45 else 85.5, s=1.04)  # (45: a vein of ore stands before it)
put('gateway', -221, 0, W); put('gateway', -49, 0, E); put('gatewayb', -135, 86, S); put('gatewayb', -135, -86, N)
for b, k in ((45, 1), (225, 1)):
    ring('bellows', 2, b, 83.5, side=-21, s=.9, turn=20)
for x, z in ((-66, -31), (-66, 31)):  # the cold light of the smoke hole on the two giants of the far wall
    OUT.append({'p': [x - 14, 24, z], 'lights': [{'p': [0, 0, 0], 'c': COLD, 'range': 38, 'b': 3.2}]})

for k in (-1, 1):  # the coals by the way to the Heart
    put('brazier', -61, k * 15.5, 0, 1.15, [((0, 0, 11), WARM, 34, 2.0)] if k > 0 else ())

# 3 the Gullet ------------------------------------------------------------------------------------------------------
gx = -139
put('atlant', gx, -305, 0, 2.0, [((0, -9, 20.5), HOT, 40, 2.6)], y=-40); put('bridge', gx, -305, 0, 1.3, y=-16.6)
put('bigchain', -135, -250, -8, 1, y=4)
ring('wreck', 3, 204, 61.5, 10, .92, y=-6.2); ring('face', 3, 337, 64.5, 6, y=-6)  # big shapes at both sides of the view from the gate
for g, b, d, t, s in (('rock_column_01', 218, 71, 0, .9), ('rock_buttress_01', 180, 67, 0, 1.15), ('rock_buttress_02', 148, 65, 0, 1.1), ('rock_column_02', 316, 70, 90, .8),
                      ('rock_buttress_01', 35, 69, 0, .9), ('rock_spikes_02', 165, 62, 0, .9), ('rock_spikes_01', 125, 62, 50, .8)):
    ring(g, 3, b, d, t, s, y=-6.4)
for x, z in ((-172, -262), (-100, -250), (-150, -205)):
    put('rock_hang_01', x, z, x, 1, y=CE[int((z + half) / st)][int((x + half) / st)] + 1.5)
for x, y, z, r, b in ((-161, 15, -314, 58, 4.2), (-117, 15, -314, 58, 4.2), (-98, 9, -238, 40, 2.6), (-172, 9, -238, 40, 2.6)):  # cold light behind the bridge, a little on the two heaps
    OUT.append({'p': [x, y, z], 'lights': [{'p': [0, 0, 0], 'c': COLD, 'range': r, 'b': b}]})

# 4 the Smelter -----------------------------------------------------------------------------------------------------
put('bigchain', -135, 246, 12, 1, y=-1)
t = math.radians(-152); put('tiltpot', -135 - math.sin(t) * 14.5, 310.5 - math.cos(t) * 14.5, -152, 1.25, [((-3, -22, 9), HOT, 40, 3.6)], y=-6)  # the stream falls into the pool of the cave
put('runner', -144.4, 301, 87, [.66, 1, 1], y=-4.6); put('moulds', -157, 288.5, S, 1.08, y=-4.6)
for x, z, l in ((-99, 294, 1), (-185, 290, 1)):
    put('furnace', x, z, math.degrees(math.atan2(-135 - x, 236 - z)), 1.05, [((0, -15, 7), HOT, 32, 1.8)] if l else (), y=-6)
for b in (196, 318):
    ring('furnace', 4, b, 66, y=-6, s=1.05)
ring('ingots', 4, 160, 63, y=-6, s=1.3); ring('bellows', 4, 26, 66, turn=0, y=-6, s=1.1)
put('gatewayb', -135, 164.5, N, [1, 1, .84], y=-6)
for b, g, t in ((230, 'rock_buttress_02', 0), (338, 'rock_spikes_01', 0)):
    ring(g, 4, b, 67, t, .9, y=-6.4)
OUT.append({'p': [-135, 14, 268], 'lights': [{'p': [0, 0, 0], 'c': COLD, 'range': 44, 'b': 2.4}]})

# 5 the Golem Foundry -----------------------------------------------------------------------------------------------
hall(5, 4, skip=(2,))
put('castfloor', 74, -202.5, 0, y=4)
put('golem', 81, -264.5, N, 1.04, [((0, -15, 15), WARM, 38, 2.6), ((-14, -18, 25), COLD, 38, 2.0)], y=4)
ring('mould', 5, 225, 56, y=4); ring('gantry', 5, 315, 57.5, y=4); ring('armcart', 5, 315, 57, y=4)
ring('hammers', 5, 45, 58, y=4); ring('ingots', 5, 160, 60, y=4, s=1.4); ring('ingots', 5, 345, 57, y=4, s=1.2)
put('gatewayb', 18, -210.3, 82.4, [1.04, 1, .95], y=4); put('gatewayb', 83, -139, S, [1.22, .9, .95], y=4)

# 6 the Armoury -----------------------------------------------------------------------------------------------------
hall(6, 4, vault='vaultb'); put('paving', 81, 202.5, 0, 1.08, y=4)
for i, (b, k) in enumerate(((0, -1), (0, 1), (45, -1), (45, 1), (90, -1), (90, 1), (315, -1), (315, 1))):
    ring(('armor', 'armorb', 'armorb', 'armor', 'armor', 'armorx', 'armorb', 'armor')[i], 6, b, 59.2, side=k * 9.4, y=4, s=[1, 1, .95], lights=[((-9.4, -13, 17), COLD if b == 0 else WARM, 38, 2.2)] if k > 0 and b in (0, 90) else ())
    if i in (1, 3, 4, 6): OUT[-1]['paint'] = {'steel': ['#454B56', 'Metal']}
ring('shieldwall', 6, 135, 59.6, y=4); ring('shieldwall', 6, 225, 59.6, y=4)
put('gatewayb', 18, 210.3, 97.6, [1.04, 1, .95], y=4); put('gatewayb', 83, 139, N, [1.22, .9, .95], y=4)

# 7 the Heart -------------------------------------------------------------------------------------------------------
hall(7, skip=(2, 5, 6), rot=E)
put('seal', 148.5, 0, E, .8); put('heartcore', 148.5, 0, 25, 1, [((0, 0, 15), HOT, 40, 2.6)])
put('firstanvil', 146, -60, N, 1, [((0, -15, 21), COLD, 38, 2.4)])
for k in (-1, 1): OUT.append({'p': [148.5 + k * 11, 15, -76], 'lights': [{'p': [0, 0, 0], 'c': COLD, 'range': 30, 'b': 2.6}]})  # the back of the niche is the brighter ground of the anvil
put('basin', 148.5, 72.9, S)
for b in (45, 315):
    ring('shieldwall', 7, b, 57.4, s=.95)
put('gateway', 207.5, 0, E); put('gateway', 89, 0, W)

# 8 the Antechamber --------------------------------------------------------------------------------------------------
put('gateway', 254.5, 0, W); put('bossframe', 391, 0, E, 1)
for x in (270, 300, 330):
    for k in (-1, 1):
        put('pillar', x, k * 27, 0, [1, 1, 1])
        if x < 330: put('swag', x + 15, k * 27, 0, [1.2, 1, 1])
for x in (285, 315):
    for k in (-1, 1):
        put('brazier', x, k * 27, 0, 1.1, [((0, 0, 12), WARM, 32, 1.8)] if (x, k) in ((285, 1), (315, -1)) else ())
for k in (-1, 1):
    put('kneeler', 362, k * 25.5, E + k * -22, 1.05, [((k * 6, -14, 22), COLD, 34, 1.9)])
put('road', 292, 0, 90); put('road', 332, 0, 90)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
per, mesh, fine = {}, 0, 0
for e in OUT:
    r = min((q for q in R.values() if q['i'] < 9), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
    if e.get('glb'):
        b = open(os.path.join(HERE, '../../../..', e['glb']), 'rb').read(); n = len(json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])['meshes']); mesh += n; fine += n * (e.get('lod') == 'fine')
print(len(OUT), 'placements;', mesh, 'meshes,', fine, 'of them fine; lights', sum(per.values()), dict(sorted(per.items())))
