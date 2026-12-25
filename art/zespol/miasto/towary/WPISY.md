# miasto.towary: cztery wystawki kupców pod oknami głównych ulic, wersja v2

Budowa: `OUT=<folder> python3 build.py [--only cloth,...] [--render razem_1,cloth_1d,...] [--samples 14] [--no-glb]` (`d` = dzień).
Bryły i paleta z `../rynek-zycie/build.py`, sprawdzanie i mur renderu z `../przy-drzwiach/`.

**Ściana domu = płaszczyzna y = +1.1 w każdym zestawie** (pivot (0, 0, 0) na gruncie, front −Y), jak w `przy-drzwiach`: `Doors.BACK` 1.1 pasuje
bez zmian. Tył nie ma ścianek od strony muru: nie stawiać wolno. Wysokość do 2.3, więc zestaw nadaje się pod okno (jak `LOW`).

| plik | korzeń | trójkąty | siatki = materiały | x | y | wys. |
|---|---|---|---|---|---|---|
| v2_cloth.glb | city_wares_cloth_01 | 1166 / 1200 | 6 / 6 | -2.26..2.26 | -0.82..1.08 | 2.24 |
| v2_veg.glb | city_wares_veg_01 | 1091 / 1200 | 6 / 6 | -2.30..2.23 | -0.78..1.00 | 2.03 |
| v2_pottery.glb | city_wares_pottery_01 | 1183 / 1200 | 5 / 6 | -2.24..2.28 | -0.85..1.05 | 2.28 |
| v2_spices.glb | city_wares_spices_01 | 1101 / 1200 | 6 / 6 | -2.28..2.37 | -0.94..1.15 | 2.22 |

Limit: 1200 trójkątów, 6 materiałów, 4.6 × 2.0 × 2.3. Bez tekstur i świateł. Znacznik `<nazwa>__ref` (1 stud) jest w GLB, liczby podane bez niego.

- cloth: lada, piramida sześciu bel, czerwona bela rozwinięta przez krawędź, kosz stojących bel, dwie bele pod ladą.
- veg: skośny stół, skrzynki kapusty, jabłek, marchwi, rzepy i dynia, kosz jabłek na ziemi.
- pottery: półka w dwóch stopniach, dzbany, talerz, misy, wielki dzban z uchami na ziemi.
- spices: worki kurkumy, papryki i lawendy, skrzynia z wagą (szalki NAD ramieniem), trzy pęki ziół i pęk leżący.

## Bryły kolizji: Doors.luau → BOXES (układ Blendera: x, y, z, sx, sy, sz)
```lua
	cloth = { { -0.62, 0.23, 0.56, 3.28, 1.64, 1.12 }, { -0.62, 0.35, 1.45, 3.2, 1.4, 0.66 }, { 1.66, 0.28, 0.95, 1.2, 1.2, 1.9 } },
	veg = { { -0.66, 0.15, 0.75, 3.2, 1.7, 1.5 }, { 1.62, -0.12, 0.5, 1.25, 1.25, 1.0 } },
	pottery = { { -0.65, -0.25, 0.37, 3.18, 1.1, 0.74 }, { -0.65, 0.62, 0.95, 3.14, 0.9, 1.9 }, { 1.63, 0.18, 0.87, 1.25, 1.25, 1.74 } },
	spices = { { -0.95, 0.05, 0.6, 2.6, 1.9, 1.2 }, { 1.42, 0.36, 0.55, 1.64, 1.3, 1.1 } },
```

## Furniture.luau → KINDS (x odwrócone), jeśli stawiane tą drogą
```lua
	waresCloth = { box = { -2.26, 2.26, -0.82, 1.1 }, r = 2.6, model = "city_wares_cloth_01" },
	waresVeg = { box = { -2.23, 2.30, -0.78, 1.1 }, r = 2.6, model = "city_wares_veg_01" },
	waresPottery = { box = { -2.28, 2.24, -0.85, 1.1 }, r = 2.6, model = "city_wares_pottery_01" },
	waresSpices = { box = { -2.29, 2.26, -0.91, 1.1 }, r = 2.6, model = "city_wares_spices_01" },
```

## Kit.luau
```lua
	["prop:waresCloth"] = filler("city_wares_cloth_01", 2.24, { -0.003, 0.131 }, 0),
	["prop:waresVeg"] = filler("city_wares_veg_01", 2.03, { 0.035, 0.112 }, 0),
	["prop:waresPottery"] = filler("city_wares_pottery_01", 2.28, { -0.022, 0.101 }, 0),
	["prop:waresSpices"] = filler("city_wares_spices_01", 2.22, { -0.048, 0.104 }, 0),
```

## KitColors.luau
```lua
	city_wares_cloth_01 = table.freeze({ -- towary v2_cloth.glb
		twr_cloth_czerwien = "#843F37",
		twr_cloth_deski = "#6A5139",
		twr_cloth_granat = "#2A3448",
		twr_cloth_krem = "#C2B596",
		twr_cloth_ochra = "#A08340",
		twr_cloth_zielen = "#4A6644",
	}),
	city_wares_veg_01 = table.freeze({ -- towary v2_veg.glb
		twr_veg_belki = "#3B2A1F",
		twr_veg_deski = "#6A5139",
		twr_veg_dynia = "#A5632E",
		twr_veg_jablka = "#8C3A33",
		twr_veg_rzepa = "#C2B08C",
		twr_veg_zielenina = "#5F7F48",
	}),
	city_wares_pottery_01 = table.freeze({ -- towary v2_pottery.glb
		twr_pottery_belki = "#3B2A1F",
		twr_pottery_deski = "#6A5139",
		twr_pottery_glina = "#96583F",
		twr_pottery_kremowa = "#C2B596",
		twr_pottery_szkliwo = "#3F6468",
	}),
	city_wares_spices_01 = table.freeze({ -- towary v2_spices.glb
		twr_spices_deski = "#6A5139",
		twr_spices_kurkuma = "#A17F3A",
		twr_spices_lawenda = "#6B5688",
		twr_spices_lisc = "#46683A",
		twr_spices_papryka = "#7E392C",
		twr_spices_worek = "#8F8267",
	}),
```
Materiały Roblox są w nazwie siatki po `__`.

## tools/kit/town_models.py
```python
    'city_wares_cloth_01': 'towary v2_cloth.glb',
    'city_wares_veg_01': 'towary v2_veg.glb',
    'city_wares_pottery_01': 'towary v2_pottery.glb',
    'city_wares_spices_01': 'towary v2_spices.glb',
```

v2 (po krytyku, 4,0): worki nie wchodzą w siebie ani w skrzynię, dwa z trzech pęków ziół leżą, na wadze odważniki, żebra dyni głębsze i gładkie, bela ochry leży na czerwonej.
