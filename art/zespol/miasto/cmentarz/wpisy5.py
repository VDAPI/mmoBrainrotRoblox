"""Prints WPISY.md of v5 from uklad5.py and budzet3/4/5: python3 wpisy5.py > WPISY.md"""
import re
import uklad5 as U
import build5 as B5

L = U.layout()
G = lambda x, y: (round(U.CX + x, 1), round(U.CZ - y, 1))
f1 = lambda v: f'{v + 0.0:.1f}'
CITY = {'brama': 'Gate gate', 'mur': 'Wall wall', 'naroznik': 'Corner corner', 'krypta': 'Crypt crypt', 'aniol': 'Watcher watcher', 'mauzoleum': 'Mausoleum mausoleum', 'kolumbarium': 'Columbarium columbarium',
        'drzewo': 'Oak oak', 'latarnia': 'Lantern lantern', 'plotek': 'Fence fence', **{'grob_' + k: f'{k.upper()} {k}' for k in 'abcde'}}
BUD = {}
for f in ('budzet.txt', 'budzet4.txt', 'budzet5.txt'):      # later files win
    for ln in open(U.os.path.join(U.os.path.dirname(U.os.path.abspath(__file__)), f)):
        m = re.match(r'(v[345])_(\w+): (\d+) tris \(limit (\d+)\), (\d+) meshes, box x (\S+?)\.\.(\S+) y (\S+?)\.\.(\S+) z (\S+?)\.\.([^\s,]+)', ln)
        if m:
            BUD[m[2]] = m.groups()
rows, kits, towns, parts, tris = [], [], [], 0, 0
cntm = {n: sum(i[0] == n for i in L) for n in CITY}
for n in sorted(CITY, key=lambda n: (-int(BUD[n][0][1]), list(CITY).index(n))):
    v, _, t, lim, k = BUD[n][:5]
    x0, x1, y0, y1, z0, z1 = map(float, BUD[n][5:])
    new = 'nowy' if v == 'v5' else 'bez zmian'
    rows.append(f'| `{v}_{n}.glb` | {new} | {cntm[n]} | {t} ({lim}) | {k} | {x0}..{x1} | {y0}..{y1} | {z0}..{z1} |')
    a, b = CITY[n].split()
    kits.append(f'["prop:grave{a}"] = grave("city_grave_{b}_0{v[1]}", {z1 - z0:.2f}, {-z0 / (z1 - z0):.4f}, {{ {-(x0 + x1) / 2 + 0.0:.3f}, {(y0 + y1) / 2:.3f} }}{", 1" if n == "mur" else ""}),')
    towns.append(f"'city_grave_{b}_0{v[1]}': 'cmentarz {v}_{n}.glb',")
    parts += int(k) * cntm[n]
    tris += int(t) * cntm[n]
poly = ', '.join(f'{{ {x:g}, {z:g} }}' for x, z in (G(*p) for p in U.OUT))
vx, vz = sum(G(*p)[0] for p in U.OUT) / 8, sum(G(*p)[1] for p in U.OUT) / 8
walls, items = [], []
for n, x, y, r, s, l in L:
    gx, gz = G(x, y)
    if n == 'mur':
        walls.append(f'{{ "mur", {gx}, {gz}, {r % 360:.0f} }}, -- span {s * 10:.2f}')
    elif l != (0.0, 0.0):
        items.append(f'{{ "{n}", {gx}, {gz}, {r % 360:.0f}, {f1(l[0])}, {f1(-l[1])} }},')
    else:
        (walls if n in ('naroznik', 'brama') else items).append(f'{{ "{n}", {gx}, {gz}, {r % 360:.0f} }},')
paths = [f'{{ w = {w:g}, pts = {{ ' + ', '.join(f'{{ {G(*p)[0]:g}, {G(*p)[1]:g} }}' for p in pts) + f' }} }}, -- {n}' for n, pts, w in U.PATHS]
plaz = [f'{{ x = {G(x, y)[0]:g}, z = {G(x, y)[1]:g}, r = {r:g} }},' for x, y, r in U.PLAZA]
ng = sum(i[0].startswith('grob') for i in L)
cnt = {k: sum(i[0] == 'grob_' + k for i in L) for k in 'abcde'}
nl = '\n'
print(f'''# miasto.cmentarz v5 (R18): wpisy

v5 = układ, obrys i styl v4 po uwagach krytyka. Tu jest pełna lista plików i pozycji (zastępuje listy z
`WPISY-v3.md` i `WPISY-v4.md`; z `WPISY-v3.md` nadal obowiązują tylko kolory `KitColors` i funkcja `grave()`).
Skrypty: `build5.py` (modele), `uklad5.py` (układ i próby), `scene5.py` (rendery), `karta5.py`, ten plik: `python3 wpisy5.py`.
Rendery `v5_N.png`: 1 całość, 2 brama, 3 mauzoleum, 4 dąb i krypta, 5 aleja urn, 6 od północy, 7 rzędy, 8 ścieżka i płotek, 9 stara kwatera.

Zmiany względem v4:
- Bez zacieków na bramie, murze, słupkach, kolumbarium i mauzoleum; brud to całe ciemniejsze kamienie pod czapą i przy cokole. Na murze
  zero zacieków (odcinek powtarza się 35 razy, więc każdy ślad też). `v3_krypta` zostaje ze swoimi czterema.
- Mauzoleum: urna na niskim postumencie i dwa znicze z prawej, tylna ściana o 30% ciemniejsza (`cme_blask2`), kamienie z prawej strony
  medalionu o pół warstwy niżej, kalenice dachu zakrywają szpary przy dachówkach.
- Stara kwatera: zdjęte 8 grobów z rzędów przy murze (4 typu b, 4 typu e).
- Ścieżka porządnych rzędów dochodzi pełną szerokością 2,4 do przerwy w płotku kwatery.
- Latarnia: jeden odcień kamienia, 5 siatek zamiast 7.

## Obrys działki (`cemetery` w planie, współrzędne gry)
```
{poly}
```
Prostokąt x −182..−73, z −131,4..−87,6 (na wschód od alei urn krawędź cofnięta do z −129,5) i odnoga x −103,4..−90 do z −157,7.
Odstępy od lica muru razem z cokołem słupków (jak w v4, `uklad4.py odstepy <repo>`, liczone z `plan.py`): Katedralna 1,54; teren lecznicy 1,54
(jej ściana 4,3); Ogrodowa 1,63; dom h062 1,82; plac 1,94; dom h040 3,13. Teren cały na wysokości 14.
Odnoga ma x od −103,4 (nie −104) i górę z −157,7 (nie −178), bo Ogrodowa zaczyna się na z −163.

Do usunięcia w planie: dom `h042`; drzewo `gr05` (ogród `g154`) i latarnia `l077` (−131, −86,5: stoi w murze obok bramy, przesunąć
na drugą stronę Katedralnej). Reszta spisów planu (npc, stragany, meble) jest poza obrysem.

## Co musi umieć `Logic/TownGen/Graveyard`
- Wielokąt jest wklęsły: strona muru liczona z `nx * (a + b)` pomyli się w odnodze. Bierz obrót z listy (`ry`: nisze do środka).
- `Fill.centroid` to średnia wierzchołków, tu ({vx:.2f}, {vz:.2f}); lista niżej jest w świecie, odejmij ten sam środek.
- Brama w połowie krawędzi z = −87,6 (x −127,5; oś katedry i kruka).
- Krzywe nagrobki starej kwatery mają dodatkowo `rx, rz` (stopnie; `Blueprint.angles` składa X·Y·Z, więc najpierw `push(x, y, z, 0, ry, 0)`, potem
  `push(0, 0, 0, rx, 0, rz)`) i stoją 0,05 niżej. Bez nich też jest dobrze.

## Pliki do importu: 15 GLB (6 nowych, 2 z v4, 7 z v3)
Front = Blender −Y = +Z w grze, pivot = środek podstawy na ziemi. Bez tekstur, 0 PointLight w modelach.

Wszystkie w `art/zespol/miasto/cmentarz/`. Nie importować: v1, v2, `v3_brama/mur/naroznik`, `v4_mauzoleum/kolumbarium/latarnia`.

| Plik | Stan | Sztuk | Trójkąty (limit) | Siatki | X | Y | Z |
|---|---|---|---|---|---|---|---|
{nl.join(rows)}

## `Data/Kit.luau` (1:1; funkcja `grave()` w `WPISY-v3.md`)
```lua
{nl.join(kits)}
```
`tools/kit/town_models.py`:
```python
{nl.join(towns)}
```

## `Data/KitColors.luau` (do kolorów v3 z `WPISY-v3.md` dochodzą)
```lua
cme_blask2 = "#6C3B16", -- Neon (tylna ściana mauzoleum)
cme_kora = "#3F352B", -- Wood
cme_lisc = "#3E5733", -- LeafyGrass
cme_lisc2 = "#2C4229", -- LeafyGrass
```

## Kolizje (proste pudła; x, y wysokość, z względem pivotu)
- mauzoleum: ośmiokąt 11 x 8 x 11, środek z −1,6 (dwa pudła 11 x 8 x 4,6 i 4,6 x 8 x 11 plus jedno 8 x 8 x 8), podest 6,6 x 0,9 x 2,8 na z 4,8,
  stopnie 5,5 x 0,3 i 4,9 x 0,6 do z 7,3, dwie kolumny 1,1 x 5 na (±2,45; 5,5), misy 1,6 x 2,6 na (±4,35; 5,6). Wejście zamknąć pudłem w
  świetle drzwi (z 3,2), w środku jest tylko płytka wnęka z urną i zniczami.
- kolumbarium: 8,2 x 5 x 1,8 na z −0,2 i ława 7 x 0,85 x 0,8 na z 1.
- drzewo: walec r 1,5 x 7; ławka to walec r 3,2 x 1,28 (można na niej stanąć). Korona bez kolizji (od wysokości ok. 7).
- latarnia: 1,2 x 4,5 x 1,2. płotek: 5 x 1,8 x 0,5. Groby, mur, brama, krypta i kruk jak w v3.
- Światła: dziś 3 w grze; proponuję +1 przy mauzoleum (0; 3,5; 8) i +1 na końcu alei urn. Latarnie nagrobne tylko Neon.

## Ścieżki (żwir, łamane z szerokością `w`; teren pod posągiem i dębem to koła)
```lua
paths = {{
	{(nl + chr(9)).join(paths)}
}}
rounds = {{ -- kruk, koniec alei urn, dąb
	{(nl + chr(9)).join(plaz)}
}}
```
Wzdłuż każdej ścieżki jest co najmniej 5 wolnych studów, do krypty, mauzoleum, kruka, dębu i każdego kolumbarium też. Od nóg każdego grobu
w rzędach i kwaterach rodzin zaczyna się przejście 5 studów; w starej kwaterze kamienie stoją ciaśniej. Ścieżki
spotykają się tylko w T, nigdzie na krzyż.

## Rozmieszczenie: {ng} grobów ({', '.join(f'{k} {v}' for k, v in cnt.items())}); x, z w świecie
Sprawdzone w `uklad5.py`: nic na siebie nie wchodzi, mur bez przerw, wszystko w obrysie.

Mur, narożniki, brama `{{ model, x, z, ry }}`:
```lua
{nl.join(walls)}
```
Reszta `{{ model, x, z, ry[, rx, rz] }}`; `cis` = `tree:yew` (w renderach mniejszy, ok. 0,65 dzisiejszego):
```lua
{nl.join(items)}
```

## Uwagi
- {parts} MeshPart i {tris} trójkątów na całość (v4: 1161 MeshPart), z tego groby {6 * ng}: groby, płotek i latarnie na poziomie `detail`.
- `plotek` ma na obu końcach ten sam słupek dokładnie na końcu modułu: sąsiednie i narożne słupki pokrywają się.
- Poświata przy ogniu w renderach to zastępstwo bloomu; katedra, lecznica i domy w tle to proste bryły w miejscach z planu.''')
