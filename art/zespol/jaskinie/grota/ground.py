"""The shore lines of the frozen lake and streams and the way to the throne, read from the cave's terrain -> ground.json (used by
`ground` in build.py): python3 ground.py view.json (export: tools/maps/caveview.luau). Run again when the terrain changes."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(sys.argv[1])); F, M, half, st = D['floor'], D['floorMat'], D['half'], D['step']; n = len(F)
ice = lambda i, j: 0 <= i < n and 0 <= j < n and F[j][i] is not False and M[j][i] == 'Ice'
snow = lambda i, j: 0 <= i < n and 0 <= j < n and F[j][i] is not False and M[j][i] != 'Ice'
used = {}


def shore(x0, x1, z0, z1, skip=lambda x, y: False, step=5.0):
    E = {}  # directed edges between grid corners, ice on the left (x right, y = -z up)
    r = range(int((x0 + half) / st), int((x1 + half) / st)); c = range(int((z0 + half) / st), int((z1 + half) / st))
    for i in r:
        for j in c:
            if ice(i, j):
                for di, dj, a, b in ((0, 1, (0, 1), (1, 1)), (1, 0, (1, 1), (1, 0)), (0, -1, (1, 0), (0, 0)), (-1, 0, (0, 0), (0, 1))):
                    if snow(i + di, j + dj):
                        E.setdefault((i + a[0], j + a[1]), []).append((i + b[0], j + b[1]))
    out = []
    while E:
        starts = set(E) - {q for v in E.values() for q in v}; p = min(starts or E); L = [p]
        while p in E:
            v = E[p]; q = v.pop()
            if not v:
                del E[p]
            L.append(q); p = q
        P = [((i - .5) * st - half, -((j - .5) * st - half)) for i, j in L]
        for _ in range(3):
            P = [P[0]] + [tuple((P[k - 1][a] + 2 * P[k][a] + P[k + 1][a]) / 4 for a in (0, 1)) for k in range(1, len(P) - 1)] + [P[-1]]
        R = [P[0]]
        for q in P:
            if math.dist(q, R[-1]) > step:
                R.append(q)
        run = []
        for q in R:  # what stands under a model needs no shore
            if skip(*q):
                len(run) > 2 and out.append(run); run = []
            else:
                run.append(q)
        len(run) > 2 and out.append(run)
    return [[(round(x, 1), round(y, 1)) for x, y in L] for L in out]


G = {'step': st, 'half': half, 'lake': shore(-150, -44, -78, 45, lambda x, y: x > -64 and y < 45 and x + .25 * y > -56 or (x > -92 and y > 48)), 'brook': shore(-20, 60, -160, -45, lambda x, y: y > 138), 'pond': shore(180, 235, -12, 45, lambda x, y: x > 212 and y < -24)}
P = [(182, 12), (191, 12.6), (199, 14), (207, 15), (215, 17), (222, 17.8), (229, 18.6)]; G['path'] = P
H = {}
for L in G['lake'] + G['brook'] + G['pond'] + [P]:
    for x, y in L:
        for i in range(int((x + half - 14) / st), int((x + half + 14) / st) + 1):
            for j in range(int((-y + half - 14) / st), int((-y + half + 14) / st) + 1):
                if 0 <= i < n and 0 <= j < n and F[j][i] is not False:
                    H[f'{i},{j}'] = round(F[j][i], 2)
G['height'] = H; json.dump(G, open(os.path.join(HERE, 'ground.json'), 'w'), separators=(',', ':')); print({k: (len(v), sum(map(len, v))) for k, v in G.items() if k in ('lake', 'brook', 'pond')}, len(H))
