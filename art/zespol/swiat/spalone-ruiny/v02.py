"""Spalone Ruiny v02: the same town plan as v01 (walls, gate, square, house plots, bridge, moat), built anew.

Run by build.py --ver v02 inside its namespace, after mur.py. What changed: every burnt house is its own building
(an inn with its burnt timber storey, a merchant's facade standing alone, a bakery under half a roof, a timber
skeleton, a narrow tower house ...), walls are laid of blocks whose soot fades, the town hall's belfry is 45 studs
high (the art's units; 76 in the game), the gate has its whole arch back and frames the belfry, the paving lies over
the game's terrain (z 0.2 here), the moat's rims have an apron over the terrain's ragged edge, and the market's cloth
is sooty."""
PAL.update({
    'kamien3': '#857B6F', 'kamien': '#6B645C', 'kamien2': '#4F4A46', 'osmal': '#34302E', 'sadza': '#1C1A1A',
    'zimny2': '#7B8084', 'zimny': '#626970', 'tynk': '#9A8868', 'tynk2': '#7A694F', 'tynk_o': '#4C4137',
    'cegla': '#84503A', 'cegla2': '#643C2E', 'cegla_o': '#402C26',
    'bruk': '#57524E', 'bruk2': '#676159', 'kraweznik': '#46423F',
    'popiol': '#77706B', 'popiol2': '#605A56', 'popiol3': '#8B837C',
    'wegiel': '#1F1A18', 'wegiel2': '#2F2723', 'belki': '#3A2D24', 'drewno': '#4A3B30', 'deski': '#5C4A38',
    'plotno': '#5A3A30', 'plotno2': '#6B5C45', 'plotno3': '#3E4850', 'worek': '#746650', 'dzban': '#6E4631',
    'dzban2': '#80573C', 'braz': '#7A5830', 'braz2': '#916C38', 'patyna': '#46594F',
    'gont': '#3A302C', 'gont2': '#4A3A33', 'szkarlat': '#5A2A24',
})
ALLPAL.update(PAL)
CTX.update({'c_ash': '#7E6E5E', 'c_ash2': '#76675A', 'c_ash3': '#86766A', 'c_trail': '#64584C'})
ALLPAL.update(CTX)
ROUGH.update({'braz': 0.45, 'braz2': 0.4})
GR = 0.2        # the game's terrain in the art's height (ground.sink)
COPING = (3.4, 5.6)
PV = 0.44       # the paving's top


def plinth(W, D, door=1.8, m='kamien2', h=0.9):
    for x0, x1, y0, y1 in ((-W / 2 - 0.25, -door, -D / 2 - 0.25, -D / 2 + 0.6), (door, W / 2 + 0.25, -D / 2 - 0.25, -D / 2 + 0.6),
                           (-W / 2 - 0.25, W / 2 + 0.25, D / 2 - 0.6, D / 2 + 0.25), (-W / 2 - 0.25, -W / 2 + 0.6, -D / 2 + 0.6, D / 2 - 0.6),
                           (W / 2 - 0.6, W / 2 + 0.25, -D / 2 + 0.6, D / 2 - 0.6)):
        boxr(m, x0, x1, y0, y1, -0.3, h)


def shell(W, D, c, m, seed, t=1.1, ramp='kamien', ops=None, at=None, p=1.6, jag=0.5, burn=0.12, stones=1, quo=None,
          sills=True, floor='popiol2', door=True, plh=0.9):
    """Four walls round a plot: corner heights c = (sw, se, ne, nw), the walls' middles m = (s, e, n, w)."""
    ops, at = ops or {}, at or {}
    sw, se, ne, nw = c
    d = D / 2 - t
    jg = jag if isinstance(jag, dict) else {k: jag for k in 'senw'}
    pp = p if isinstance(p, dict) else {k: p for k in 'senw'}
    for k, (key, frame, L, a, b_) in enumerate((
            ('s', ((0, -D / 2 + t / 2, 0), 0.0), W / 2, sw, se), ('e', ((W / 2 - t / 2, 0, 0), math.pi / 2), d, se, ne),
            ('n', ((0, D / 2 - t / 2, 0), math.pi), W / 2, ne, nw), ('w', ((-W / 2 + t / 2, 0, 0), -math.pi / 2), d, nw, sw))):
        mid = m[k]
        hf = mid if callable(mid) else prof(a, mid, b_, -L, L, at.get(key, 0.5), pp[key])
        with place(frame[0], rz=frame[1]):
            wall(-L, L, hf, t, ops.get(key, ()), ramp, seed * 10 + k, jag=jg[key], burn=burn, stones=stones, sills=sills,
                 cuts=getattr(hf, 'cuts', ()))
    plinth(W, D, 1.8 if door else 0.0, h=plh)
    if floor:
        boxr(floor, -W / 2 + t, W / 2 - t, -D / 2 + t, D / 2 - t, -0.2, PV)
    for (x, y, sx, sy, h) in quo or ():
        quoins(x * W / 2, y * D / 2, sx, sy, h, m=RAMPS[ramp][:1] + RAMPS[ramp][2:3] if ramp != 'tynk' else ('kamien3', 'kamien2'))


DOOR = (-1.7, 1.7, -0.3, 5.6)


def lintel(y, z=5.6, w=2.4, m='belki'):
    boxr(m, -w, w, y - 0.2, y + 0.95, z, z + 0.6)


def coal(c, r, seed, w=140):
    ember_heap((c[0], c[1], c[2]), r, seed, 4)
    light((c[0], c[1], c[2] + 1.6), w)


# ---------------------------------------------------------------- the ten houses
def h_inn():
    """South-west: the inn. Stone below; of its timber storey the street side stands with panels and a plate, the
    middle floor sags from the back wall into the hall."""
    W, D = 15.0, 11.0
    shell(W, D, (7.0, 7.0, 4.2, 7.0), (7.0, 7.0, 3.0, 7.0), 21, ramp='kamien', jag={'s': 0.0, 'w': 0.0, 'e': 0.3, 'n': 0.9},
          at={'n': 0.4}, ops={'s': (DOOR, (-6.0, -3.6, 2.8, 5.6), (3.6, 6.0, 2.8, 5.6)), 'w': ((-1.2, 1.2, 2.8, 5.6),),
                              'e': ((-1.2, 1.2, 2.8, 5.6),)}, quo=((-1, -1, -1, -1, 7), (1, -1, 1, -1, 7)))
    lintel(-D / 2)
    # the storey stands out half a stud over the street on its joists' ends
    for k in range(8):
        boxr('wegiel2' if k % 2 else 'belki', -6.9 + k * 1.95, -6.5 + k * 1.95, -D / 2 - 0.75, -D / 2 + 1.2, 6.95, 7.4)
    with place((0, -D / 2 - 0.35, 7.4)):
        timber(-W / 2 - 0.2, W / 2 + 0.2, 0, 6.2, 8, 211, keep=(1.0, 1.0, 1.0, 1.0, 0.62, 0.85, 0.35, 0.5), plate=(0, 1, 2))
    with place((-W / 2 + 0.4, 0.0, 7.0), rz=-math.pi / 2):
        timber(-4.6, 4.9, 0, 6.6, 5, 212, keep=(0.3, 0.55, 0.8, 1.0, 1.0), plate=(3,))
    floor_boards(-W / 2 + 1.0, 1.4, -D / 2 + 1.1, D / 2 - 1.1, 7.35, 4.3, 213)
    for y in (-1.6, 2.6):       # what it came to rest on: two posts of the hall
        boxr('wegiel', 0.5, 1.1, y - 0.3, y + 0.3, 0.3, 4.3)
    heap((4.6, 2.6, PV), 2.6, 214, 7)
    coal((4.4, -1.6, PV), 1.9, 215)


def h_merchant():
    """West of the square: the merchant's stepped gable stands alone over the market, the sky in its windows; two
    stubs of side walls hold it, the rest burnt out."""
    W, D = 14.0, 11.0

    def steps(u):
        a = abs(u + 0.3)
        return 18.6 if a < 1.7 else 16.6 if a < 3.3 else 14.4 if a < 4.9 else (12.2 if u < 0 else 9.4)
    steps.cuts = (-5.2, -3.6, -2.0, 1.4, 3.0, 4.6)
    shell(W, D, (12.0, 9.6, 2.4, 4.0), (steps, 5.0, 2.0, 5.0), 22, ramp='zimny', jag={'s': 0.12, 'e': 0.6, 'n': 0.5, 'w': 0.6}, p=1.3,
          ops={'s': (DOOR, (-5.6, -3.4, 2.8, 5.6), (3.4, 5.6, 2.8, 5.6), (-5.2, -3.6, 8.4, 11.2), (-1.1, 0.9, 8.4, 11.2, 1.0),
                     (2.6, 4.2, 8.4, 11.2), (-1.1, 0.9, 13.6, 15.4, 0.8))}, quo=((-1, -1, -1, -1, 12), (1, -1, 1, -1, 9)))
    boxr('zimny2', -W / 2 - 0.2, W / 2 + 0.2, -D / 2 - 0.25, -D / 2 + 0.1, 7.0, 7.5)
    boxr('zimny2', -2.4, 2.4, -D / 2 - 0.3, -D / 2 + 0.2, 5.6, 6.4)
    # joists of the two floors left in the facade's back, burnt short
    rr = random.Random(221)
    for z, xs in ((7.0, (-5.6, -3.6, -1.6, 0.4, 2.4, 4.4)), (12.0, (-3.9, -2.0, 0.0, 2.0))):
        for x in xs:
            e = rr.uniform(1.2, 3.4)
            beam('wegiel', (x, -D / 2 + 0.6, z), (x, -D / 2 + 1.1 + e, z - 0.1), 0.5, 0.42)
    beam_heap((0.5, 1.6, PV), 0.2, 222, 4, 7.5)
    heap((-3.8, 2.6, PV), 2.4, 223, 6, ms=('zimny', 'zimny2', 'kamien2', 'osmal'))


def h_bakery():
    """South-west of the hall: the bakery, both gables up, its back roof slope whole in rafters with a skin of
    shingles left, the oven's great stack through the ridge end."""
    W, D = 15.0, 11.0
    shell(W, D, (6.4, 6.4, 6.4, 6.4), (6.4, 12.6, 6.4, 12.6), 23, ramp='tynk', p=1.0, jag={'s': 0.7, 'e': 0.12, 'n': 0.0, 'w': 0.12},
          ops={'s': (DOOR, (-6.0, -3.6, 2.8, 5.6), (3.6, 6.0, 2.8, 5.6)), 'e': ((-1.1, 1.1, 2.8, 5.6), (-0.9, 0.9, 8.4, 9.8, 0.8)),
               'n': ((-1.2, 1.2, 2.8, 5.6),)}, quo=((1, -1, 1, -1, 6), (-1, 1, -1, 1, 6)))
    lintel(-D / 2)
    boxr('wegiel', -W / 2 + 0.2, W / 2 - 0.2, D / 2 - 0.9, D / 2 - 0.2, 6.3, 6.8)      # the wall plate the feet rest on
    boxr('wegiel', -W / 2 + 0.3, W / 2 - 0.3, -0.35, 0.35, 11.9, 12.6)               # the ridge, gable to gable
    roof_side(-W / 2 + 1.5, W / 2 - 1.5, (0.1, 12.3), (D / 2 - 0.5, 6.85), 8, 231, patches=((3, 6, 0.45, 1.05), (4, 7, 0.0, 0.5), (0, 1, 0.6, 1.05)))
    # the oven: a brick dome by the west gable, its stack over the ridge
    with place((-W / 2 + 3.0, -1.2, 0)):
        cyl('cegla2', (0, 0, 0.2), 2.3, 2.2, 8, 2.1)
        cyl('cegla_o', (0, 0, 2.4), 2.1, 1.4, 8, 0.9)
        boxr('czern', 1.7, 2.32, -0.8, 0.8, 0.9, 2.1)
    stack(-W / 2 - 0.9, 0.0, -0.3, 18.6, 1.4, 1.7, 232)
    solid(-W / 2 - 2.3, -W / 2 + 0.4, -1.7, 1.7, -0.5, 16)
    beam_heap((2.6, -2.2, PV), 0.15, 233, 3, 5.5)
    coal((3.8, 1.2, PV), 1.7, 234)


def h_corner():
    """North-west yard: hardly more than one corner, three floors high, with the triangle of boards still in it."""
    W, D = 13.0, 10.0
    shell(W, D, (2.6, 1.4, 5.2, 16.2), (1.8, 2.0, 2.6, 3.4), 24, ramp='kamien', p={'s': 2.0, 'e': 2.0, 'w': 2.0, 'n': 1.15}, jag=0.6,
          at={'n': 0.42, 'w': 0.62}, ops={'n': ((1.0, 3.2, 2.8, 5.6), (1.8, 4.0, 8.4, 11.2)), 'w': ((-2.6, -0.8, 2.8, 5.6), (-3.0, -1.4, 8.4, 11.2))},
          quo=((-1, 1, -1, 1, 15),))
    with place((-W / 2 + 1.1, D / 2 - 1.1, 0)):
        for k in range(3):      # joists from the back wall into the west wall's corner, each shorter
            x = 0.6 + k * 1.35
            beam('wegiel', (x, 0.5, 6.9), (x, -4.4 + k * 1.1, 6.8), 0.45, 0.42)
        for k in range(4):
            boxr('deski' if k % 2 else 'wegiel2', 0.0, 3.7 - k * 0.8, -1.0 - k * 1.05, -0.05 - k * 1.05, 7.12, 7.32)
        beam('wegiel', (0.6, 0.5, 11.2), (0.6, -2.4, 11.1), 0.42)
    heap((1.6, -0.6, PV), 3.0, 241, 9)
    heap((5.4, -5.6, GR), 2.0, 242, 5)
    beam_heap((-2.6, -2.8, PV), 1.2, 243, 3, 5)


def h_skeleton():
    """South-east: a timber house on a knee-high footing: only its frame stands, black, a little out of true, round a
    tall brick stack."""
    W, D, H = 14.0, 11.0, 7.4
    shell(W, D, (1.9, 1.9, 1.9, 1.9), (1.9, 1.9, 1.9, 1.9), 25, ramp='kamien', jag=0.0, ops={'s': ((-1.7, 1.7, -0.3, 5.6),)}, quo=None, burn=0.3, plh=0.8)
    lean = 0.55
    X = (-6.6, -3.4, 3.4, 6.6)
    rr = random.Random(251)

    def post(x, y, h, whole):
        if whole:
            beam('wegiel', (x, y, 1.8), (x + lean, y, 1.8 + h), 0.7)
        else:
            stub((x, y, 1.8), h, 0.35, (lean * h / H, 0), 1.0, 'wegiel2', int(x * 10 + y))
    for x in X:
        post(x, -D / 2 + 0.55, H, True)
    for x, h in zip(X, (H, H, 3.2, 1.6)):
        post(x, D / 2 - 0.55, h, h == H)
    post(-6.6, 0, H, True)
    post(6.6, 0, 4.4, False)
    zt = 1.8 + H
    beam('wegiel', (-7.0 + lean, -D / 2 + 0.55, zt + 0.2), (7.2 + lean, -D / 2 + 0.55, zt + 0.2), 0.7)
    beam('belki', (-7.0 + lean, D / 2 - 0.55, zt + 0.2), (-2.4 + lean, D / 2 - 0.55, zt + 0.2), 0.7)
    beam('wegiel', (-6.6 + lean, -D / 2, zt + 0.2), (-6.6 + lean, D / 2, zt + 0.2), 0.7)
    # the rails, plaster under two of them; upper posts on the front plate, half a gable of rafters on the west end
    for a, b_, f in ((-6.6, -3.4, 'tynk_o'), (3.4, 6.6, 'tynk2')):
        beam('belki', (a + lean * 0.4, -D / 2 + 0.55, 4.9), (b_ + lean * 0.4, -D / 2 + 0.55, 4.9), 0.45)
        hull(f, [(x + lean * k, -D / 2 + 0.55 + y, z) for x in (a + 0.3, b_ - 0.3) for y in (-0.15, 0.15) for z, k in ((1.8, 0), (4.8, 0.4))])
    for x, h in ((-6.2, 5.0), (-3.0, 3.6), (0.4, 4.4), (3.8, 1.8), (6.6, 2.6)):
        stub((x, -D / 2 + 0.55, zt + 0.5), h, 0.3, (rr.uniform(0, 0.3), 0), 1.0, 'wegiel', int(x * 7))
    floor_boards(-6.4 + lean, -0.4, -D / 2 + 1.0, D / 2 - 1.0, zt + 0.45, zt - 1.6, 252, miss=0.25)
    for y in (-3.4, 0.6, 3.6):
        beam('wegiel', (-0.6, y, 0.3), (-0.5, y, zt - 1.7), 0.55)
    stack(3.6, 2.4, -0.3, 19.4, 1.7, 1.4, 253, broken=True)
    boxr('czern', 2.6, 4.6, 0.84, 1.2, 0.4, 2.8)
    solid(1.9, 5.3, 1.0, 3.8, -0.5, 16)
    coal((3.6, -0.4, PV), 1.5, 254, 120)


def h_rafters():
    """East of the square: the grain house. Both gables and the ridge stand, the slope to the market is a row of black
    rafters with a rag of shingles, the hoist's door open in the south gable (no hoist)."""
    W, D = 15.0, 11.0
    shell(W, D, (7.6, 7.6, 7.6, 3.4), (7.6, 14.6, 3.0, 14.6), 26, ramp='kamien', p={'s': 1.0, 'e': 1.0, 'w': 1.0, 'n': 1.6},
          jag={'s': 0.0, 'e': 0.12, 'w': 0.12, 'n': 0.8}, at={'n': 0.6},
          ops={'s': (DOOR, (-6.0, -3.6, 2.8, 5.6), (3.6, 6.0, 2.8, 5.6)), 'e': ((-1.1, 1.1, 2.8, 5.6), (-1.1, 1.1, 8.4, 11.2)),
               'w': ((-1.1, 1.1, 8.4, 11.2),)}, quo=((-1, -1, -1, -1, 7.6), (1, -1, 1, -1, 7.6)))
    lintel(-D / 2)
    boxr('wegiel', -W / 2 + 0.2, W / 2 - 0.2, -D / 2 + 0.2, -D / 2 + 0.9, 7.5, 8.0)
    boxr('wegiel', -W / 2 + 0.3, W / 2 - 0.3, -0.35, 0.35, 13.8, 14.5)
    roof_side(-W / 2 + 1.5, W / 2 - 1.5, (-0.1, 14.2), (-D / 2 + 0.5, 8.05), 8, 261, patches=((0, 2, 0.35, 1.07), (0, 1, 0.0, 0.4), (5, 7, 0.62, 1.07)))
    floor_boards(-W / 2 + 1.0, -1.2, -3.8, 3.4, 7.3, 6.6, 262)
    for y in (-3.2, 0.2, 3.0):
        boxr('wegiel', -1.7, -1.1, y - 0.3, y + 0.3, 0.3, 6.3)
    heap((3.6, 3.4, PV), 2.8, 263, 7)
    coal((2.6, -0.8, PV), 2.0, 264)


def h_plaster():
    """North-east: a plastered corner house, its corner to the square still two storeys, floors hanging in step."""
    W, D = 13.0, 10.0
    shell(W, D, (15.0, 6.0, 2.6, 6.8), (6.6, 3.0, 2.0, 5.6), 27, ramp='tynk', p=1.8, jag=0.55, at={'s': 0.66, 'w': 0.4},
          ops={'s': (DOOR, (-5.4, -3.2, 2.8, 5.6), (-5.4, -3.2, 9.0, 11.6), (3.4, 5.4, 2.8, 5.6)), 'w': ((-0.4, 1.6, 2.8, 5.6), (0.8, 2.6, 9.0, 11.6))},
          quo=((-1, -1, -1, -1, 14), (1, -1, 1, -1, 5)))
    lintel(-D / 2)
    floor_boards(-W / 2 + 1.0, -0.6, -D / 2 + 1.0, 1.4, 7.4, 5.4, 271)
    for y in (-3.4, 0.8):
        boxr('wegiel', -1.2, -0.6, y - 0.3, y + 0.3, 0.3, 5.0)
    heap((2.8, 1.8, PV), 3.0, 272, 8, ms=('tynk2', 'kamien', 'kamien2', 'osmal'))
    beam_heap((2.2, -2.4, PV), 0.3, 273, 3, 5)


def h_tower():
    """By the gate, west of the street: a narrow town tower four floors high, torn open towards the square."""
    W, D = 11.0, 9.0
    shell(W, D, (19.6, 12.4, 5.0, 9.0), (14.0, 5.6, 3.4, 11.0), 28, ramp='zimny', p=1.4, jag=0.6, at={'s': 0.62, 'e': 0.55, 'w': 0.35},
          ops={'s': (DOOR, (-4.3, -2.5, 8.4, 11.2, 0.0), (0.8, 2.6, 8.4, 11.2), (-4.2, -2.4, 14.0, 16.6)),
               'w': ((-0.4, 1.4, 2.8, 5.6), (0.2, 2.0, 8.4, 11.2))}, quo=((-1, -1, -1, -1, 19), (1, -1, 1, -1, 12)))
    lintel(-D / 2)
    boxr('zimny2', -W / 2 - 0.2, W / 2 + 0.2, -D / 2 - 0.22, -D / 2 + 0.1, 7.0, 7.5)
    floor_boards(-W / 2 + 0.9, 2.0, -D / 2 + 1.0, 0.8, 7.4, 6.2, 281)
    for y in (-2.6, 0.2):
        boxr('wegiel', 1.4, 2.0, y - 0.3, y + 0.3, 0.3, 5.9)
    floor_boards(-W / 2 + 0.9, -2.2, -D / 2 + 1.0, -0.6, 13.2, 12.8, 282, miss=0.0)
    beam('wegiel', (-2.4, -2.9, 7.2), (-2.4, -2.9, 12.6), 0.5)
    beam('wegiel', (-2.4, -1.1, 7.2), (-2.4, -1.1, 12.6), 0.5)
    heap((3.0, 2.0, PV), 2.4, 283, 6, ms=('zimny', 'zimny2', 'kamien2', 'osmal'))


def h_brick():
    """By the gate, east of the street: a brick workshop, its front's timber storey burnt to teeth, the back caved in."""
    W, D = 11.0, 9.0
    shell(W, D, (6.6, 6.6, 9.6, 3.0), (6.6, 6.6, 2.4, 3.0), 29, ramp='cegla', jag={'s': 0.0, 'e': 0.4, 'n': 0.8, 'w': 0.8}, at={'n': 0.65},
          ops={'s': (DOOR, (-4.6, -2.6, 2.8, 5.6), (2.6, 4.6, 2.8, 5.6)), 'e': ((-1.0, 1.0, 2.8, 5.6),)},
          quo=((-1, -1, -1, -1, 6.4), (1, -1, 1, -1, 6.4)))
    lintel(-D / 2, m='kamien3')
    with place((0, -D / 2 + 0.55, 6.6)):
        timber(-W / 2, W / 2, 0, 5.6, 6, 291, fill='cegla_o', keep=(0.55, 0.3, 0.75, 1.0, 1.0, 1.0), plate=(3, 4))
    with place((0, 0, 0), rz=math.pi):
        floor_boards(-W / 2 + 0.9, 0.8, -D / 2 + 1.1, D / 2 - 1.1, 6.9, 4.6, 292)
        for y in (-2.6, 2.2):
            boxr('wegiel', 0.2, 0.8, y - 0.3, y + 0.3, 0.3, 4.3)
    heap((-3.2, 1.8, PV), 2.0, 293, 5, ms=('cegla', 'cegla2', 'cegla_o', 'osmal'))
    coal((-2.4, -1.2, PV), 1.5, 294)


PLOTS = [
    (-40.0, -35.0, math.pi, h_inn, 'domy_zach'), (-40.0, -11.0, math.pi / 2, h_merchant, 'domy_zach'),
    (-42.0, 15.0, math.pi / 2, h_bakery, 'domy_zach'), (-43.0, 37.0, 0.0, h_corner, 'domy_zach2'),
    (38.0, -35.0, math.pi, h_skeleton, 'domy_wsch'), (41.0, 14.0, -math.pi / 2, h_rafters, 'domy_wsch'),
    (29.0, 33.0, -0.65, h_plaster, 'domy_wsch2'), (-17.0, -37.0, math.pi / 2, h_tower, 'domy_zach2'),
    (18.0, -36.0, -math.pi / 2, h_brick, 'domy_wsch2'),
]


def houses2():
    global G
    for x, y, rz, f, g in PLOTS:
        G = g
        with place((x, y, 0), rz=rz):
            f()


# ---------------------------------------------------------------- town hall and belfry
def tower_sides(x0, x1, y0, y1, za, hs, seed, ops=None, burn=0.1, ramp='kamien', jag=0.0, stones=5, char=2.6, rec=True, sides='senw'):
    """The four faces of a solid tower: hs = the top (number or (sw, se, ne, nw))."""
    ops = ops or {}
    c = (hs,) * 4 if isinstance(hs, (int, float)) else hs
    w, d = (x1 - x0) / 2, (y1 - y0) / 2
    for k, (key, p, rz, L, off, a, b_) in enumerate((
            ('s', (0, -1), 0.0, w, d, c[0], c[1]), ('e', (1, 0), math.pi / 2, d, w, c[1], c[2]),
            ('n', (0, 1), math.pi, w, d, c[2], c[3]), ('w', (-1, 0), -math.pi / 2, d, w, c[3], c[0]))):
        if key not in sides:
            continue
        with place(((x0 + x1) / 2 + p[0] * off, (y0 + y1) / 2 + p[1] * off, 0), rz=rz):
            with place((0, 0.5, 0)):
                wall(-L, L, prof(a, (a + b_) / 2, b_, -L, L, p=1.0), 1.0, ops.get(key, ()), ramp, seed * 10 + k, z0=za, back=False, jag=jag,
                     burn=burn, stones=stones, step=2.5, course=1.6, ends=False, rec=False, char=char)
    if rec:
        solid(x0, x1, y0, y1, -0.5, 16)


def ledge(m, x0, x1, y0, y1, z, out=0.4, h=0.7):
    boxr(m, x0 - out, x1 + out, y0 - out, y1 + out, z, z + h)


def town_hall2():
    global G
    G = 'ratusz'
    cx, cy = 0.0, 38.0
    W, D, t = 30.0, 13.0, 1.4
    d = D / 2 - t
    with place((cx, cy, 0)):
        boxr('popiol2', -W / 2 + t, W / 2 - t, -D / 2 + t, D / 2 - t, -0.2, 0.6)
        with place((0, -D / 2 + t / 2, 0)):
            arches = tuple((c - 2.4, c + 2.4, -0.3, 5.6, 2.2) for c in (-9.6, -3.2, 3.2, 9.6))
            wins = tuple((c - 1.2, c + 1.2, 10.4, 13.2, 1.0) for c in (-9.6, -3.2, 3.2, 9.6))

            def top(u):     # broken low on the west, a gable's shoulder left on the east
                if u < -11:
                    return 9.4 + (u + 15) * 0.2
                return 11.6 + (u + 11) * 0.36 if u < 5 else 17.4 if u < 7 else 16.4 if u < 12 else 14.6
            wall(-W / 2, W / 2, top, t, arches + wins, 'kamien', 301, jag=0.6, stones=8, burn=0.08, plume=3.6)
            boxr('kamien3', -W / 2 - 0.2, W / 2 + 0.2, -t / 2 - 0.3, -t / 2 + 0.1, 8.6, 9.2)
            for c in (-9.6, -3.2, 3.2, 9.6):    # arch stones
                for k in range(7):
                    a0, a1 = math.pi * k / 7 + 0.02, math.pi * (k + 1) / 7 - 0.02
                    pts = [(c + r * math.cos(a), y, 5.6 + (r - 0.2) * math.sin(a)) for a in (a0, a1) for r in (2.4, 3.15) for y in (-t / 2 - 0.16, -t / 2 + 0.1)]
                    hull('kamien3' if k != 3 else 'zimny2', pts)
            for x in (-6.4, 0.0, 6.4):      # the piers' feet
                boxr('kamien2', x - 1.05, x + 1.05, -t / 2 - 0.3, t / 2 + 0.3, -0.3, 1.1)
        with place((0, D / 2 - t / 2, 0), rz=math.pi):
            wall(-W / 2, W / 2, prof(13.6, 6.0, 5.0, -W / 2, W / 2, 0.6), t, ((-12, -9.6, 4.2, 7.0), (8.0, 10.4, 4.2, 7.0)), 'kamien', 302, jag=0.8)
        with place((-W / 2 + t / 2, 0, 0), rz=-math.pi / 2):
            wall(-d, d, prof(5.0, 6.0, 9.4, -d, d), t, ((-1.3, 1.3, 2.8, 5.6),), 'kamien', 303, jag=0.6)
        with place((W / 2 - t / 2, 0, 0), rz=math.pi / 2):      # the east gable, whole
            wall(-d, d, lambda u: 14.6 + (d - abs(u)) * 0.95, t, ((-1.3, 1.3, 2.8, 5.6), (-1.2, 1.2, 10.4, 13.2, 1.0)), 'kamien', 304, jag=0.12)
        quoins(W / 2, -D / 2, 1, -1, 14.4, 1.2)
        quoins(-W / 2, -D / 2, -1, -1, 9, 1.2)
        boxr('kamien2', -W / 2 + 0.6, W / 2 - 0.6, -D / 2 - 1.7, -D / 2 + 0.2, -0.3, 0.6)
        # the great hall's charred trusses: three rafters from the front wall's shoulder to the belfry
        for k, x in enumerate((6.8, 9.4, 12.0)):
            beam('wegiel', (x, -D / 2 + 0.8, 15.4), (x, D / 2 - 0.6, 12.6), 0.6)
        heap((-10.0, 0.4, 0.55), 3.2, 305, 9)
        beam_heap((9.0, 0.6, 0.6), 0.3, 306, 4, 6.5)
        coal((6.0, 0.5, 0.6), 1.7, 307, 130)

        # the belfry: 10 x 10 behind the hall, two string courses, the clock stopped at the fire, the open bell stage
        # (its bell lies on the square), a corner of it gone, and the burnt spire
        bx, by, h = 0.0, D / 2 - 1.0, 5.0
        x0, x1, y0, y1 = bx - h, bx + h, by - h, by + h
        hull('kamien2', [(bx + sx * (h + e), by + sy * (h + e), z) for sx in (-1, 1) for sy in (-1, 1) for e, z in ((1.0, -0.3), (0.0, 3.2))])
        tower_sides(x0, x1, y0, y1, 0.8, 25.0, 31, stones=7, burn=0.06, char=5.0,
                    ops={'s': ((-1.0, 1.0, 14.4, 17.6, 0.9),), 'e': ((-0.7, 0.7, 9.6, 12.8),), 'w': ((-0.7, 0.7, 12.8, 16.0),),
                         'n': ((-0.7, 0.7, 9.6, 12.8), (-0.7, 0.7, 17.6, 20.8))})
        boxr('czern', x0 + 1.1, x1 - 1.1, y0 + 1.1, y1 - 1.1, 9.0, 24.6)       # the dark behind the openings
        for sx in (-1, 1):
            for sy in (-1,):
                quoins(bx + sx * h, by + sy * h, sx, sy, 24.0, 3.4, step=4.0, w=1.8)
        ledge('kamien3', x0, x1, y0, y1, 13.0, 0.35, 0.6)
        ledge('kamien2', x0, x1, y0, y1, 24.4, 0.3, 0.5)
        ledge('kamien3', x0, x1, y0, y1, 24.9, 0.75, 0.7)
        for k in range(5):          # corbels under the bell stage
            for rz in (0, math.pi / 2, math.pi, -math.pi / 2):
                with place((bx, by, 0), rz=rz):
                    boxr('kamien2', -4.4 + k * 2.2 - 0.35, -4.4 + k * 2.2 + 0.35, -h - 0.65, -h + 0.1, 23.6, 24.5)
        with place((bx, y0 - 0.02, 20.9), rx=math.pi / 2):      # the clock
            cyl('braz', (0, 0, 0), 2.35, 0.35, 12)
            cyl('sadza', (0, 0, 0.1), 1.95, 0.36, 12)
            for a, l in ((math.pi / 2 + 0.75, 1.0), (math.pi / 2 - 0.35, 1.6)):
                beam('braz2', (0, 0, 0.52), (l * math.cos(a), l * math.sin(a), 0.52), 0.1, 0.26)
        zb = 25.6
        for k, rz in enumerate((0, math.pi / 2, math.pi, -math.pi / 2)):
            with place((bx, by, zb), rz=rz):
                with place((0, -h + 0.75 + 0.05, 0)):
                    top = (8.6, prof(8.6, 5.0, 3.0, -h, h, 0.5, 1.0), prof(3.0, 4.6, 8.6, -h, h, 0.45, 1.0), 8.6)[k]
                    wall(-h + 0.1, h - 0.1 - 1.4, top, 1.4, ((-2.1, 2.1, 0.8, 4.8, 2.0),), 'kamien', 320 + k, z0=0.0, jag=0.1 if k in (0, 3) else 0.5,
                         burn=0.34, rec=False, step=1.5)
                    if k == 0 or k == 3:
                        boxr('kamien2', -h - 0.15, h + 0.15, -1.0, 0.9, 8.6, 9.3)
        boxr('popiol2', x0 + 1, x1 - 1, y0 + 1, y1 - 1, zb - 0.1, zb + 0.3)
        # the spire: hips from the three standing corners to the leaning broken top, two courses of boards on it
        ap = Vector((bx - 0.9, by - 0.5, zb + 20.0))
        base = {k: Vector((bx + sx * 4.5, by + sy * 4.5, zb + 9.2)) for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)))}
        for k, f in ((0, 0.98), (1, 0.93), (3, 1.0)):
            beam('wegiel', base[k], base[k] + (ap - base[k]) * f, 0.75)
        for (a, b_), rows, m in (((0, 1), (0.02, 0.2, 0.36, 0.5), 0), ((3, 0), (0.02, 0.2, 0.36, 0.52, 0.66), 1)):
            pa, pb = base[a], base[b_]
            n = (pb - pa).cross(ap - pa).normalized()
            if n.dot((pa + pb) / 2 - Vector((bx, by, zb + 9.2))) < 0:
                n = -n
            rr = random.Random(330 + m)
            for q, f in enumerate(rows):
                g = f + 0.2
                l, r_ = rr.uniform(0.0, 0.22) * (q > 0), 1 - rr.uniform(0.0, 0.4) * (q > 0)
                pts = []
                for ff, up in ((f, 0.55), (g, 0.42)):
                    A, B_ = pa + (ap - pa) * ff, pb + (ap - pb) * ff
                    for u in (l, r_):
                        c = A + (B_ - A) * u
                        pts += [c + n * up, c + n * (up + 0.22)]
                hull('gont' if q % 2 else 'gont2', pts)
        for f in (0.3, 0.6):        # the frame's ties between the hips that stand
            for a, b_ in ((0, 1), (3, 0)):
                beam('wegiel2', base[a] + (ap - base[a]) * f, base[b_] + (ap - base[b_]) * f, 0.4)
        # the north-east corner's stones lie at the foot, inside the wall
        heap((bx + 7.6, by + 1.8, GR), 2.4, 340, 7)


# ---------------------------------------------------------------- the gate
def gate2():
    global G
    G = 'brama'
    # the west tower: whole to its battlements, under the burnt frame of its roof
    x0, x1, y0, y1 = -14.5, -5.0, -55.0, -45.5
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    hull('kamien2', [(x, y, z) for x, e in ((x0, -1), (x1, 0.35)) for y, f in ((y0, -1), (y1, 1)) for x, y, z in ((x + e, y + f, -0.4), (x, y, 3.0))])
    tower_sides(x0, x1, y0, y1, 0.8, 20.5, 41, burn=0.08, stones=8, char=4.5,
                ops={'s': ((-2.9, -2.3, 5.6, 8.8), (2.1, 2.7, 5.6, 8.8), (-2.9, -2.3, 13.0, 16.2), (2.1, 2.7, 13.0, 16.2)),
                     'e': ((-2.4, -1.8, 13.0, 16.2),), 'n': ((-1.7, 1.7, 0.8, 5.6),), 'w': ((-0.3, 0.3, 13.0, 16.2),)})
    boxr('czern', x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.9, 0.4, 20.0)
    for qx, sx in ((x0, -1), (x1, 1)):
        for qy, sy in ((y0, -1), (y1, 1)) if sx > 0 else ((y0, -1),):
            quoins(qx, qy, sx, sy, 19.6, 3.2, step=4.0, w=1.8)
    ledge('kamien3', x0, x1, y0, y1, 10.6, 0.3, 0.6)
    for k in range(5):
        for rz in (0, math.pi / 2, math.pi, -math.pi / 2):
            with place((mx, my, 0), rz=rz):
                boxr('kamien2', -4.1 + k * 2.05 - 0.4, -4.1 + k * 2.05 + 0.4, -4.75 - 0.8, -4.7, 19.4, 20.6)
    ledge('kamien2', x0, x1, y0, y1, 20.5, 0.9, 1.0)
    for rz, gone in ((0, (3,)), (math.pi / 2, ()), (math.pi, (1, 2)), (-math.pi / 2, (0,))):
        with place((mx, my, 21.5), rz=rz):
            for k in range(4):
                if k in gone:
                    continue
                u = -4.85 + k * 3.0
                boxr('kamien' if k % 2 else 'osmal', u - 0.8, u + 0.8 if k < 3 else u + 0.0, -5.65, -4.75, 0, 2.2)
            boxr('kamien2', -5.65, 5.65 - 0.9, -5.65, -4.75, 0, 0.7)
    # its roof: two king posts, the ridge, whole rafters on the west slope with boards left, bare plates
    for y in (y0 + 1.2, y1 - 1.2):
        boxr('wegiel', mx - 0.35, mx + 0.35, y - 0.35, y + 0.35, 21.4, 29.6)
    beam('wegiel', (mx, y0 + 0.2, 29.8), (mx, y1 - 0.2, 29.8), 0.7)
    boxr('wegiel', x0 + 0.1, x0 + 0.8, y0 + 0.3, y1 - 0.3, 21.5, 22.3)
    with place((mx, my, 0), rz=-math.pi / 2):
        roof_side(-3.9, 3.9, (0.0, 29.9), (-4.4, 22.4), 5, 412, patches=((0, 2, 0.3, 1.05), (1, 3, 0.62, 1.0)))
    # the town's banner, scorched and torn, on its rod between the slits
    beam('wegiel', (mx - 1.9, y0 - 0.45, 18.6), (mx + 1.9, y0 - 0.45, 18.6), 0.28)
    for sx in (-1.4, 1.4):
        boxr('metal', mx + sx - 0.12, mx + sx + 0.12, y0 - 0.5, y0 + 0.1, 18.5, 18.75)
    for k, (zl, m) in enumerate(((12.4, 'plotno2'), (11.0, 'plotno2'), (13.0, 'plotno2'), (14.4, 'osmal'))):
        x = mx - 1.6 + k * 0.8
        hull(m, [(xx, y0 - 0.5 + dy, z) for xx, zz in ((x, zl), (x + 0.8, zl + (0.9 if k % 2 else -0.5))) for z in (18.6, zz) for dy in (0, 0.08)])
    boxr('osmal', mx - 1.6, mx + 1.6, y0 - 0.54, y0 - 0.4, 16.2, 16.8)
    # the east tower: a hollow broken shell, tall where it carries the arch, open to the east
    with place((9.75, my, 0)):
        shell(9.5, 9.5, (18.2, 9.0, 3.6, 14.8), (13.0, 4.6, 5.0, 17.0), 42, t=1.9, jag=0.55, p=1.4, at={'s': 0.6, 'w': 0.6}, burn=0.14,
              ops={'s': ((0.2, 0.8, 5.6, 8.4),)}, door=False, floor=None, quo=((-1, -1, -1, -1, 17), (1, -1, 1, -1, 8)), plh=1.8)
        boxr('popiol2', -3, 3, -3, 3, 0, 2.6)
        heap((0.6, 0.6, 2.5), 2.6, 421, 6)
    heap((19.5, -51.4, GR), 5.4, 13, 14, h=0.42)
    heap((13.5, -58.4, -3.4), 4.0, 15, 8)
    heap((12.6, -43.0, GR), 2.4, 14, 6)
    # the arch between the towers, whole; over it the broken wall walk
    R0, sp = 5.0, 9.6
    nseg = 9
    for k in range(nseg):
        a0, a1 = math.pi * k / nseg, math.pi * (k + 1) / nseg
        p = [(R0 * math.cos(a), sp + R0 * math.sin(a)) for a in (a0, a1)]
        q = [((R0 + 1.5) * math.cos(a), sp + (R0 + 1.5) * math.sin(a)) for a in (a0 + 0.015, a1 - 0.015)]
        for y in (-54.75, -46.0):
            hull(('kamien3', 'kamien', 'kamien2')[(k * 5) % 3] if k != nseg // 2 else 'zimny2',
                 [(x, yy, z) for x, z in p + q for yy in (y - 0.25, y + 0.55)])
        xa, xb = max(-5.0, min(p[0][0], p[1][0])), min(5.0, max(p[0][0], p[1][0]))
        zt = (18.6, 17.9, 18.4, 17.0, 16.5, 17.4, 18.6, 18.6, 18.6)[k]
        soot = 'osmal' if k in (3, 4, 5) else 'kamien2'
        # the barrel: its soffit, the wall over it on both faces, the walk
        hull('sadza' if k in (3, 4, 5) else 'osmal', [(x, y, z) for x, z in p for y in (-54.2, -45.8) for z in (z, max(p[0][1], p[1][1]) + 0.6)])
        for y in (-54.3, -46.5):
            hull(('kamien', 'kamien2', 'osmal')[(k * 2 + (y > -50)) % 3] if zt > 17 else 'osmal',
                 [(x, yy, z) for x, zz in ((xa, min(p[0][1], p[1][1])), (xb, min(p[0][1], p[1][1]))) for yy in (y, y + 0.8) for z in (zz + 0.3, zt)])
        boxr(soot, xa, xb, -53.5, -46.5, max(p[0][1], p[1][1]) + 0.5, 16.4)
    boxr('kamien', -5.05, -4.4, -54.6, -46.0, -0.3, sp)       # the jambs
    boxr('kamien', 4.4, 5.05, -54.6, -46.0, -0.3, sp)
    for x0_, x1_, k in ((-4.6, -3.2, 0), (-1.8, -0.6, 1), (3.4, 4.8, 2)):       # what is left of its merlons
        boxr('kamien' if k else 'osmal', x0_, x1_, -54.3, -53.5, 16.4, (20.4, 18.6, 20.4)[k])
    # the burnt leaf of the gate lies flat in the passage's west side, planks only
    with place((-1.9, -42.6, PV), rz=0.25):
        for k in range(6):
            L = 7.0 - (0.0, 0.8, 2.2, 0.4, 3.0, 1.2)[k]
            boxr('wegiel' if k % 2 else 'drewno', -2.7 + k * 0.9, -1.88 + k * 0.9, -3.5, -3.5 + L, -0.1, 0.3)


# ---------------------------------------------------------------- walls, corner towers
def town_wall(a, b_, seed, gaps=(), low=()):
    """A run of the town wall from a to b, broken down to rubble at `gaps`, half down at `low` (parts 0..1)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    ang = math.atan2(d.y, d.x)
    c = (a + b_) / 2
    if Vector((math.sin(ang), -math.cos(ang))).dot(c) < 0:
        ang += math.pi
        gaps = [(1 - q, 1 - p) for p, q in gaps]
        low = [(1 - q, 1 - p) for p, q in low]
    rr = random.Random(seed)

    def hf(u):
        k = (u + L / 2) / L
        h = 8.8
        for p, q in low:
            e = min(abs(k - p), abs(k - q)) * L
            if p < k < q:
                h = min(h, 4.2 + max(0.0, 2.5 - e) * 1.2)
        for p, q in gaps:
            if p <= k <= q:
                return 0.0
            e = min(abs(k - p), abs(k - q)) * L
            h = min(h, 1.8 + e * 1.35)
        return h
    with place((c.x, c.y, 0), rz=ang):
        wall(-L / 2, L / 2, hf, 2.6, (), 'kamien', seed, step=3.6, course=2.2, jag=0.35, burn=0.12, char=2.0)
        n = int(L / 4.4)
        for k in range(n):
            u0, u1 = -L / 2 + L * k / n, -L / 2 + L * (k + 1) / n
            hh = min(hf(u0 + 0.2), hf((u0 + u1) / 2), hf(u1 - 0.2))
            if min(hf(u0), hf(u1)) > 1.0:
                hull('kamien2', [(x, y, z) for x in (u0, u1) for y, z in ((-2.1, -0.3), (-1.3, 1.7), (1.3, 1.7), (1.6, -0.3))])
            if hh > 8.5:
                boxr('kamien2', u0, u1, -1.55, -0.65, 8.0, 9.5)
                if rr.random() > 0.2:
                    boxr(('kamien', 'kamien3', 'osmal')[rr.randrange(3)], u0 + 0.5, u0 + 2.6, -1.55, -0.65, 9.5, 11.2)
        for p, q in gaps:
            u = -L / 2 + L * (p + q) / 2
            heap((u, 0, GR), max(3.0, (q - p) * L * 0.55), seed + int(p * 100), 11, h=0.3)


def ring_tower(c, r, hf, seed, merl=False, roof=False):
    rr = random.Random(seed)
    x, y = c
    n, ri = 12, r - 1.6
    P = lambda rad, k, z: (x + rad * math.cos(2 * math.pi * k / n), y + rad * math.sin(2 * math.pi * k / n), z)
    hs = [max(0.0, hf(k)) + rr.uniform(-0.5, 0.3) * (not merl) for k in range(n)]
    for k in range(n):
        h = hs[k]
        z = -0.3
        while z < h - 0.05:
            zz = h if h - z < 3.0 else z + 2.2
            zc = (z + zz) / 2
            m = tone('kamien', 0.1 + max(0.0, 1 - (h - zc) / 4.0) * 0.8, rr)
            face(m, [P(r, k, z), P(r, k + 1, z), P(r, k + 1, zz), P(r, k, zz)])
            z = zz
        face('osmal', [P(ri, k + 1, -0.3), P(ri, k, -0.3), P(ri, k, h), P(ri, k + 1, h)])
        face('sadza' if k % 2 else 'osmal', [P(r, k, h), P(r, k + 1, h), P(ri, k + 1, h), P(ri, k, h)])
        for kk, j in ((k, k - 1), (k + 1, (k + 1) % n)):
            if hs[j] < h - 0.05:
                p = [P(ri, kk, hs[j]), P(r, kk, hs[j]), P(r, kk, h), P(ri, kk, h)]
                face('kamien2', p if kk == k else p[::-1])
        if merl and k % 2 == 0:
            hull('kamien3' if k % 4 else 'osmal', [P(rad, k + e, zz) for e in (0.05, 0.95) for rad in (r - 0.9, r + 0.12) for zz in (h, h + 1.9)])
    cyl('kamien2', (x, y, -0.4), r + 0.8, 2.2, 12, r - 0.02)
    cyl('popiol2', (x, y, 0), ri + 0.05, 0.6, 12)
    if roof:
        h = hs[0]
        ap = Vector((x + 0.5, y, h + 9.0))
        for k in range(6):
            a = Vector(P(r - 0.8, k * 2 + 1.5, h - 0.1))
            beam('wegiel' if k % 2 else 'belki', a, a + (ap - a) * (1.0, 0.97, 1.0, 0.98, 1.0, 0.96)[k], 0.55)
        for k in (6, 7, 8, 9):
            a, b_ = Vector(P(r - 0.5, k + 0.5, h + 0.2)), Vector(P(r - 0.5, k + 1.5, h + 0.2))
            f = rr.uniform(0.35, 0.7)
            q = [a, b_, b_ + (ap - b_) * f, a + (ap - a) * (f + 0.1)]
            hull('gont' if k % 2 else 'gont2', [p + Vector((0, 0, dz)) for p in q for dz in (0.35, 0.65)])
    solid_cyl = (c, r)
    return solid_cyl


def walls2():
    global G
    G = 'mury'
    SW, SE, NE, NW = (-57.0, -50.0), (57.0, -50.0), (55.0, 52.0), (-57.0, 50.0)
    town_wall((-14.5, -50.0), (SW[0] + 4.5, -50.0), 101, low=((0.55, 0.75),))
    town_wall((14.5, -50.0), (SE[0] - 4.5, -50.0), 102, gaps=((0.25, 0.42),))
    town_wall((SW[0], SW[1] + 4.5), (NW[0], NW[1] - 4.5), 103, gaps=((0.47, 0.6),), low=((0.6, 0.72),))
    G = 'mury2'
    town_wall((NW[0] + 4.5, NW[1]), (NE[0] - 3.5, NE[1]), 104, gaps=((0.24, 0.33),), low=((0.62, 0.8),))
    town_wall((SE[0], SE[1] + 4.5), (NE[0], NE[1] - 4.5), 105, gaps=((0.68, 0.8),), low=((0.25, 0.4),))
    G = 'baszty'
    ring_tower(SW, 5.2, lambda k: 14.0, 111, merl=True, roof=True)
    ring_tower(SE, 5.2, lambda k: 4.5 + 8.5 * max(0.0, math.cos((k - 7) * 0.5236)), 112)
    ring_tower(NW, 5.2, lambda k: 4.0 + 13.0 * max(0.0, math.cos((k - 3.5) * 0.4)) ** 1.4, 113)
    ring_tower(NE, 5.2, lambda k: 2.0 + 5.5 * max(0.0, math.cos((k - 1.5) * 0.5236)), 114)
    heap((NE[0] - 4, NE[1] - 6, GR), 4.0, 115, 9)
    G = 'zgliszcza'
    # ash against the walls' feet: (x, y, half length, depth, height, turn: its back to the wall)
    for k, (x, y, L, W, h, rz) in enumerate((
            (-55.6, -36, 7, 4.0, 2.0, -math.pi / 2), (-55.6, 26, 8, 4.0, 2.2, -math.pi / 2), (-58.2, -22, 11, 6.0, 3.0, math.pi / 2),
            (-26, 48.8, 8, 3.6, 1.8, 0.0), (24, 50.2, 9, 4.0, 2.2, 0.0), (8, 52.8, 13, 6.5, 3.4, math.pi),
            (54.2, 34, 7, 3.6, 2.0, math.pi / 2), (57.6, -14, 11, 6.0, 3.0, -math.pi / 2), (35, -48.8, 6, 3.4, 1.6, math.pi),
            (-36, -48.8, 7, 3.4, 1.8, math.pi), (55.4, -30, 6, 3.4, 1.7, math.pi / 2), (-58.2, 36, 9, 5.0, 2.6, math.pi / 2))):
        bank((x, y, 0), L, W, h, rz, 500 + k, ('popiol', 'popiol3', 'popiol2')[k % 3])


# ---------------------------------------------------------------- moat, bridge, paving
def moat2():
    global G
    G = 'fosa'
    moat_bridge()
    cx, cy, L = MOAT
    # an apron of trodden stone over the terrain's ragged edge, its outer rim under the ground
    lip = stadium_loop(cx, cy, L, MOAT_R - 0.02, 0.27)
    rim = stadium_loop(cx, cy, L, MOAT_R + 3.0, 0.27)
    low = stadium_loop(cx, cy, L, MOAT_R + 3.9, -0.7)
    strip('popiol2', rim, lip, mats=lambda i: ('bruk', 'popiol2', 'bruk2', 'popiol2', 'kamien2')[(i * i + 3 * i) % 5])
    strip('popiol2', low, rim, mats=lambda i: 'popiol2')
    # the bridge's foot: two worn slabs under the road's end and its newels
    boxr('kamien2', -5.0, 5.0, -67.6, -64.8, -0.8, 0.36)
    for sx in (-1, 1):
        boxr('kamien', sx * 4.7 - 0.9, sx * 4.7 + 0.9, -66.6, -64.8, -0.6, 3.0 if sx < 0 else 1.9)
        if sx < 0:
            hull('kamien3', [(sx * 4.7 + a, -65.7 + b_, z) for a in (-1.1, 1.1) for b_ in (-1.1, 1.1) for z in (3.0, 3.4)] + [(sx * 4.7, -65.7, 4.2)])


def paving2():
    global G
    G = 'bruk'
    cx, cy, r = SQ
    n = 40
    rings = [7.0, 10.2, 13.4, 16.6, 19.8, r]
    rr = random.Random(40)
    sc = [(-16.0, 4.0, 7.0), (14.0, 11.0, 6.0), (6.0, -15.0, 6.0), (-6.0, 16.0, 6.0)]     # where the fire lay
    prev = circle_loop(cx, cy, rings[0], PV, n)
    for k, rad in enumerate(rings[1:]):
        cur = circle_loop(cx, cy, rad, PV, n)

        def pick(i, k=k, rad=rad):
            a = 2 * math.pi * (i + 0.5) / n
            x, y = (rad - 1.6) * math.cos(a), (rad - 1.6) * math.sin(a)
            s = max(max(0.0, 1 - math.hypot(x - q[0], y - q[1]) / q[2]) for q in sc)
            if s + rr.uniform(-0.1, 0.1) > 0.45:
                return 'osmal'
            if s > 0.12:
                return 'kraweznik'
            return ('bruk', 'bruk', 'bruk2', 'kamien2', 'popiol2')[rr.randrange(5)]
        strip('bruk', cur, prev, mats=pick)
        prev = cur
    a, b_ = circle_loop(cx, cy, r, PV + 0.2, n), circle_loop(cx, cy, r + 1.2, PV + 0.2, n)
    strip('kraweznik', b_, a, mats=lambda i: 'kraweznik' if i % 7 else 'osmal')
    strip('kraweznik', a, circle_loop(cx, cy, r, PV - 0.05, n))
    strip('kraweznik', circle_loop(cx, cy, r + 1.25, -0.3, n), b_)
    # the street from the bridge through the gate to the square: rows of slabs over a dark bed
    boxr('kraweznik', -4.4, 4.4, -51.3, -45.6, -0.3, PV - 0.06)
    boxr('kraweznik', -7.0, 7.0, -45.9, -r + 0.6, -0.3, PV - 0.08)
    rr = random.Random(41)
    y = -51.2
    while y < -r + 0.4:
        l = rr.uniform(1.9, 2.5)
        w0 = 4.3 if y < -46 else 6.6
        x = -w0
        while x < w0 - 0.2:
            x1 = min(w0, x + rr.uniform(2.0, 3.4))
            if w0 - x1 < 0.8:
                x1 = w0
            if rr.random() > 0.1:
                m = 'osmal' if math.hypot((x + x1) / 2 + 3, y + 37) < rr.uniform(2.5, 5) else ('bruk', 'bruk2', 'bruk', 'kamien2')[rr.randrange(4)]
                boxr(m, x + 0.06, x1 - 0.06, y + 0.06, y + l - 0.06, 0.1, PV + rr.uniform(0.0, 0.06))
            x = x1
        y += l
    for sx in (-1, 1):
        for a, b_ in ((-45.4, -38.0), (-37.6, -31.0), (-30.4, -23.4)):
            boxr('kraweznik', sx * 7.0 - 0.45, sx * 7.0 + 0.45, a, b_, -0.3, PV + 0.2)
    for k, (x, y, q) in enumerate(((-3, -38, 6), (4, -29, 5), (-14, -6, 7), (12, 10, 7), (-8, 15, 6), (17, -11, 5), (2, -16, 5), (-20, 6, 4))):
        ember_crack(x, y, q, 600 + k, z=PV + 0.04)
    for (x, y) in ((-3, -38), (12, 10), (-14, -6)):
        light((x, y, 1.2), 90)


# ---------------------------------------------------------------- market
def bell2(c, rz):
    """The great bell where it fell: whole enough to know it, on its side, a wedge cracked out, half sunk in the
    bronze that ran from its lip."""
    prof_ = [(3.5, 0.0), (3.0, 0.7), (2.2, 2.0), (1.85, 3.4), (1.7, 4.6), (1.2, 5.3), (0.5, 5.6)]
    n = 14
    M = mtx((c[0], c[1], c[2] + 2.55), (0, 0, rz)) @ mtx((0, 0, 0), (0, math.radians(97), 0))
    gone = {(2, 0), (2, 1), (2, 2), (3, 0), (3, 1), (1, 0)}

    def P(k, r, z, f=1.0):
        a = 2 * math.pi * k / n
        return M @ Vector((r * f * math.cos(a), r * f * math.sin(a), z))
    for k in range(n):
        for j in range(len(prof_) - 1):
            if ((k + 5) % n, j) in gone:
                continue
            (r0, z0), (r1, z1) = prof_[j], prof_[j + 1]
            m = 'braz2' if j in (0, 4) else 'osmal' if k in (9, 10) else 'patyna' if k == 6 else 'braz'
            face(m, [P(k, r0, z0), P(k + 1, r0, z0), P(k + 1, r1, z1), P(k, r1, z1)])
            if j < 5:
                face('osmal', [P(k + 1, r0, z0, 0.86), P(k, r0, z0, 0.86), P(k, r1, z1, 0.86), P(k + 1, r1, z1, 0.86)])
            if j == 0:
                face('braz2', [P(k + 1, r0, z0), P(k, r0, z0), P(k, r0, z0, 0.86), P(k + 1, r0, z0, 0.86)])
    hull('braz', [M @ Vector((x, y, z)) for x in (-0.55, 0.55) for y in (-0.55, 0.55) for z in (5.4, 5.7)])
    hull('braz2', [M @ Vector((x, y, z)) for x in (-0.9, 0.9) for y in (-0.3, 0.3) for z in (5.7, 6.7)])
    rr = random.Random(61)
    for k, (dx, dy, s) in enumerate(((-1.6, 0.6, 3.0), (2.0, 1.8, 2.2), (-3.4, -1.8, 1.6))):
        pts = []
        for i in range(10):
            a = 2 * math.pi * i / 10
            d = s * rr.uniform(0.7, 1.1)
            for f, z in ((1.0, PV - 0.1), (0.8, PV + 0.2 + 0.03 * k)):
                pts.append((c[0] + dx + d * f * math.cos(a), c[1] + dy + d * f * 0.75 * math.sin(a), z))
        hull('braz2' if k % 2 else 'braz', pts)


def market2():
    global G
    G = 'rynek'
    with place((0, 0, PV - 0.16)):
        fountain()
    G = 'rynek'
    bell2((-12.0, 6.0, PV), 0.9)
    stall_overturned((13.5, -10.0, PV), 0.6, 71)
    stall_standing((-14.5, -11.5, PV), -0.7, 72)
    stall_collapsed((15.0, 9.0, PV), 2.2, 73)
    cart_overturned((8.5, 17.0, PV), 0.3, 74)
    with place((8.5, 17.0, PV), rz=0.3):
        beam('belki', (0, 0.1, 2.2), (0, 1.0, 2.2), 0.4)
    stall_overturned((-17.0, 14.5, PV), 2.5, 75, 'plotno2')
    heap((-19.2, 17.9, GR), 1.7, 78, 4)
    for (x, y, s, r_) in ((-17.6, -8.4, 1.5, 0.3), (-19.2, -10.0, 1.3, 1.1), (18.8, -7.4, 1.4, 0.7), (11.0, 20.0, 1.5, 0.2), (-13.6, 18.4, 1.3, 2.0)):
        crate((x, y, PV + s / 2), s, r_)
    for k, (x, y) in enumerate(((-12.0, -15.0), (18.6, 5.2), (6.0, 20.0))):
        sack((x, y, PV - 0.05), 0.85, (1.4, 0, k * 1.1), 80 + k)
    wx, wy = 21.0, -17.0
    cyl('kamien', (wx, wy, -0.2), 2.4, 1.9, 10, 2.3)
    cyl('czern', (wx, wy, 1.62), 1.7, 0.12, 10)
    for k in range(10):
        if k == 3:
            continue
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10 - 0.05
        hull('kamien3' if k % 3 else 'osmal', [(wx + r * math.cos(a), wy + r * math.sin(a), z) for a in (a0, a1) for r in (1.75, 2.6) for z in (1.65, 2.05)])
    for sx in (-1, 1):
        stub((wx + sx * 2.1, wy, 2.0), 2.4 + (1.2 if sx > 0 else 0), 0.28, (0, 0), 0.8, 'wegiel', 7 + sx)


def chimneys2():
    global G
    G = 'komin'
    # the house that is only its chimney: 26 studs of stone and brick over broken footings
    with place((41.0, -12.0, 0), rz=-math.pi / 2):
        W, D = 14.0, 11.0
        shell(W, D, (1.1, 1.3, 6.4, 4.2), (0.9, 3.0, 2.4, 1.6), 43, jag=0.7, p=1.3, ramp='kamien', stones=0, sills=False, plh=0.7)
        bx, by = 0.0, 4.4
        with place((bx, by - 0.2, 0)):
            tower_sides(-3.4, 3.4, -1.6, 1.6, -0.3, 8.0, 44, ops={'s': ((-1.7, 1.7, -0.3, 3.0),)}, stones=3, burn=0.2)
            boxr('czern', -1.8, 1.8, -0.9, 0.0, -0.2, 3.2)
            boxr('kamien3', -2.4, 2.4, -1.95, -1.3, 3.0, 3.6)
            hull('osmal', [(sx * 3.4, sy * 1.6, 8.0) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.75, sy * 1.35, 10.6) for sx in (-1, 1) for sy in (-1, 1)])
        stack(bx, by - 0.2, 10.4, 15.4, 1.7, 1.3, 441, broken=True)
        ember_heap((bx, by - 1.4, 0.35), 1.4, 92, 5)
        light((bx, by - 2.6, 1.8), 170)
        beam_heap((-2.6, -1.0, PV), 0.4, 93, 4, 6.0)
        heap((4.0, 1.0, PV), 2.2, 94, 6)
    # and the next in the row
    with place((47.0, 34.0, 0)):
        tower_sides(-2.4, 2.4, -1.6, 1.6, -0.3, 6.2, 45, ops={'s': ((-1.2, 1.2, -0.3, 2.6),)}, stones=2, burn=0.2)
        boxr('czern', -1.3, 1.3, -0.9, 0.0, -0.2, 2.8)
        hull('osmal', [(sx * 2.4, sy * 1.6, 6.2) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.45, sy * 1.15, 8.0) for sx in (-1, 1) for sy in (-1, 1)])
        stack(0, 0, 7.9, 9.6, 1.4, 1.1, 451, broken=True)
        ember_heap((0, -1.0, 0.3), 1.0, 95, 3)
        with place((4.6, 0, 0)):
            wall(-2.2, 3.4, prof(5.4, 3.0, 1.4, -2.2, 3.4), 1.1, (), 'kamien', 452)
        heap((-3.6, -2.4, GR), 1.8, 453, 5)


def debris2():
    global G
    G = 'zgliszcza'
    for k, (x, y, r, n) in enumerate(((-28.5, -41.5, 2.6, 7), (27.5, -43.0, 2.6, 7), (-47.0, 0.5, 2.4, 6), (47.0, 1.0, 2.2, 6),
                                      (-20.0, 46.0, 2.6, 7), (20.0, 46.5, 2.4, 6), (-31.0, 4.0, 1.8, 5), (31.0, -24.0, 1.8, 5), (50.0, -43.0, 3.0, 8))):
        heap((x, y, GR), r, 720 + k, n)
    for k, (x, y, rz) in enumerate(((-30.0, -24.5, 0.5), (30.5, 24.0, 2.3), (-33.0, 45.0, 0.1), (46.0, -24.0, 1.4), (-27.0, 27.0, 1.0))):
        beam_heap((x, y, GR), rz, 730 + k, 4, 6.5)
    for k, (x, y, n) in enumerate(((-32, -20, 5), (30, -22, 5), (-34, 30, 6), (25, 21, 5), (0, 27, 4), (-32, 8, 5), (44, 25, 4), (27.5, 4, 6))):
        ember_crack(x, y, n, 740 + k, step=1.4, wid=0.26, z=GR + 0.07)
    for k, (x, y) in enumerate(((-30, 40), (36, 25), (-49, -22))):
        ember_heap((x, y, GR), 1.7, 760 + k, 5)
    light((-30, 40, 1.6), 120)
    # the Elite's place east of the square: the ground burnt black and split from its middle (flat: nothing to trip on)
    ex, ey = 26.0, -1.8
    rr = random.Random(77)
    for m, r, dz in (('kraweznik', 9.6, 0.05), ('sadza', 7.0, 0.09)):
        ring = [(ex + r * rr.uniform(0.72, 1.12) * math.cos(a), ey + r * rr.uniform(0.72, 1.12) * math.sin(a), GR + dz)
                for a in [2 * math.pi * k / 18 for k in range(18)]]
        for k in range(18):
            face(m, [(ex, ey, GR + dz), ring[k], ring[(k + 1) % 18]])
    for k in range(5):
        a = -1.35 + k * 0.66
        p = Vector((ex + 1.2 * math.cos(a), ey + 1.2 * math.sin(a), 0))
        for q in range(4):
            b_ = a + rr.uniform(-0.45, 0.45)
            e = p + Vector((math.cos(b_), math.sin(b_), 0)) * rr.uniform(1.7, 2.4)
            n = Vector((-math.sin(b_), math.cos(b_), 0))
            w0, w1 = 0.3 * (1 - q / 4), 0.3 * (1 - (q + 1) / 4) + 0.02
            face('zar', [v + Vector((0, 0, GR + 0.13)) for v in (p + n * w0, p - n * w0, e - n * w1, e + n * w1)])
            p = e
    light((ex + 2, ey, 1.4), 90)


def model_v02():
    moat2()
    gate2()
    walls2()
    houses2()
    town_hall2()
    paving2()
    market2()
    chimneys2()
    debris2()


def figure(x, y, z, rz=0.0):
    """The red 5-stud player, in the art's units (the game sets the model at scale 1.7)."""
    k = 5 / 1.7 / 5
    with place((x, y, z), rz=rz):
        for w, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.6)):
            box('c_red', (0, 0, dz * k), (w * k, 1.1 * k, h * k))


CTX['c_red'] = ALLPAL['c_red'] = '#C22A22'


# ---------------------------------------------------------------- renders
SHOTS = [
    ((1.6, -86.0, 7.0), (-1.2, -40.0, 14.5), 21, 'PERSP'),       # (1) the road's view: the belfry in the gate's arch
    ((-13.5, -27.0, 8.5), (3.0, 14.0, 9.5), 21, 'PERSP'),          # (2) inside: the market
    ((33.5, -13.0, 8.0), (-8.0, 8.0, 7.0), 21, 'PERSP'),          # (3) the Elite's place, over it to the square
    ((-66.0, -108.0, 84.0), (0.0, -4.0, 0.0), 27, 'PERSP'),        # (4) from above
    ((0.0, -2.0, 300.0), (0.0, -1.9999, 0.0), 0, 'ORTHO'),
]


def context_v02():
    global FIGS
    FIGS = []
    with place((0, 0, GR)):
        context_scene()
    figure(-1.6, -72.0, GR)
    figure(-2.5, -13.0, PV)
    figure(25.9, -1.8, GR, 0.8)
