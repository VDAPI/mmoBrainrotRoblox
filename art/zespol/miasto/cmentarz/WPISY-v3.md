# miasto.cmentarz v3 (R18): wpisy modeli v3 (układ zastąpiony przez v4, WPISY.md)

`python3 build.py export` (GLB v1–v3, `budzet.txt`, próba końców muru i spoin), `python3 uklad.py` (próba rozmieszczenia),
`python3 build.py render v3 1,2,3,4,5,6 28`, `python3 karta.py v3`.

**v3 „Pod okiem kruka”** = brama, krypta, kruk, 5 nagrobków i rzędy z v1 + mur z niszami na urny z v2. Do importu idzie v3; v1 i v2
zostają jako GLB, a ich wpisy (`KitColors`, `Kit`, rozmieszczenie) są w commicie 826e211b7 tego pliku.

Zmiany względem v1: kamień o dwa tony ciemniejszy, półkola mchu zdjęte, zacieki pod czapami filarów, daszkiem muru i okapem krypty;
krypta z łukami półokrągłymi, drzwi otwarte pod 45° (zawias z prawej, szczelina od strony ścieżki), w środku świece i rozświetlona
ściana; znicze tylko na 3 z 5 typów (a, c, d; 14 z 50 grobów ciemnych); jodła na głazie z 3 pięter, o ton ciemniejsza od skały;
groby po 6 siatek; belki poprzeczne bramy schowane w podłużnych; stela pod stromym kapturem zwężającym się ku górze.

Rendery: `_1` całość, `_2` brama, `_3` groby i kruk, `_4` od tyłu z góry, `_5` krypta, `_6` nisze w murze.

## Modele
Front = Blender −Y = +Z w grze. Pivot = środek podstawy na ziemi (z 0), niżej tylko fundament. Bez tekstur.

| v3 | Trójkąty (limit) | Siatki | X | Y | Z |
|---|---|---|---|---|---|
| `v3_brama.glb` | 1180 (1200) | 12 | -6.52..6.52 | -3.03..3.87 | -0.60..13.49 |
| `v3_mur.glb` | 243 (250) | 8 | -5.00..5.00 | -0.84..0.84 | -0.60..2.60 |
| `v3_naroznik.glb` | 116 (250) | 6 | -1.06..1.06 | -1.06..1.06 | -0.60..3.75 |
| `v3_krypta.glb` | 2194 (2200) | 18 | -4.72..4.72 | -5.00..4.80 | -0.60..13.57 |
| `v3_grob_a.glb` | 218 (220) | 6 | -1.00..1.00 | -1.76..1.77 | -0.30..2.62 |
| `v3_grob_b.glb` | 217 (220) | 6 | -0.93..1.11 | -1.75..1.75 | -0.30..2.84 |
| `v3_grob_c.glb` | 208 (220) | 6 | -1.13..1.09 | -1.80..1.99 | -0.33..2.78 |
| `v3_grob_d.glb` | 219 (220) | 6 | -1.04..1.09 | -1.90..1.81 | -0.20..2.21 |
| `v3_grob_e.glb` | 202 (220) | 6 | -0.96..0.86 | -1.73..1.84 | -0.33..3.14 |
| `v3_aniol.glb` | 1490 (1500) | 12 | -2.89..2.87 | -2.91..3.26 | -0.40..9.63 |

- Brama: przejście 6,4 między filarami (z cokołami 6,16), w świetle min. 8 wysokości na szerokości 6. Mur dochodzi do x ±6,4.
- Mur: korpus x −5..5, oba końce mają te same przekroje i materiały (`seam()`), bez zakładki. Nisze są po stronie +Y, więc +Y
  musi patrzeć do środka cmentarza (lista niżej już tak obraca).
- `naroznik` jest dodatkiem spoza briefu: słupek w warstwach muru zamyka styk dwóch murów pod kątem prostym.
- Kolizja: proste pudła generatora (filary, mur, krypta, cokół, płyty); kwiaty, znicze i kopczyki bez kolizji.
- 0 PointLight. Świecą `cme_ogien` i `cme_blask` (ściana wewnątrz krypty; oba Neon). Poświata w renderach to zastępstwo bloomu.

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
["prop:graveGate"] = grave("city_grave_gate_03", 14.09, 0.0426, { 0.000, 0.420 }),
["prop:graveWall"] = grave("city_grave_wall_03", 3.20, 0.1875, { 0.000, 0.000 }, 1),
["prop:graveCorner"] = grave("city_grave_corner_03", 4.35, 0.1379, { 0.000, 0.000 }),
["prop:graveCrypt"] = grave("city_grave_crypt_03", 14.17, 0.0423, { 0.000, -0.100 }),
["prop:graveA"] = grave("city_grave_a_03", 2.92, 0.1027, { 0.000, 0.005 }),
["prop:graveB"] = grave("city_grave_b_03", 3.14, 0.0955, { -0.090, 0.000 }),
["prop:graveC"] = grave("city_grave_c_03", 3.11, 0.1061, { 0.020, 0.095 }),
["prop:graveD"] = grave("city_grave_d_03", 2.41, 0.0830, { -0.025, -0.045 }),
["prop:graveE"] = grave("city_grave_e_03", 3.47, 0.0951, { 0.050, 0.055 }),
["prop:graveWatcher"] = grave("city_grave_watcher_03", 10.03, 0.0399, { 0.010, 0.175 }),
```
Mur: slot rozciągany do długości `span` z listy (skala 0,99–1,03).
Dzisiejsze pudła `prop:graveStele` i `prop:graveWood` w `Props.cemetery` rysują krzyże (słupek i ramię): do usunięcia
razem z modelami `common_gravestele_01` / `common_gravewood_01` na tym cmentarzu.

`tools/kit/town_models.py`: `'city_grave_…_03': 'cmentarz v3_….glb'` według nazw wyżej.

## `Data/KitColors.luau`
Siatki `cme_<materiał>__<Roblox>`; te same kolory w każdym modelu, w którym materiał występuje:
```lua
cme_blask = "#9A5520", -- Neon
cme_dach = "#343B47", -- Slate
cme_dach2 = "#424A58", -- Slate
cme_deski = "#2E2017", -- WoodPlanks
cme_drewno = "#3B2A1F", -- Wood
cme_drewno2 = "#4D3A2B", -- Wood
cme_fuga = "#35332F", -- Slate
cme_gont = "#46362B", -- WoodPlanks
cme_gont2 = "#584534", -- WoodPlanks
cme_k_cokol = "#3A3732", -- Slate
cme_k_dark = "#504D47", -- Slate
cme_k_light = "#827D72", -- Slate
cme_k_mid = "#6F6B63", -- Slate
cme_kwiat = "#A8483F", -- SmoothPlastic
cme_kwiat2 = "#D9CDB2", -- SmoothPlastic
cme_kwiat3 = "#7C6B9E", -- SmoothPlastic
cme_mech = "#3F6136", -- Grass
cme_metal = "#1E1E22", -- SmoothPlastic
cme_ogien = "#FFB35C", -- Neon
cme_otwor = "#12110F", -- Slate
cme_posag = "#4C525B", -- Slate
cme_posag2 = "#5F666F", -- Slate
cme_trawa = "#46603A", -- Grass
cme_ziemia = "#4E4234", -- Ground
cme_zloto = "#C9A050", -- SmoothPlastic
```

## Rozmieszczenie na `cemetery` (−172,−132 / −100,−132 / −100,−92 / −172,−92)
Brama w połowie krawędzi z = −92 (najbliższa świątyni przy −128, −23), krypta w narożniku −172, −132.
Pozycje `{ model, x, z, ry }` w świecie gry, `span` = długość odcinka muru. Sprawdzone: odcinki muru stykają się dokładnie ze sobą,
z bramą i z narożnikami, groby na siebie nie wchodzą i mieszczą się w murze. `cis` = dzisiejsze drzewo `tree:yew`.
Teren w generatorze bierze się z `ground(x, z)`; próba zakłada równą działkę.

### v3: 50 grobów (a 10, b 7, c 12, d 14, e 7), 21 odcinków muru, 4 cisy; puste miejsca w rzędach są celowe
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
{ "grob_a", -146.4, -97.5, 2 },
{ "grob_e", -150.5, -97.7, 358 },
{ "grob_a", -155.3, -97.6, 1 },
{ "grob_b", -130.1, -97.4, 1 },
{ "grob_a", -125.7, -97.6, 1 },
{ "grob_e", -121.4, -97.1, 0 },
{ "grob_a", -116.6, -97.2, 1 },
{ "grob_c", -112.3, -97.2, 358 },
{ "grob_e", -141.7, -102.8, 359 },
{ "grob_c", -146.1, -103.0, 0 },
{ "grob_a", -150.9, -102.6, 357 },
{ "grob_c", -159.8, -103.1, 1 },
{ "grob_a", -163.9, -103.0, 1 },
{ "grob_d", -168.5, -103.1, 357 },
{ "grob_b", -130.1, -103.1, 0 },
{ "grob_d", -125.6, -102.6, 359 },
{ "grob_c", -121.4, -102.7, 2 },
{ "grob_e", -117.1, -102.7, 3 },
{ "grob_c", -112.5, -102.5, 4 },
{ "grob_d", -103.7, -102.6, 2 },
{ "grob_c", -141.7, -108.1, 0 },
{ "grob_c", -150.5, -108.4, 359 },
{ "grob_d", -155.2, -108.3, 0 },
{ "grob_b", -159.7, -108.5, 3 },
{ "grob_d", -164.3, -108.0, 2 },
{ "grob_d", -125.6, -108.4, 4 },
{ "grob_c", -121.3, -108.5, 358 },
{ "grob_d", -117.1, -108.4, 2 },
{ "grob_e", -112.2, -107.9, 358 },
{ "grob_a", -107.9, -107.9, 359 },
{ "grob_c", -103.4, -108.5, 2 },
{ "grob_d", -164.1, -113.3, 3 },
{ "grob_a", -168.3, -113.4, 3 },
{ "grob_d", -121.0, -113.4, 4 },
{ "grob_c", -117.1, -113.5, 0 },
{ "grob_d", -107.8, -113.9, 1 },
{ "grob_b", -103.5, -113.3, 1 },
{ "grob_d", -146.5, -119.1, 2 },
{ "grob_a", -150.6, -119.3, 358 },
{ "grob_d", -125.9, -118.9, 1 },
{ "grob_c", -121.1, -119.2, 1 },
{ "grob_b", -117.0, -119.5, 358 },
{ "grob_d", -112.1, -118.9, 1 },
{ "grob_c", -103.7, -119.5, 4 },
{ "grob_b", -142.0, -125.3, 3 },
{ "grob_e", -146.0, -125.1, 0 },
{ "grob_d", -130.0, -125.3, 356 },
{ "grob_e", -121.0, -125.3, 357 },
{ "grob_a", -112.4, -125.7, 3 },
```

## Uwagi
- Ścieżki (żwir) maluje teren: brama → kruk → krypta (`uklad.PATHS`, `PLAZA`); żadne dwie się nie przecinają, żeby z góry nie
  wyszedł krzyż.
- Cały cmentarz to 534 MeshPart (groby 300): poziom `detail` (tylko blisko kamery) jak dziś.
- Kraty: same pionowe pręty kończące się na płycie dołu i na górnej listwie. Okna krypty bez szczeblin.
