# miasto.cmentarz v1 i v2 (R18): wpisy

`python3 build.py export` (GLB, `budzet.txt`, próba końców muru i spoin), `python3 uklad.py` (próba rozmieszczenia),
`python3 build.py render v1 1,2,3,4,5 28`, `python3 karta.py`.

- **v1 „Pod okiem kruka”**: brama z siodłowym dachem z gontu na dwóch filarach, mur z ciosów z łupkowym daszkiem, krypta z
  klepsydrą w szczycie, 5 nagrobków w starych rzędach, kruk na cokole.
- **v2 „Ogród pamięci”**: kamienny łuk pod wygiętym gontem z pnącą różą, mur z trzema niszami na urny od środka, otwarte
  kolumbarium zamiast krypty, groby-klomby w kręgach wokół leżącego jelenia.

Karty: `v1_karta.jpg`, `v2_karta.jpg`. Rendery: `_1` całość, `_2` brama, `_3` groby i posąg, `_4` od tyłu z góry, `_5` krypta /
kolumbarium.

## Modele
Front = Blender −Y = +Z w grze. Pivot = środek podstawy na ziemi (z 0), niżej tylko fundament. Bez tekstur.

| v1 | Trójkąty (limit) | Siatki | X | Y | Z |
|---|---|---|---|---|---|
| `v1_brama.glb` | 1190 (1200) | 13 | -6.52..6.52 | -3.03..3.87 | -0.60..13.49 |
| `v1_mur.glb` | 226 (250) | 8 | -5.00..5.00 | -0.84..0.84 | -0.60..2.60 |
| `v1_naroznik.glb` | 80 (250) | 6 | -1.06..1.06 | -1.06..1.06 | -0.60..3.70 |
| `v1_krypta.glb` | 2164 (2200) | 17 | -4.72..4.72 | -5.00..4.80 | -0.60..13.57 |
| `v1_grob_a.glb` | 218 (220) | 9 | -1.00..1.00 | -1.76..1.77 | -0.30..2.62 |
| `v1_grob_b.glb` | 217 (220) | 6 | -0.93..1.11 | -1.75..1.75 | -0.30..2.84 |
| `v1_grob_c.glb` | 202 (220) | 8 | -1.13..1.09 | -1.80..1.99 | -0.33..2.78 |
| `v1_grob_d.glb` | 219 (220) | 9 | -1.04..1.09 | -1.90..1.81 | -0.20..2.21 |
| `v1_grob_e.glb` | 218 (220) | 10 | -0.92..0.86 | -1.73..1.91 | -0.33..3.17 |
| `v1_aniol.glb` | 1490 (1500) | 12 | -2.89..2.87 | -2.91..3.26 | -0.40..9.63 |

| v2 | Trójkąty (limit) | Siatki | X | Y | Z |
|---|---|---|---|---|---|
| `v2_brama.glb` | 1177 (1200) | 14 | -6.52..6.52 | -1.74..3.87 | -0.60..12.63 |
| `v2_mur.glb` | 248 (250) | 8 | -5.00..5.00 | -0.84..0.84 | -0.60..2.60 |
| `v2_naroznik.glb` | 160 (250) | 7 | -1.03..1.03 | -1.03..1.03 | -0.60..4.11 |
| `v2_kolumbarium.glb` | 2200 (2200) | 19 | -4.53..4.53 | -4.70..5.17 | -0.60..10.82 |
| `v2_grob_a.glb` | 220 (220) | 10 | -0.93..0.87 | -1.72..1.76 | -0.30..2.46 |
| `v2_grob_b.glb` | 217 (220) | 8 | -1.03..1.05 | -1.78..1.77 | -0.25..2.57 |
| `v2_grob_c.glb` | 217 (220) | 8 | -1.10..1.04 | -1.73..1.85 | -0.34..2.30 |
| `v2_grob_d.glb` | 219 (220) | 10 | -0.95..0.95 | -1.75..1.80 | -0.20..2.10 |
| `v2_grob_e.glb` | 218 (220) | 10 | -0.96..0.97 | -1.79..1.90 | -0.33..2.97 |
| `v2_aniol.glb` | 1357 (1500) | 11 | -3.48..3.19 | -3.35..3.35 | -0.40..8.80 |

- Brama: przejście 6,4 między filarami (z cokołami 6,16), w świetle min. 8 wysokości na szerokości 6 (v1: miecze od 8,15 przy
  filarach, belka 9,2; v2: łuk, środek 9,35). Mur dochodzi do x ±6,4.
- Mur: korpus x −5..5, oba końce mają te same przekroje i materiały (sprawdzone w `seam()`), stoją bez zakładki.
  v1 jest dwustronny, v2 ma nisze po stronie +Y, więc +Y musi patrzeć do środka cmentarza.
- `naroznik` jest dodatkiem spoza briefu: słupek zamyka styk dwóch murów pod kątem prostym.
- Kolizja: proste pudła generatora (filary, mur, krypta, cokół, płyty); kwiaty, znicze i kopczyki bez kolizji. Kolumbarium
  jest otwarte: podest 0,5, tylna ściana, dwa boki, dwie kolumny.
- 0 PointLight, świeci tylko `cme_ogien` (Neon). Poświata w renderach to zastępstwo bloomu.

## `Data/Kit.luau` (propozycja; 1:1, slot ze skalą 1)
`anchor` = pivot względem środka pudła, `sink` = część pod ziemią. Obrót daje ramka (`ry` z listy niżej), `turn` niepotrzebny.
```lua
local function grave(model: string, height: number, sink: number, anchor: { number }, span: number?): Entry
	return {
		fit = "height",
		size = height,
		city = { { model = model, weight = 1, scale = { 1, 1 }, yaw = false, sink = sink, anchor = anchor, span = span } },
	}
end
-- v1
["prop:graveGate"] = grave("city_grave_gate_01", 14.09, 0.0426, { 0.000, 0.420 }),
["prop:graveWall"] = grave("city_grave_wall_01", 3.20, 0.1875, { 0.000, 0.000 }, 1),
["prop:graveCorner"] = grave("city_grave_corner_01", 4.30, 0.1395, { 0.000, 0.000 }),
["prop:graveCrypt"] = grave("city_grave_crypt_01", 14.17, 0.0423, { 0.000, -0.100 }),
["prop:graveA"] = grave("city_grave_a_01", 2.92, 0.1027, { 0.000, 0.005 }),
["prop:graveB"] = grave("city_grave_b_01", 3.14, 0.0955, { -0.090, 0.000 }),
["prop:graveC"] = grave("city_grave_c_01", 3.11, 0.1061, { 0.020, 0.095 }),
["prop:graveD"] = grave("city_grave_d_01", 2.41, 0.0830, { -0.025, -0.045 }),
["prop:graveE"] = grave("city_grave_e_01", 3.50, 0.0943, { 0.030, 0.090 }),
["prop:graveWatcher"] = grave("city_grave_watcher_01", 10.03, 0.0399, { 0.010, 0.175 }),
-- v2
["prop:graveGate"] = grave("city_grave_gate_02", 13.23, 0.0454, { 0.000, 1.065 }),
["prop:graveWall"] = grave("city_grave_wall_02", 3.20, 0.1875, { 0.000, 0.000 }, 1),
["prop:graveCorner"] = grave("city_grave_corner_02", 4.71, 0.1274, { 0.000, 0.000 }),
["prop:graveCrypt"] = grave("city_grave_crypt_02", 11.42, 0.0525, { 0.000, 0.235 }),
["prop:graveA"] = grave("city_grave_a_02", 2.76, 0.1087, { 0.030, 0.020 }),
["prop:graveB"] = grave("city_grave_b_02", 2.82, 0.0887, { -0.010, -0.005 }),
["prop:graveC"] = grave("city_grave_c_02", 2.64, 0.1288, { 0.030, 0.060 }),
["prop:graveD"] = grave("city_grave_d_02", 2.30, 0.0870, { 0.000, 0.025 }),
["prop:graveE"] = grave("city_grave_e_02", 3.30, 0.1000, { -0.005, 0.055 }),
["prop:graveWatcher"] = grave("city_grave_watcher_02", 9.20, 0.0435, { 0.145, 0.000 }),
```
Klucze v1 i v2 są te same (wybiera się jedną wersję). Mur: slot rozciągany do długości `span` z listy (skala 0,99–1,03).
Dzisiejsze pudła `prop:graveStele` i `prop:graveWood` w `Props.cemetery` rysują krzyże (słupek i ramię): do usunięcia
razem z modelami `common_gravestele_01` / `common_gravewood_01` na tym cmentarzu.

`tools/kit/town_models.py`: `'city_…_01': 'cmentarz v1_….glb'` według nazw wyżej.

## `Data/KitColors.luau`
Siatki `cme_<materiał>__<Roblox>`; te same kolory w każdym modelu, w którym materiał występuje:
```lua
cme_dach = "#343B47", -- Slate
cme_dach2 = "#424A58", -- Slate
cme_deski = "#2E2017", -- WoodPlanks
cme_drewno = "#3B2A1F", -- Wood
cme_drewno2 = "#4D3A2B", -- Wood
cme_fuga = "#3F3D3A", -- Slate
cme_gont = "#46362B", -- WoodPlanks
cme_gont2 = "#584534", -- WoodPlanks
cme_jelen = "#8C857A", -- Slate, tylko v2
cme_jelen2 = "#6E685F", -- Slate, tylko v2
cme_k_cokol = "#403E3B", -- Slate
cme_k_dark = "#5E5C59", -- Slate
cme_k_light = "#8E8B85", -- Slate
cme_k_mid = "#817E79", -- Slate
cme_kwiat = "#A8483F", -- SmoothPlastic
cme_kwiat2 = "#D9CDB2", -- SmoothPlastic
cme_kwiat3 = "#7C6B9E", -- SmoothPlastic
cme_mech = "#3F6136", -- Grass
cme_metal = "#1E1E22", -- SmoothPlastic
cme_ogien = "#FFB35C", -- Neon
cme_otwor = "#12110F", -- Slate
cme_posag = "#4C525B", -- Slate, tylko v1
cme_posag2 = "#5F666F", -- Slate, tylko v1
cme_trawa = "#46603A", -- Grass
cme_ziemia = "#4E4234", -- Ground
cme_zloto = "#C9A050", -- SmoothPlastic, tylko v1
```

## Rozmieszczenie na `cemetery` (−172,−132 / −100,−132 / −100,−92 / −172,−92)
Brama w połowie krawędzi z = −92 (najbliższa świątyni przy −128, −23), krypta / kolumbarium w narożniku −172, −132.
Pozycje `{ model, x, z, ry }` w świecie gry, `span` = długość odcinka muru. Sprawdzone: odcinki muru stykają się dokładnie ze sobą,
z bramą i z narożnikami, groby na siebie nie wchodzą i mieszczą się w murze. `cis` = dzisiejsze drzewo `tree:yew`.
Teren w generatorze bierze się z `ground(x, z)`; próba zakłada równą działkę.

### v1: 64 grobów, 21 odcinków muru, 4 cisy
```lua
{ "mur", -166.9, -132.0, 180 }, -- span 10.29
{ "mur", -156.6, -132.0, 180 }, -- span 10.29
{ "mur", -146.3, -132.0, 180 }, -- span 10.29
{ "mur", -136.0, -132.0, 180 }, -- span 10.29
{ "mur", -125.7, -132.0, 180 }, -- span 10.29
{ "mur", -115.4, -132.0, 180 }, -- span 10.29
{ "mur", -105.1, -132.0, 180 }, -- span 10.29
{ "mur", -147.3, -92.0, 0 }, -- span 9.87
{ "mur", -157.2, -92.0, 0 }, -- span 9.87
{ "mur", -167.1, -92.0, 0 }, -- span 9.87
{ "mur", -172.0, -97.0, 270 }, -- span 10.00
{ "mur", -172.0, -107.0, 270 }, -- span 10.00
{ "mur", -172.0, -117.0, 270 }, -- span 10.00
{ "mur", -172.0, -127.0, 270 }, -- span 10.00
{ "naroznik", -172.0, -92.0, 0 },
{ "naroznik", -172.0, -132.0, 0 },
{ "mur", -124.7, -92.0, 0 }, -- span 9.87
{ "mur", -114.8, -92.0, 0 }, -- span 9.87
{ "mur", -104.9, -92.0, 0 }, -- span 9.87
{ "mur", -100.0, -97.0, 90 }, -- span 10.00
{ "mur", -100.0, -107.0, 90 }, -- span 10.00
{ "mur", -100.0, -117.0, 90 }, -- span 10.00
{ "mur", -100.0, -127.0, 90 }, -- span 10.00
{ "naroznik", -100.0, -92.0, 0 },
{ "naroznik", -100.0, -132.0, 0 },
{ "brama", -136.0, -92.0, 0 },
{ "aniol", -136.0, -113.5, 0 },
{ "krypta", -164.0, -124.2, 0 },
{ "cis", -104.8, -126.6, 65 },
{ "cis", -104.6, -97.2, 120 },
{ "cis", -150.5, -127.4, 176 },
{ "cis", -167.6, -96.8, 173 },
{ "grob_b", -141.9, -97.2, 2 },
{ "grob_c", -146.4, -97.5, 2 },
{ "grob_b", -150.5, -97.7, 358 },
{ "grob_d", -155.3, -97.6, 1 },
{ "grob_b", -159.8, -97.5, 3 },
{ "grob_a", -130.1, -97.4, 1 },
{ "grob_b", -125.7, -97.6, 1 },
{ "grob_c", -121.4, -97.1, 360 },
{ "grob_d", -116.6, -97.2, 1 },
{ "grob_b", -112.3, -97.2, 358 },
{ "grob_a", -141.7, -102.8, 359 },
{ "grob_c", -146.1, -103.0, 0 },
{ "grob_b", -150.9, -102.6, 357 },
{ "grob_d", -155.4, -102.9, 0 },
{ "grob_c", -159.8, -103.1, 1 },
{ "grob_d", -163.9, -103.0, 1 },
{ "grob_c", -168.5, -103.1, 357 },
{ "grob_d", -130.1, -103.1, 360 },
{ "grob_c", -125.6, -102.6, 359 },
{ "grob_d", -121.4, -102.7, 2 },
{ "grob_c", -117.1, -102.7, 3 },
{ "grob_b", -112.5, -102.5, 4 },
{ "grob_e", -107.9, -102.5, 1 },
{ "grob_c", -103.7, -102.6, 2 },
{ "grob_e", -141.7, -108.1, 0 },
{ "grob_d", -146.2, -108.2, 357 },
{ "grob_c", -150.5, -108.4, 359 },
{ "grob_a", -155.2, -108.3, 360 },
{ "grob_d", -159.7, -108.5, 3 },
{ "grob_e", -164.3, -108.0, 2 },
{ "grob_b", -168.2, -108.4, 358 },
{ "grob_c", -125.6, -108.4, 4 },
{ "grob_e", -121.3, -108.5, 358 },
{ "grob_c", -117.1, -108.4, 2 },
{ "grob_b", -112.2, -107.9, 358 },
{ "grob_e", -107.9, -107.9, 359 },
{ "grob_c", -103.4, -108.5, 2 },
{ "grob_b", -164.1, -113.3, 3 },
{ "grob_e", -168.3, -113.4, 3 },
{ "grob_b", -125.6, -113.9, 3 },
{ "grob_d", -121.0, -113.4, 4 },
{ "grob_c", -117.1, -113.5, 0 },
{ "grob_e", -112.3, -113.6, 3 },
{ "grob_c", -107.8, -113.9, 1 },
{ "grob_d", -103.5, -113.3, 1 },
{ "grob_e", -141.5, -119.0, 4 },
{ "grob_c", -146.5, -119.1, 2 },
{ "grob_b", -150.6, -119.3, 358 },
{ "grob_d", -155.3, -118.9, 1 },
{ "grob_a", -130.4, -119.2, 358 },
{ "grob_e", -125.9, -118.9, 1 },
{ "grob_b", -121.1, -119.2, 1 },
{ "grob_e", -117.0, -119.5, 358 },
{ "grob_a", -112.1, -118.9, 1 },
{ "grob_b", -107.7, -119.2, 358 },
{ "grob_d", -103.7, -119.5, 4 },
{ "grob_a", -142.0, -125.3, 3 },
{ "grob_e", -146.0, -125.1, 0 },
{ "grob_d", -155.2, -125.2, 2 },
{ "grob_a", -130.0, -125.3, 356 },
{ "grob_e", -125.7, -125.1, 3 },
{ "grob_c", -121.0, -125.3, 357 },
{ "grob_e", -116.6, -125.2, 4 },
{ "grob_c", -112.4, -125.7, 3 },
```

### v2: 58 grobów, 21 odcinków muru, 4 cisy
```lua
{ "mur", -166.9, -132.0, 180 }, -- span 10.29
{ "mur", -156.6, -132.0, 180 }, -- span 10.29
{ "mur", -146.3, -132.0, 180 }, -- span 10.29
{ "mur", -136.0, -132.0, 180 }, -- span 10.29
{ "mur", -125.7, -132.0, 180 }, -- span 10.29
{ "mur", -115.4, -132.0, 180 }, -- span 10.29
{ "mur", -105.1, -132.0, 180 }, -- span 10.29
{ "mur", -147.3, -92.0, 0 }, -- span 9.87
{ "mur", -157.2, -92.0, 0 }, -- span 9.87
{ "mur", -167.1, -92.0, 0 }, -- span 9.87
{ "mur", -172.0, -97.0, 270 }, -- span 10.00
{ "mur", -172.0, -107.0, 270 }, -- span 10.00
{ "mur", -172.0, -117.0, 270 }, -- span 10.00
{ "mur", -172.0, -127.0, 270 }, -- span 10.00
{ "naroznik", -172.0, -92.0, 0 },
{ "naroznik", -172.0, -132.0, 0 },
{ "mur", -124.7, -92.0, 0 }, -- span 9.87
{ "mur", -114.8, -92.0, 0 }, -- span 9.87
{ "mur", -104.9, -92.0, 0 }, -- span 9.87
{ "mur", -100.0, -97.0, 90 }, -- span 10.00
{ "mur", -100.0, -107.0, 90 }, -- span 10.00
{ "mur", -100.0, -117.0, 90 }, -- span 10.00
{ "mur", -100.0, -127.0, 90 }, -- span 10.00
{ "naroznik", -100.0, -92.0, 0 },
{ "naroznik", -100.0, -132.0, 0 },
{ "brama", -136.0, -92.0, 0 },
{ "aniol", -136.0, -114.0, 0 },
{ "kolumbarium", -164.0, -124.6, 0 },
{ "cis", -105.0, -126.8, 41 },
{ "cis", -104.8, -97.6, 215 },
{ "cis", -149.0, -127.6, 48 },
{ "cis", -167.4, -97.2, 150 },
{ "grob_c", -125.2, -114.0, 269 },
{ "grob_a", -126.3, -118.7, 298 },
{ "grob_b", -129.3, -122.4, 319 },
{ "grob_c", -133.6, -124.5, 345 },
{ "grob_b", -138.4, -124.5, 10 },
{ "grob_d", -142.7, -122.4, 37 },
{ "grob_e", -145.7, -118.7, 62 },
{ "grob_d", -145.7, -109.3, 115 },
{ "grob_e", -142.7, -105.6, 144 },
{ "grob_b", -129.3, -105.6, 219 },
{ "grob_c", -126.3, -109.3, 245 },
{ "grob_d", -120.0, -116.4, 280 },
{ "grob_e", -121.4, -121.0, 294 },
{ "grob_c", -124.1, -125.0, 311 },
{ "grob_b", -127.9, -128.0, 331 },
{ "grob_e", -151.5, -118.8, 73 },
{ "grob_a", -151.5, -109.2, 106 },
{ "grob_d", -149.4, -104.9, 122 },
{ "grob_e", -146.1, -101.3, 141 },
{ "grob_b", -141.9, -98.9, 157 },
{ "grob_d", -132.4, -98.2, 190 },
{ "grob_c", -127.9, -100.0, 212 },
{ "grob_d", -124.1, -103.0, 229 },
{ "grob_c", -121.4, -107.0, 244 },
{ "grob_d", -120.0, -111.6, 261 },
{ "grob_b", -114.2, -114.0, 269 },
{ "grob_e", -114.7, -118.7, 285 },
{ "grob_c", -116.2, -123.2, 297 },
{ "grob_a", -118.6, -127.2, 308 },
{ "grob_d", -154.7, -125.2, 61 },
{ "grob_b", -157.7, -111.6, 98 },
{ "grob_d", -156.7, -107.0, 108 },
{ "grob_e", -154.7, -102.8, 121 },
{ "grob_b", -151.8, -99.0, 136 },
{ "grob_d", -148.2, -96.0, 147 },
{ "grob_b", -121.9, -97.4, 219 },
{ "grob_d", -118.6, -100.8, 235 },
{ "grob_e", -116.2, -104.8, 244 },
{ "grob_a", -114.7, -109.3, 256 },
{ "grob_e", -108.7, -116.4, 278 },
{ "grob_a", -109.5, -121.1, 282 },
{ "grob_b", -111.2, -125.6, 294 },
{ "grob_d", -163.3, -111.6, 95 },
{ "grob_a", -162.5, -106.9, 106 },
{ "grob_e", -160.8, -102.4, 112 },
{ "grob_c", -158.4, -98.3, 127 },
{ "grob_d", -113.6, -98.3, 234 },
{ "grob_c", -111.2, -102.4, 246 },
{ "grob_e", -109.5, -106.9, 254 },
{ "grob_c", -108.7, -111.6, 267 },
{ "grob_a", -103.4, -114.0, 269 },
{ "grob_e", -103.7, -118.7, 279 },
{ "grob_a", -168.5, -116.4, 87 },
{ "grob_e", -168.5, -111.6, 94 },
{ "grob_b", -167.8, -106.9, 100 },
{ "grob_a", -166.4, -102.4, 108 },
{ "grob_e", -104.8, -104.6, 256 },
{ "grob_c", -103.7, -109.3, 259 },
```

## Uwagi
- Ścieżki (żwir) maluje teren: v1 brama → kruk → krypta, v2 brama → jeleń → kolumbarium (`uklad.PATHS`, `PLAZA`); żadne dwie się nie
  przecinają, żeby z góry nie wyszedł krzyż.
- Groby mają po 6–10 siatek, czyli ok. 500 MeshPart na cmentarz: poziom `detail` (tylko blisko kamery) jak dziś.
- Kraty: same pionowe pręty kończące się na płycie dołu i na górnej listwie. Okna krypty bez szczeblin.
