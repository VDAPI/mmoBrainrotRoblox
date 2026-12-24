"""python3 widok.py view.json: the preview draws the lower half of every wall in the floor's material; the engine (CaveTerrain.material)
gives the floor's material only to 3 studs under the floor. Repaints the columns at the wall and its fillet, so the preview shows the wall as in the game."""
import json, sys
D = json.load(open(sys.argv[1])); F, W, M = D['floor'], D['wallMat'], D['floorMat']; n = len(F)
edge = [(i, j) for j in range(1, n - 1) for i in range(1, n - 1) if F[j][i] is not False and any(F[j + b][i + a] is False or F[j + b][i + a] > F[j][i] + 1 for a in (-1, 0, 1) for b in (-1, 0, 1))]
for i, j in edge:
    M[j][i] = W[j][i]
json.dump(D, open(sys.argv[1], 'w'))
