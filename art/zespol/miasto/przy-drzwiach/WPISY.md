# miasto.przy-drzwiach (R31 C): pięć tanich zestawów pod ścianę domu, wersja v2

Budowa: `python3 build.py [--only bench,...] [--render razem_1,razem_1d,chata_1d,bench_1,...] [--no-glb]` (`d` = dzień; rendery idą do `$OUT`,
nigdy do repo). Bryły i paleta z `../rynek-zycie/build.py`.

**Ściana domu = płaszczyzna y = +1.1 w każdym zestawie** (pivot (0, 0, 0) na gruncie, front −Y). W grze pivot stawiać 1.1 studa od lica
ściany (od cokołu, jeśli wystaje), przodem od ściany. Tył nie ma ścianek od strony muru: nie stawiać wolno.

| plik | korzeń | trójkąty | siatki | x | y | wys. |
|---|---|---|---|---|---|---|
| v2_bench.glb | city_door_bench_01 | 302 / 420 | 5 / 5 | −2.15..2.17 | −0.52..1.05 | 2.68 |
| v2_wood.glb | city_door_wood_01 | 331 / 420 | 5 / 5 | −2.28..2.21 | −1.09..1.07 | 2.81 |
| v2_pots.glb | city_door_pots_01 | 393 / 420 | 5 / 5 | −2.00..2.35 | −1.07..1.02 | 3.03 |
| v2_barrel.glb | city_door_barrel_01 | 336 / 420 | 5 / 5 | −2.20..2.03 | −0.84..1.08 | 4.31 (beczka z latarenką 3.7) |
| v2_crates.glb | city_door_crates_01 | 417 / 420 | 5 / 5 | −2.23..2.22 | −1.08..1.08 | 1.98 |

Bez tekstur i PointLight. Znacznik `<nazwa>__ref` (1 stud) już jest w GLB, liczby podane bez niego.

v1 → v2: koc zwisa z ławki (złożony w kostkę wyglądał jak książki), kubek; ćwiartki i szczapa zamiast samych okrągłych polan; pełniejsze pelargonie,
lawenda na łodyżkach; miotła z jasnej słomy (wyglądała jak łopata), ciemniejszy worek; marchew z nacią, kapusty i dynia od nowa (v1: 501 trójkątów).

## Furniture.luau → KINDS (x odwrócone)
```lua
	doorBench = { box = { -2.17, 2.15, -0.52, 1.1 }, r = 2.5, model = "city_door_bench_01" },
	doorWood = { box = { -2.21, 2.28, -1.09, 1.1 }, r = 2.6, model = "city_door_wood_01" },
	doorPots = { box = { -2.35, 2, -1.07, 1.1 }, r = 2.6, model = "city_door_pots_01" },
	doorBarrel = { box = { -2.03, 2.2, -0.84, 1.1 }, r = 2.5, model = "city_door_barrel_01" },
	doorCrates = { box = { -2.22, 2.23, -1.08, 1.1 }, r = 2.5, model = "city_door_crates_01" },
```

## Furniture.luau → SCENES (układ Blendera: x, y, z, sx, sy, sz, obrót wokół z; światło: x, y, z, zasięg, jasność)
Przy ok. 150 sztukach po 1–2 pudełka.
```lua
	doorBench = { boxes = { { 0, 0.4, 0.78, 4.3, 1.4, 1.56, 0 } }, lights = {} },
	doorWood = { boxes = { { -1, 0.15, 0.9, 2.4, 1.9, 1.8, 0 }, { 0.95, 0.3, 0.6, 1.3, 1.3, 1.2, 0 } }, lights = {} },
	doorPots = { boxes = { { -0.55, 0.3, 0.75, 2.9, 1.4, 1.5, 0 } }, lights = {} },
	doorBarrel = { boxes = { { -0.55, 0.13, 1.28, 1.8, 1.8, 2.56, 0 }, { 1.2, 0.2, 0.8, 1.5, 1.4, 1.6, 0 } }, lights = {} },
	doorCrates = { boxes = { { -1.15, 0.03, 0.46, 2.05, 2.1, 0.92, 0 }, { -1.13, 0.55, 1.3, 1.95, 1.05, 0.78, 0 } }, lights = {} },
```
Latarenka świeci samym Neonem. Światło tylko tam, gdzie zestaw stoi z dala od latarni przy drzwiach: `{ -0.55, -0.3, 3.2, 9, 0.7 }`.

## Kit.luau
```lua
	["prop:streetDoorBench"] = filler("city_door_bench_01", 2.68, { -0.01, 0.268 }, 0),
	["prop:streetDoorWood"] = filler("city_door_wood_01", 2.82, { 0.037, -0.011 }, 0.002),
	["prop:streetDoorPots"] = filler("city_door_pots_01", 3.03, { -0.176, -0.025 }, 0),
	["prop:streetDoorBarrel"] = filler("city_door_barrel_01", 4.31, { 0.087, 0.119 }, 0),
	["prop:streetDoorCrates"] = filler("city_door_crates_01", 1.98, { 0.006, 0 }, 0),
```

## KitColors.luau
```lua
	city_door_barrel_01 = table.freeze({ -- przy-drzwiach v2_barrel.glb
		pdz_barrel_belki = "#3B2A1F",
		pdz_barrel_deski = "#6A5139",
		pdz_barrel_okna = "#FFB35C",
		pdz_barrel_slomka = "#857A62",
		pdz_barrel_zelazo = "#1E1E22",
	}),
	city_door_bench_01 = table.freeze({ -- przy-drzwiach v2_bench.glb
		pdz_bench_belki = "#3B2A1F",
		pdz_bench_deski = "#6A5139",
		pdz_bench_glina = "#85523F",
		pdz_bench_lupek = "#2F4652",
		pdz_bench_plotno = "#B9AC8E",
	}),
	city_door_crates_01 = table.freeze({ -- przy-drzwiach v2_crates.glb
		pdz_crates_belki = "#3B2A1F",
		pdz_crates_deski = "#6A5139",
		pdz_crates_dynia = "#9C5F2E",
		pdz_crates_jablka = "#8C3A33",
		pdz_crates_lisc = "#46683A",
	}),
	city_door_pots_01 = table.freeze({ -- przy-drzwiach v2_pots.glb
		pdz_pots_glina = "#85523F",
		pdz_pots_kwiaty = "#B5524A",
		pdz_pots_lisc = "#46683A",
		pdz_pots_mosiadz = "#7D6238",
		pdz_pots_wrzos = "#6B5688",
	}),
	city_door_wood_01 = table.freeze({ -- przy-drzwiach v2_wood.glb
		pdz_wood_belki = "#3B2A1F",
		pdz_wood_deski = "#6A5139",
		pdz_wood_drewno = "#A08058",
		pdz_wood_woda = "#4C6470",
		pdz_wood_zelazo = "#1E1E22",
	}),
```
Materiały: belki, drewno Wood; deski WoodPlanks; plotno, lupek, slomka Fabric; lisc Grass; okna Neon; reszta SmoothPlastic.

## tools/kit/town_models.py
```python
    'city_door_bench_01': 'przy-drzwiach v2_bench.glb',
    'city_door_wood_01': 'przy-drzwiach v2_wood.glb',
    'city_door_pots_01': 'przy-drzwiach v2_pots.glb',
    'city_door_barrel_01': 'przy-drzwiach v2_barrel.glb',
    'city_door_crates_01': 'przy-drzwiach v2_crates.glb',
```
