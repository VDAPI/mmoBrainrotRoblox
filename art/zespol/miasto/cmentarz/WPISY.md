# miasto.cmentarz v5 (R18): wpisy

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
{ -182, -87.6 }, { -73, -87.6 }, { -73, -129.5 }, { -90, -129.5 }, { -90, -157.7 }, { -103.4, -157.7 }, { -103.4, -131.4 }, { -182, -131.4 }
```
Prostokąt x −182..−73, z −131,4..−87,6 (na wschód od alei urn krawędź cofnięta do z −129,5) i odnoga x −103,4..−90 do z −157,7.
Odstępy od lica muru razem z cokołem słupków (jak w v4, `uklad4.py odstepy <repo>`, liczone z `plan.py`): Katedralna 1,54; teren lecznicy 1,54
(jej ściana 4,3); Ogrodowa 1,63; dom h062 1,82; plac 1,94; dom h040 3,13. Teren cały na wysokości 14.
Odnoga ma x od −103,4 (nie −104) i górę z −157,7 (nie −178), bo Ogrodowa zaczyna się na z −163.

Do usunięcia w planie: dom `h042`; drzewo `gr05` (ogród `g154`) i latarnia `l077` (−131, −86,5: stoi w murze obok bramy, przesunąć
na drugą stronę Katedralnej). Reszta spisów planu (npc, stragany, meble) jest poza obrysem.

## Co musi umieć `Logic/TownGen/Graveyard`
- Wielokąt jest wklęsły: strona muru liczona z `nx * (a + b)` pomyli się w odnodze. Bierz obrót z listy (`ry`: nisze do środka).
- `Fill.centroid` to średnia wierzchołków, tu (-112.10, -126.55); lista niżej jest w świecie, odejmij ten sam środek.
- Brama w połowie krawędzi z = −87,6 (x −127,5; oś katedry i kruka).
- Krzywe nagrobki starej kwatery mają dodatkowo `rx, rz` (stopnie; `Blueprint.angles` składa X·Y·Z, więc najpierw `push(x, y, z, 0, ry, 0)`, potem
  `push(0, 0, 0, rx, 0, rz)`) i stoją 0,05 niżej. Bez nich też jest dobrze.

## Pliki do importu: 15 GLB (6 nowych, 2 z v4, 7 z v3)
Front = Blender −Y = +Z w grze, pivot = środek podstawy na ziemi. Bez tekstur, 0 PointLight w modelach.

Wszystkie w `art/zespol/miasto/cmentarz/`. Nie importować: v1, v2, `v3_brama/mur/naroznik`, `v4_mauzoleum/kolumbarium/latarnia`.

| Plik | Stan | Sztuk | Trójkąty (limit) | Siatki | X | Y | Z |
|---|---|---|---|---|---|---|---|
| `v5_brama.glb` | nowy | 1 | 1132 (1200) | 12 | -6.52..6.52 | -3.03..3.87 | -0.6..13.49 |
| `v5_mur.glb` | nowy | 35 | 229 (250) | 8 | -5.0..5.0 | -0.84..0.84 | -0.6..2.6 |
| `v5_naroznik.glb` | nowy | 8 | 92 (250) | 6 | -1.06..1.06 | -1.06..1.06 | -0.6..3.75 |
| `v5_mauzoleum.glb` | nowy | 1 | 2995 (3000) | 14 | -6.45..6.45 | -7.3..8.05 | -0.6..17.54 |
| `v5_kolumbarium.glb` | nowy | 5 | 768 (900) | 12 | -4.35..4.35 | -1.42..1.42 | -0.6..6.37 |
| `v5_latarnia.glb` | nowy | 17 | 182 (250) | 5 | -0.72..0.69 | -0.88..0.7 | -0.4..4.87 |
| `v4_drzewo.glb` | bez zmian | 1 | 1322 (1500) | 8 | -8.74..8.49 | -9.54..7.85 | -0.47..16.88 |
| `v4_plotek.glb` | bez zmian | 12 | 106 (150) | 4 | -2.88..2.88 | -0.38..0.38 | -0.4..1.82 |
| `v3_krypta.glb` | bez zmian | 1 | 2194 (2200) | 18 | -4.72..4.72 | -5.0..4.8 | -0.6..13.57 |
| `v3_aniol.glb` | bez zmian | 1 | 1490 (1500) | 12 | -2.89..2.87 | -2.91..3.26 | -0.4..9.63 |
| `v3_grob_a.glb` | bez zmian | 27 | 218 (220) | 6 | -1.0..1.0 | -1.76..1.77 | -0.3..2.62 |
| `v3_grob_b.glb` | bez zmian | 10 | 217 (220) | 6 | -0.93..1.11 | -1.75..1.75 | -0.3..2.84 |
| `v3_grob_c.glb` | bez zmian | 24 | 208 (220) | 6 | -1.13..1.09 | -1.8..1.99 | -0.33..2.78 |
| `v3_grob_d.glb` | bez zmian | 13 | 219 (220) | 6 | -1.04..1.09 | -1.9..1.81 | -0.2..2.21 |
| `v3_grob_e.glb` | bez zmian | 8 | 202 (220) | 6 | -0.96..0.86 | -1.73..1.84 | -0.33..3.14 |

## `Data/Kit.luau` (1:1; funkcja `grave()` w `WPISY-v3.md`)
```lua
["prop:graveGate"] = grave("city_grave_gate_05", 14.09, 0.0426, { 0.000, 0.420 }),
["prop:graveWall"] = grave("city_grave_wall_05", 3.20, 0.1875, { 0.000, 0.000 }, 1),
["prop:graveCorner"] = grave("city_grave_corner_05", 4.35, 0.1379, { 0.000, 0.000 }),
["prop:graveMausoleum"] = grave("city_grave_mausoleum_05", 18.14, 0.0331, { 0.000, 0.375 }),
["prop:graveColumbarium"] = grave("city_grave_columbarium_05", 6.97, 0.0861, { 0.000, 0.000 }),
["prop:graveLantern"] = grave("city_grave_lantern_05", 5.27, 0.0759, { 0.015, -0.090 }),
["prop:graveOak"] = grave("city_grave_oak_04", 17.35, 0.0271, { 0.125, -0.845 }),
["prop:graveFence"] = grave("city_grave_fence_04", 2.22, 0.1802, { 0.000, 0.000 }),
["prop:graveCrypt"] = grave("city_grave_crypt_03", 14.17, 0.0423, { 0.000, -0.100 }),
["prop:graveWatcher"] = grave("city_grave_watcher_03", 10.03, 0.0399, { 0.010, 0.175 }),
["prop:graveA"] = grave("city_grave_a_03", 2.92, 0.1027, { 0.000, 0.005 }),
["prop:graveB"] = grave("city_grave_b_03", 3.14, 0.0955, { -0.090, 0.000 }),
["prop:graveC"] = grave("city_grave_c_03", 3.11, 0.1061, { 0.020, 0.095 }),
["prop:graveD"] = grave("city_grave_d_03", 2.41, 0.0830, { -0.025, -0.045 }),
["prop:graveE"] = grave("city_grave_e_03", 3.47, 0.0951, { 0.050, 0.055 }),
```
`tools/kit/town_models.py`:
```python
'city_grave_gate_05': 'cmentarz v5_brama.glb',
'city_grave_wall_05': 'cmentarz v5_mur.glb',
'city_grave_corner_05': 'cmentarz v5_naroznik.glb',
'city_grave_mausoleum_05': 'cmentarz v5_mauzoleum.glb',
'city_grave_columbarium_05': 'cmentarz v5_kolumbarium.glb',
'city_grave_lantern_05': 'cmentarz v5_latarnia.glb',
'city_grave_oak_04': 'cmentarz v4_drzewo.glb',
'city_grave_fence_04': 'cmentarz v4_plotek.glb',
'city_grave_crypt_03': 'cmentarz v3_krypta.glb',
'city_grave_watcher_03': 'cmentarz v3_aniol.glb',
'city_grave_a_03': 'cmentarz v3_grob_a.glb',
'city_grave_b_03': 'cmentarz v3_grob_b.glb',
'city_grave_c_03': 'cmentarz v3_grob_c.glb',
'city_grave_d_03': 'cmentarz v3_grob_d.glb',
'city_grave_e_03': 'cmentarz v3_grob_e.glb',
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
paths = {
	{ w = 6.4, pts = { { -127.5, -87.6 }, { -127.2, -97.5 }, { -127.5, -108.5 } } }, -- aleja od bramy do kruka
	{ w = 4.4, pts = { { -121.5, -114.5 }, { -113.5, -112.9 }, { -103.5, -112.7 }, { -95.5, -113.8 }, { -88.3, -113.7 } } }, -- aleja wschodnia do mauzoleum
	{ w = 3.4, pts = { { -133.5, -113.9 }, { -142.5, -114.5 }, { -153.5, -112.7 }, { -163.5, -113.5 }, { -173, -118.5 } } }, -- sciezka do krypty
	{ w = 3.6, pts = { { -97.5, -114.5 }, { -96.7, -122.5 }, { -97.3, -133.5 }, { -96.7, -149.5 } } }, -- aleja urn
	{ w = 3, pts = { { -130.5, -100 }, { -137.5, -99.6 }, { -143.5, -100.9 }, { -149.5, -102.3 } } }, -- sciezka przez stara kwatere
	{ w = 3, pts = { { -159.3, -102.1 }, { -165.5, -100.3 }, { -172.1, -102.5 }, { -174.7, -108.9 }, { -173.3, -115.5 } } }, -- od drzewa do krypty
	{ w = 2.4, pts = { { -124.5, -95.2 }, { -113.5, -95.1 }, { -99.5, -95.3 }, { -94.1, -97.3 }, { -93.1, -102.5 }, { -89.3, -104.9 }, { -85.3, -104.3 }, { -83.5, -101.9 }, { -83.5, -99.3 } } }, -- sciezka porzadnych rzedow
}
rounds = { -- kruk, koniec alei urn, dąb
	{ x = -127.5, z = -114, r = 7 },
	{ x = -96.7, z = -151.3, r = 3.2 },
	{ x = -154.5, z = -103, r = 5.2 },
}
```
Wzdłuż każdej ścieżki jest co najmniej 5 wolnych studów, do krypty, mauzoleum, kruka, dębu i każdego kolumbarium też. Od nóg każdego grobu
w rzędach i kwaterach rodzin zaczyna się przejście 5 studów; w starej kwaterze kamienie stoją ciaśniej. Ścieżki
spotykają się tylko w T, nigdzie na krzyż.

## Rozmieszczenie: 82 grobów (a 27, b 10, c 24, d 13, e 8); x, z w świecie
Sprawdzone w `uklad5.py`: nic na siebie nie wchodzi, mur bez przerw, wszystko w obrysie.

Mur, narożniki, brama `{ model, x, z, ry }`:
```lua
{ "mur", -177.2, -87.6, 0 }, -- span 9.62
{ "mur", -167.6, -87.6, 0 }, -- span 9.62
{ "mur", -157.9, -87.6, 0 }, -- span 9.62
{ "mur", -148.3, -87.6, 0 }, -- span 9.62
{ "mur", -138.7, -87.6, 0 }, -- span 9.62
{ "mur", -116.3, -87.6, 0 }, -- span 9.62
{ "mur", -106.7, -87.6, 0 }, -- span 9.62
{ "mur", -97.0, -87.6, 0 }, -- span 9.62
{ "mur", -87.4, -87.6, 0 }, -- span 9.62
{ "mur", -77.8, -87.6, 0 }, -- span 9.62
{ "naroznik", -182.0, -87.6, 0 },
{ "mur", -73.0, -92.8, 90 }, -- span 10.47
{ "mur", -73.0, -103.3, 90 }, -- span 10.47
{ "mur", -73.0, -113.8, 90 }, -- span 10.47
{ "mur", -73.0, -124.3, 90 }, -- span 10.47
{ "naroznik", -73.0, -87.6, 0 },
{ "mur", -77.2, -129.5, 180 }, -- span 8.50
{ "mur", -85.8, -129.5, 180 }, -- span 8.50
{ "naroznik", -73.0, -129.5, 0 },
{ "mur", -90.0, -134.2, 90 }, -- span 9.40
{ "mur", -90.0, -143.6, 90 }, -- span 9.40
{ "mur", -90.0, -153.0, 90 }, -- span 9.40
{ "naroznik", -90.0, -129.5, 0 },
{ "mur", -96.7, -157.7, 180 }, -- span 13.40
{ "naroznik", -90.0, -157.7, 0 },
{ "mur", -103.4, -153.3, 270 }, -- span 8.77
{ "mur", -103.4, -144.6, 270 }, -- span 8.77
{ "mur", -103.4, -135.8, 270 }, -- span 8.77
{ "naroznik", -103.4, -157.7, 0 },
{ "mur", -108.3, -131.4, 180 }, -- span 9.82
{ "mur", -118.1, -131.4, 180 }, -- span 9.82
{ "mur", -128.0, -131.4, 180 }, -- span 9.82
{ "mur", -137.8, -131.4, 180 }, -- span 9.82
{ "mur", -147.6, -131.4, 180 }, -- span 9.82
{ "mur", -157.4, -131.4, 180 }, -- span 9.82
{ "mur", -167.3, -131.4, 180 }, -- span 9.82
{ "mur", -177.1, -131.4, 180 }, -- span 9.82
{ "naroznik", -103.4, -131.4, 0 },
{ "mur", -182.0, -125.9, 270 }, -- span 10.95
{ "mur", -182.0, -115.0, 270 }, -- span 10.95
{ "mur", -182.0, -104.0, 270 }, -- span 10.95
{ "mur", -182.0, -93.1, 270 }, -- span 10.95
{ "naroznik", -182.0, -131.4, 0 },
{ "brama", -127.5, -87.6, 0 },
```
Reszta `{ model, x, z, ry[, rx, rz] }`; `cis` = `tree:yew` (w renderach mniejszy, ok. 0,65 dzisiejszego):
```lua
{ "aniol", -127.5, -114.0, 0 },
{ "krypta", -173.0, -123.8, 0 },
{ "mauzoleum", -81.2, -113.7, 270 },
{ "drzewo", -154.5, -103.0, 12 },
{ "kolumbarium", -101.3, -136.9, 90 },
{ "kolumbarium", -101.3, -147.1, 90 },
{ "kolumbarium", -92.1, -136.9, 270 },
{ "kolumbarium", -92.1, -147.1, 270 },
{ "kolumbarium", -96.7, -155.6, 0 },
{ "plotek", -91.0, -92.0, 90 },
{ "plotek", -91.0, -97.0, 90 },
{ "plotek", -76.0, -92.0, 270 },
{ "plotek", -76.0, -97.0, 270 },
{ "plotek", -88.5, -99.5, 180 },
{ "plotek", -78.5, -99.5, 180 },
{ "plotek", -122.0, -122.5, 90 },
{ "plotek", -122.0, -127.5, 90 },
{ "plotek", -107.0, -122.5, 270 },
{ "plotek", -107.0, -127.5, 270 },
{ "plotek", -119.5, -120.0, 0 },
{ "plotek", -109.5, -120.0, 0 },
{ "latarnia", -131.9, -94.0, 0 },
{ "latarnia", -123.1, -99.0, 0 },
{ "latarnia", -131.9, -103.9, 0 },
{ "latarnia", -104.9, -116.4, 0 },
{ "latarnia", -90.3, -109.9, 0 },
{ "latarnia", -90.3, -117.5, 0 },
{ "latarnia", -101.5, -131.9, 0 },
{ "latarnia", -91.9, -131.9, 0 },
{ "latarnia", -101.5, -142.0, 0 },
{ "latarnia", -91.9, -142.0, 0 },
{ "latarnia", -145.9, -110.8, 0 },
{ "latarnia", -161.5, -110.4, 0 },
{ "latarnia", -166.1, -117.9, 0 },
{ "latarnia", -144.9, -98.3, 0 },
{ "latarnia", -176.9, -103.9, 0 },
{ "latarnia", -104.9, -109.4, 0 },
{ "latarnia", -93.9, -92.3, 0 },
{ "cis", -76.5, -126.3, 10 },
{ "cis", -178.7, -90.9, 120 },
{ "cis", -164.9, -128.3, 176 },
{ "cis", -179.1, -112.7, 20 },
{ "cis", -76.9, -103.9, 200 },
{ "grob_c", -120.2, -91.0, 179 },
{ "grob_a", -117.0, -91.0, 179 },
{ "grob_a", -113.8, -91.0, 180 },
{ "grob_c", -107.4, -91.0, 181 },
{ "grob_a", -104.2, -91.0, 181 },
{ "grob_a", -101.0, -91.0, 181 },
{ "grob_a", -97.8, -91.0, 181 },
{ "grob_a", -117.0, -99.4, 359 },
{ "grob_d", -113.8, -99.4, 1 },
{ "grob_c", -110.6, -99.4, 0 },
{ "grob_d", -107.4, -99.4, 359 },
{ "grob_a", -104.2, -99.4, 1 },
{ "grob_d", -101.0, -99.4, 1 },
{ "grob_d", -120.2, -104.0, 181 },
{ "grob_a", -117.0, -104.0, 180 },
{ "grob_a", -113.8, -104.0, 181 },
{ "grob_a", -110.6, -104.0, 181 },
{ "grob_a", -107.4, -104.0, 179 },
{ "grob_c", -104.2, -104.0, 181 },
{ "grob_d", -101.0, -104.0, 179 },
{ "grob_a", -97.8, -104.0, 180 },
{ "grob_d", -89.2, -92.1, 181 },
{ "grob_c", -86.3, -92.1, 181 },
{ "grob_a", -83.5, -92.1, 182 },
{ "grob_d", -80.7, -92.1, 181 },
{ "grob_b", -77.8, -92.1, 182 },
{ "grob_b", -120.2, -127.4, 359 },
{ "grob_a", -117.3, -127.4, 359 },
{ "grob_e", -114.5, -127.4, 2 },
{ "grob_b", -111.7, -127.4, 358 },
{ "grob_a", -108.8, -127.4, 2 },
{ "grob_c", -128.7, -128.3, 359 },
{ "grob_d", -132.2, -128.3, 1 },
{ "grob_c", -136.0, -128.3, 359 },
{ "grob_d", -139.6, -128.3, 0 },
{ "grob_c", -143.3, -128.3, 0 },
{ "grob_e", -151.0, -128.3, 358 },
{ "grob_c", -154.7, -128.3, 358 },
{ "grob_d", -158.5, -128.3, 359 },
{ "grob_d", -136.1, -119.5, 181 },
{ "grob_e", -139.9, -119.5, 181 },
{ "grob_c", -143.3, -119.5, 180 },
{ "grob_a", -147.0, -119.5, 179 },
{ "grob_c", -150.9, -119.5, 180 },
{ "grob_e", -154.5, -119.5, 178 },
{ "grob_d", -158.3, -119.5, 179 },
{ "grob_e", -162.0, -119.5, 180 },
{ "grob_b", -87.9, -126.1, 3 },
{ "grob_d", -84.2, -126.1, 358 },
{ "grob_b", -80.5, -126.1, 2 },
{ "grob_c", -103.9, -125.0, 2 },
{ "grob_a", -100.7, -125.7, 2 },
{ "grob_e", -172.8, -90.9, 186, 1.1, 1.9 },
{ "grob_c", -164.5, -90.7, 181, -0.7, -2.2 },
{ "grob_b", -159.2, -91.0, 176, -2.8, -4.2 },
{ "grob_a", -153.8, -90.7, 186, 0.7, -2.0 },
{ "grob_e", -148.4, -90.6, 176, -0.7, 2.2 },
{ "grob_b", -143.0, -90.6, 176, -1.5, 3.2 },
{ "grob_c", -137.6, -90.9, 182, 0.6, -1.7 },
{ "grob_a", -172.6, -95.3, 175, -2.5, -4.0 },
{ "grob_c", -169.4, -95.5, 182, -1.8, -4.1 },
{ "grob_c", -166.5, -95.4, 174, -2.5, 3.5 },
{ "grob_c", -160.6, -95.4, 176, -1.8, 4.3 },
{ "grob_c", -140.4, -95.2, 185, 2.4, -1.8 },
{ "grob_a", -142.7, -108.2, 7, -2.2, -3.2 },
{ "grob_e", -139.4, -108.2, 6, -1.0, -1.6 },
{ "grob_c", -167.6, -107.7, 182, 2.5, 1.6 },
{ "grob_a", -164.4, -107.2, 185, 3.0, 4.7 },
{ "grob_c", -151.2, -90.7, 182, 2.4, 4.1 },
{ "grob_c", -136.6, -108.6, 12, -2.4, -3.6 },
{ "grob_c", -143.3, -95.1, 192, 1.4, -2.1 },
{ "grob_b", -178.0, -95.7, 168, 1.7, -3.4 },
{ "grob_a", -179.6, -107.0, 4, -1.5, -2.5 },
{ "grob_a", -135.0, -90.8, 182, -2.5, 2.9 },
{ "grob_a", -137.7, -95.2, 179, -1.0, 3.2 },
{ "grob_c", -146.3, -107.0, 15, 0.1, -1.8 },
{ "grob_b", -178.0, -100.2, 176, -2.3, 3.2 },
{ "grob_a", -148.3, -95.3, 187, 0.4, -1.9 },
{ "grob_a", -170.1, -110.5, 353, 2.4, -4.2 },
{ "grob_b", -175.3, -99.7, 185, 0.4, -3.6 },
{ "grob_c", -170.2, -91.1, 182, 0.3, -2.1 },
{ "grob_a", -135.2, -104.4, 13, -1.2, -5.0 },
```

## Uwagi
- 1077 MeshPart i 43601 trójkątów na całość (v4: 1161 MeshPart), z tego groby 492: groby, płotek i latarnie na poziomie `detail`.
- `plotek` ma na obu końcach ten sam słupek dokładnie na końcu modułu: sąsiednie i narożne słupki pokrywają się.
- Poświata przy ogniu w renderach to zastępstwo bloomu; katedra, lecznica i domy w tle to proste bryły w miejscach z planu.
