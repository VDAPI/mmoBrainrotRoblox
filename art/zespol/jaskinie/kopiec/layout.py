"""Where everything stands: writes place.json (docs/zespol/jaskinie/R01/BRIEF.md §3) from the cave's export.
    python3 layout.py /tmp/kopiec/view.json        from the repository's root or anywhere
`paint` = colours of the shared rocks here (part of the mesh name -> hex, material): earth instead of stone.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1]))
LIB = json.load(open(os.path.join(HERE, 'lights.json')))
MINE, ROCKS = 'art/zespol/jaskinie/kopiec/cave_warren_%s_01.glb', 'art/zespol/jaskinie/skaly/cave_rock_%s.glb'
PAINT = {'earth': {'skala': ['#5A4735', 'Ground'], 'ciemna': ['#33291F', 'Mud'], 'nalot': ['#6B5A40', 'Ground']},
         'stone': {'skala': ['#53514F', 'Slate'], 'ciemna': ['#2B2A2C', 'Basalt'], 'nalot': ['#6E6A62', 'Slate']}}
half, st = D['half'], D['step']
R = {r['i']: r for r in D['rooms']}
out = []


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    f = D['floor'][j][i]
    return None if f is False else (f, D['ceiling'][j][i])


def floor(x, z):
    """floor under a point; in the rock: the nearest open column's"""
    for d in range(0, 40, 2):
        q = [c for c in (cell(x + d * math.cos(a), z + d * math.sin(a)) for a in [k * math.pi / 6 for k in range(12)]) if c]
        if q:
            return min(c[0] for c in q)
    return 0


# only at high detail: flat or small things and what hangs, none with collision (cave_models.py checks it)
FINE = {'rock:rubble_01', 'rock:hang_01', 'rock:hang_02', 'roots_hang', 'roots_wall', 'bones', 'mushrooms', 'track_24', 'boards',
        'cage', 'cocoons', 'bridge_post', 'web_canopy', 'hide_rug'}


def put(name, x, z, rot, y=None, s=1, lights=0, dy=0.0, paint='earth'):
    """lights: how many of the model's own lights burn (the first ones)"""
    rock = name.startswith('rock:')
    e = {'glb': ROCKS % name[5:] if rock else MINE % name,
         'p': [round(x, 1), round((floor(x, z) if y is None else y) + dy, 2), round(z, 1)], 'rot': round(rot), 's': s}
    if rock:
        e['paint'] = PAINT[paint]
    if name in FINE:
        e['lod'] = 'fine'
    if lights:
        e['lights'] = [dict(l) for l in LIB[name][:lights]]
    out.append(e)


def at(room, deg, r):
    a = math.radians(deg); q = R[room]
    return q['x'] + math.cos(a) * r, q['z'] + math.sin(a) * r


def wall(name, room, deg, r, turn=0, **k):
    """at a bearing (0 = +x, 90 = +z) r studs from the room's centre, front to the centre"""
    a = math.radians(deg); x, z = at(room, deg, r)
    if R[room]['core'] and 'y' not in k:  # the floor climbs into the wall: stand on the floor by the core
        k['y'] = min(floor(*at(room, deg, R[room]['core'] + d)) for d in (2, 5))
    put(name, x, z, math.degrees(math.atan2(-math.cos(a), -math.sin(a))) + turn, **k)


REACH = {'rock:hang_01': 8, 'rock:hang_02': 8, 'roots_hang': 4.4, 'cocoons': 4.4}  # half width of what touches the ceiling


UP = {'rock:hang_01': 4.6, 'rock:hang_02': 4.6, 'roots_hang': 2.0, 'cocoons': 1.9, 'cage': 1.9}  # how deep in the rock (R05: the game showed the slabs)


def hang(name, x, z, rot=0, s=1, up=0, **k):
    """origin over the highest ceiling under the model's outline, so that no edge of it hangs in the air"""
    up += UP[name]
    if not cell(x, z):
        return
    r = REACH.get(name, 1) * (s if not isinstance(s, list) else max(s[:2]))
    n = max(1, int(r))
    c = [cell(x + r * u / n, z + r * v / n) for u in range(-n, n + 1) for v in range(-n, n + 1) if u * u + v * v <= n * n]
    put(name, x, z, rot, y=max([q[1] for q in c if q and q[1] < 60] or [59]) + up, s=s, **k)


def door(name, a, b, r, w=20.25, h=1.2, c=0.0, **k):
    """a frame across the corridor from room a towards room b, at most r studs from a's centre. The drawn passage winds: its
    mouth lies c studs beside the straight line (cavespots --check guards the line), so the frame spans both."""
    p, e = R[a], R[b]
    t = math.atan2(e['z'] - p['z'], e['x'] - p['x'])
    sx = max(1, (w / 2 - 1 + abs(c) / 2) / 10.6)
    on = lambda q, u: (p['x'] + math.cos(t) * q - math.sin(t) * u, p['z'] + math.sin(t) * q + math.cos(t) * u)

    def free(q):  # both posts stand in the open, not in the rock
        v = [cell(*on(q, c / 2 + u * sx)) for u in (-12.5, 12.5)]
        return all(o and o[1] - o[0] > 14 for o in v)
    while name == 'beam_arch' and r > p['core'] + 4.5 and not free(r):
        r -= 1
    x, z = on(r, c / 2)
    put(name, x, z, math.degrees(math.atan2(-math.cos(t), -math.sin(t))), s=[round(sx, 3), 1, h if name == 'beam_arch' else 1],
        y=min(floor(*on(q, c / 2)) for q in (r - 10, r - 5, r)), **k)


def span(name, a, b, length, y, **k):
    """a model lying along X between two points"""
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    put(name, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(-dz, dx)), y=y, s=[round(L / length, 3), 1, 1], **k)


exec(open(os.path.join(HERE, 'places.py')).read())
json.dump(out, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
print(len(out), 'placements')
