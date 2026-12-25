"""Places the models in the Forge of the Deep -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, CE = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
PAL = {'skala': ['#4E4B49', 'Basalt'], 'ciemna': ['#292726', 'Basalt'], 'nalot': ['#716D69', 'Slate']}
# the stone of the Great Forge, warm and smoked. Both tones in Slate: the game shows Basalt a third darker than Slate, and the giants fell apart in white and black patches
STONE = {'stone': ['#625F5A', 'Slate'], 'dark': ['#43403C', 'Slate'], 'pale': ['#75716A', 'Slate']}
COALS = dict(STONE, ember=['#FF8A2E', 'Neon'])
FINE = {'seal', 'runs', 'road', 'ingots', 'hammers', 'bellows', 'swag', 'castfloor', 'paving', 'spill', 'rock_rubble_01'}  # low graphics leave them out
WARM, HOT, COLD, FIRE = '#FFB35C', '#FF7A2A', '#A9C2E6', '#FF9444'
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
HALL2 = len(OUT)
put('vault', -135, 0, E)  # (its two signs: over the way in and opposite)
for b in range(8):
    ring('atlantb' if b % 2 else 'atlant', 2, 22.5 + 45 * b, 79.5)
put('crucible', -135, 0, E, [.74, .74, .85], [((0, 0, 11), HOT, 40, 2.4)], y=6.6)
put('seal', -135, 0, E); put('runs', -135, 0, 0)
for b in (45, 135, 225, 315):
    ring('hearth', 2, b, 89 if b == 45 else 85.5, s=1.04, lights=[((0, -13, 7.5), FIRE, 40, 3.6)])  # (45: a vein of ore stands before it) the four fires light the eight giants
put('gateway', -221, 0, W); put('gateway', -49, 0, E); put('gatewayb', -135, 86, S, [1.05, 1, 1.12]); put('gatewayb', -135, -86, N, [1.05, 1, 1.12])
for b, k in ((45, 1), (225, 1)):
    ring('bellows', 2, b, 83.5, side=-21, s=.9, turn=20)
for k in (-1, 1):  # the coals by the way to the Heart
    put('brazier', -61, k * 15.5, 0, 1.15)
for e in OUT[HALL2:]:
    n = e['glb'].split('cave_forge_')[1][:-7]
    if n in ('vault', 'atlant', 'atlantb', 'gateway', 'gatewayb', 'hearth', 'brazier'): e['paint'] = COALS if n == 'hearth' else STONE

# 3 the Gullet ------------------------------------------------------------------------------------------------------
gx, gz = -140, -297
put('colossus', gx, gz, 0, 3.1, [((-6.5, -11, 19.6), HOT, 40, 3.4), ((6.5, -11, 19.6), HOT, 40, 3.4), ((0, -12, 28), WARM, 40, 2.2)], y=-49.5)  # up to his belt in the lake
put('bigchain', -176, -224, 90, .7, y=4.4)  # along the west wall: nothing of it before the giant as one sees him from the gate
for b, d, t, s, l in ((207, 63.5, 4, 1.05, 1), (231, 63, 0, .9, 0), (321, 65, 0, 1.0, 0), (299, 62, 6, .9, 0)):  # the walls glow
    ring('cleft', 3, b, d, t, s, [((0, -8, 7), HOT, 34, 2.4)] if l else (), y=-6)
ring('ruin', 3, 182, 63.5, 12, .95, y=-6); ring('face', 3, 343, 62, 10, .92, y=-5.4)
for g, b, d, t, s in (('rock_column_01', 238, 71, 0, .9), ('rock_buttress_02', 152, 65, 0, 1.0)):
    ring(g, 3, b, d, t, s, y=-6.4)

put('millhall', -96.5, -186.8, -146, [1, .85, 1], [((9, -14, 11), HOT, 40, 2.8)], y=-6)  # opposite the giant: the fallen hammer mill
put('gatewayb', -74, -222, -97.6, [1, 1, 1.05], y=-6)

# 4 the Smelter -----------------------------------------------------------------------------------------------------
K = 2.05; t = math.radians(-160); px, pz = -135, 296  # the stream falls into the pool of the cave
put('tiltpot', px - math.sin(t) * 11.5 * K, pz - math.cos(t) * 11.5 * K, -160, K, [((0, -15.5, 4), WARM, 40, 6), ((0, -23, 6), HOT, 40, 5)], y=-6)
put('runner', -147, 293, 87, [.75, 1, 1], y=-4.6); put('moulds', -164, 284.5, S, 1.08, y=-4.6)
for x, z, l in ((-86, 291, 1), (-190, 284, 0)):
    put('furnace', x, z, math.degrees(math.atan2(-135 - x, 226 - z)), 1.15, [((0, -15, 7), HOT, 38, 3.4)] if l else (), y=-6)
ring('battery', 4, 187, 64.2, y=-6, s=[1.05, 1, 1.15], lights=[((0, -17, 8), HOT, 40, 3.8)]); ring('hopper', 4, 331, 67, y=-6, s=1.1); put('gatewayb', -68.5, 222.5, -82.4, [1.06, 1, 1.05], y=-6); put('spill', px, pz, S, 1, y=-6)
ring('ingots', 4, 147, 61, turn=-20, y=-6, s=1.3); ring('bellows', 4, 26, 66, turn=0, y=-6, s=1.1)
put('gatewayb', -135, 169, N, [1.12, 1, 1.2], y=-6)  # high over the way in: nothing of it before the player's camera
OUT.append({'p': [-135, 4, 262], 'lights': [{'p': [0, 0, 0], 'c': WARM, 'range': 40, 'b': 5.5}]})  # the glow of the metal on the floor of the hall

# 5 the Golem Foundry -----------------------------------------------------------------------------------------------
hall(5, 4, skip=(2,))
put('castfloor', 74, -202.5, 0, y=4)
put('golem', 80, -265.2, -9, 1.04, [((0, -17, 9), WARM, 34, 1.1), ((-15, -16, 27), COLD, 36, 1.1)], y=4)
ring('mould', 5, 225, 56, y=4); ring('gantry', 5, 315, 57.5, y=4); ring('armcart', 5, 315, 57, y=4)
ring('hammers', 5, 45, 58, y=4); ring('ingots', 5, 160, 60, y=4, s=1.4); ring('ingots', 5, 345, 57, y=4, s=1.2)
put('gatewayb', 18, -210.3, 82.4, [1.04, 1, .95], y=4); put('gatewayb', 83, -139, S, [1.22, .9, .95], y=4)

# 6 the Armoury -----------------------------------------------------------------------------------------------------
hall(6, 4, vault='vaultb'); put('paving', 81, 202.5, 0, 1.08, y=4)
for i, (b, k) in enumerate(((0, -1), (0, 1), (45, -1), (45, 1), (90, -1), (90, 1), (315, -1), (315, 1))):
    ring(('armor', 'armorb', 'armorb', 'armor', 'armor', 'armorx', 'armorb', 'armor')[i], 6, b, 59.2, side=k * 9.4, y=4, s=[1, 1, .95], lights=[((-9.4, -15, 13), COLD if b in (0, 90) else WARM, 38, 1.6)] if k > 0 else ())
    if i in (0, 1, 3, 4, 6): OUT[-1]['paint'] = {'steel': ['#454B55' if i < 2 else '#6C7480', 'Metal']}  # (0 and 1: the two at the left of the way in, right under the lamp; lighter steel burns out to white in the game)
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
for k in (-1, 1): put('gatewayb', 121.5, k * 52, 90 + k * 60, [.92, 1, .95])  # the ways to the Foundry and to the Armoury

# 8 the Antechamber --------------------------------------------------------------------------------------------------
put('gateway', 254.5, 0, W); put('bossframe', 391, 0, E, 1)
for x in (270, 300, 330):
    for k in (-1, 1):
        put('pillar', x, k * 27, 0, [1, 1, 1])
        if x < 330: put('swag', x + 15, k * 27, 0, [1.2, 1, 1])
for x in (285, 315):
    for k in (-1, 1):
        put('brazier', x, k * 27, 0, 1.1, [((0, 0, 18), WARM, 34, 1.8)] if (x, k) in ((285, 1), (315, -1)) else ())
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
