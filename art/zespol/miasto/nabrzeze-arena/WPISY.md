# miasto.nabrzeze-arena (R31, zestaw B): rybacki kąt, stragan przed areną, ścianka z tarczami, wersja v2

Budowa: `python3 build.py [--only market|stall|shields] [--render market_1,market_1d,...] [--samples 16] [--no-glb]` (`d` = dzień; przy
renderze jeden model naraz, `OUT=katalog`). Zestaw brył i paleta z `../rynek-zycie/build.py` i `../rynek-zycie2/build.py`. Render ukrywa
ściany widziane od tyłu, jak Roblox.

- **market**: sieć z czerwonymi pławikami na 3 niskich palach, mewa, lampion na środkowym palu, lada z desek na 2 beczkach z rybami, kosz ryb i
  zwój liny przed siecią, 2 skrzynie i beczka, 2 wiosła z czerwonymi piórami oparte o skrzynie. Tył (+Y) do wody.
- **stall**: markiza czerwień/kość, lada z kuflami, 3 małe tarcze i czerwony obrus z koroną, 3 duże tarcze na ścianie, beczka z 6 drewnianymi
  mieczami (rękojeścią w dół), tablica zakładów (korona, księżyc, pazury) z kreskami, 2 ławy, 2 lampiony, 2 proporce, z tyłu beczułki i skrzynia.
- **shields**: ścianka z ciosów ze stopniowaną koroną, 5 różnych tarcz, tabliczka z 5 rombami, misy ognia na 2 filarach, z tyłu
  czerwony gobelin z koroną.

v2 po krytyce v1: lada zasłaniała sieć, więc sieć stoi sama po lewej i jest gęstsza; zwój liny nie wygląda już jak stos talerzy; stragan mieści się w
12 studach, tablica zakładów większa i odsłonięta; miecze mają jelce przy krawędzi beczki; pazury granatowe i ciemne zamiast czerwonych (nie kojarzą
się z krwią); tabliczka i gobelin na ściance.

## Budżet i wymiary (Blender: x w prawo, y w głąb, front −Y, z w górę; pivot (0, 0, 0) na gruncie; 1 = 1 stud)
| plik | korzeń | trójkąty | siatki | x | y | wys. |
|---|---|---|---|---|---|---|
| v2_market.glb | city_quay_market_01 | 2578 / 2600 | 8 | −5.96..5.95 | −2.01..2.85 | 5.94 |
| v2_stall.glb | city_arena_stall_01 | 2565 / 2800 | 8 | −5.90..5.98 | −3.89..3.97 | 10.90 (dach 8.8, reszta to proporce) |
| v2_shields.glb | city_arena_shields_01 | 1330 / 1600 | 9 | −4.52..4.50 | −1.19..0.98 | 5.34 (z płomieniem) |

Bez tekstur, 0 PointLight. Każdy GLB ma już znacznik `<nazwa>__ref` (sześcian 1 stud, środek 0.5 nad pivotem); trójkąty i siatki
podane bez niego. Przy eksporcie przez `tools/kit/town_models.py` znacznika nie dodawać drugi raz.

## Furniture.luau → KINDS (x odwrócone jak w pozostałych wpisach)
```lua
	quayMarket = { box = { -5.95, 5.96, -2.01, 2.85 }, r = 6.4, model = "city_quay_market_01" },
	arenaStall = { box = { -5.98, 5.9, -3.89, 3.97 }, r = 7.1, model = "city_arena_stall_01" },
	arenaShields = { box = { -4.5, 4.52, -1.19, 0.98 }, r = 4.7, model = "city_arena_shields_01" },
```

## Furniture.luau → SCENES (układ Blendera: x, y, z, sx, sy, sz, obrót wokół z; światło: x, y, z, zasięg, jasność)
```lua
	quayMarket = {
		boxes = {
			-- the net on its piles in two runs, the counter
			{ -3.7, 1.75, 2.35, 3.8, 0.7, 4.7, 10 },
			{ -0.5, 2.2, 2.35, 3.8, 0.7, 4.7, 3 },
			{ 2.05, -0.95, 1.38, 4.4, 1.9, 2.76, 0 },
			-- the crates with the oars, the cask, the basket of fish, the coil
			{ 5.05, 0.2, 1.55, 1.7, 2.2, 3.1, 0 },
			{ 3.35, 1.55, 1.25, 1.8, 1.8, 2.5, 0 },
			{ -4.35, -0.6, 0.55, 1.6, 1.6, 1.1, 0 },
			{ -1.55, -0.75, 0.4, 1.8, 1.8, 0.8, 0 },
		},
		lights = { { -2.2, 1.5, 5.4, 16, 1 } },
	},
	arenaStall = {
		boxes = {
			{ -2.12, -0.85, 1.5, 6, 1.5, 3, 0 },
			{ -2.12, 2.5, 3.2, 6.8, 0.4, 6.4, 0 },
			{ -5.45, -0.9, 3.5, 0.5, 0.5, 7, 0 },
			{ 1.2, -0.9, 3.5, 0.5, 0.5, 7, 0 },
			{ -5.45, 2.55, 4.25, 0.5, 0.5, 8.5, 0 },
			{ 1.2, 2.55, 4.25, 0.5, 0.5, 8.5, 0 },
			-- the cask of swords, the betting board, the benches, the stores behind
			{ 2.2, -1.75, 1.25, 1.8, 1.8, 2.5, 0 },
			{ 4.22, 0.5, 2.9, 3, 0.5, 5.8, -9 },
			{ -4.2, -3.1, 0.75, 3, 1.15, 1.5, 8 },
			{ 4.2, -2.95, 0.75, 3, 1.15, 1.5, -6 },
			{ -2.4, 3.3, 0.7, 5.4, 1.2, 1.4, 0 },
		},
		lights = { { -2.1, -2.1, 4.8, 18, 1 } },
	},
	arenaShields = {
		boxes = {
			{ 0, 0, 2.05, 6.6, 1.5, 4.1, 0 },
			{ -3.8, 0, 1.5, 1.4, 1.7, 3, 0 },
			{ 3.8, 0, 1.5, 1.4, 1.7, 3, 0 },
		},
		lights = { { -3.8, -0.8, 4.8, 14, 1 }, { 3.8, -0.8, 4.8, 14, 1 } },
	},
```
Markiza, daszek tablicy, proporce, wiosła, mewa, ryby, kufle, miecze i misy bez kolizji. Sprzedawca (gdyby miał być NPC): stragan (−2.1, 1.0), rybak
(2.0, 0.7), obaj stopami na 0, twarzą do −Y. Wolne dojście do lady straganu od frontu: x −2.6..1.2.

## Kit.luau
```lua
	["prop:streetQuayMarket"] = filler("city_quay_market_01", 5.94, { 0.005, 0.42 }, 0),
	["prop:streetArenaStall"] = filler("city_arena_stall_01", 10.9, { -0.04, 0.04 }, 0),
	["prop:streetArenaShields"] = filler("city_arena_shields_01", 5.34, { 0.01, -0.105 }, 0),
```

## KitColors.luau
```lua
	city_arena_shields_01 = table.freeze({ -- nabrzeze-arena v2_shields.glb
		nab_shields_granat = "#1E2A44",
		nab_shields_kamien = "#8E8C88",
		nab_shields_kamien_ciemny = "#5E5C59",
		nab_shields_okna = "#FFB35C",
		nab_shields_plotno = "#B9AC8E",
		nab_shields_szkarlat = "#8A3530",
		nab_shields_zar = "#D8702C",
		nab_shields_zelazo = "#1E1E22",
		nab_shields_zloto = "#C9A050",
	}),
	city_arena_stall_01 = table.freeze({ -- nabrzeze-arena v2_stall.glb
		nab_stall_belki = "#3B2A1F",
		nab_stall_deski = "#6A5139",
		nab_stall_deski_stare = "#4F3E2F",
		nab_stall_granat = "#1E2A44",
		nab_stall_okna = "#FFB35C",
		nab_stall_plotno = "#B9AC8E",
		nab_stall_szkarlat = "#8A3530",
		nab_stall_zloto = "#C9A050",
	}),
	city_quay_market_01 = table.freeze({ -- nabrzeze-arena v2_market.glb
		nab_market_belki = "#3B2A1F",
		nab_market_deski = "#6A5139",
		nab_market_deski_stare = "#4F3E2F",
		nab_market_okna = "#FFB35C",
		nab_market_plotno = "#B9AC8E",
		nab_market_ryba = "#8297A0",
		nab_market_siec = "#7F7355",
		nab_market_szkarlat = "#8A3530",
	}),
```
Materiały: belki Wood; deski, deski_stare WoodPlanks; plotno, szkarlat, granat, siec Fabric; kamien, kamien_ciemny Slate; zloto, zelazo, ryba
SmoothPlastic; okna, zar Neon.

## tools/kit/town_models.py
```python
    'city_quay_market_01': 'nabrzeze-arena v2_market.glb',
    'city_arena_stall_01': 'nabrzeze-arena v2_stall.glb',
    'city_arena_shields_01': 'nabrzeze-arena v2_shields.glb',
```

## Treść
Bez krzyży (jelce mieczy leżą na krawędzi beczki, rękojeści schowane, sieć w romby, skrzynie bez listew na krzyż), bez kształtu szubienicy (pale bez
belki, lampion stoi na palu albo na półce słupa), bez krwi; martwe zwierzęta to tylko ryby w koszach i na ladzie.
