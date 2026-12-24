# miasto.rynek-zycie2 (R28): trzy żywe sceny na Rynek, wersja v2

v2 po krytyce (pudełka, pivoty, nazwy siatek i kolory jak w v1; zmienione tylko 2 wiersze kolizji, oznaczone `-- v2`).

Budowa: `python3 build.py [--only bard,flowers,cider] [--render bard_1,bard_1d,...] [--samples 24] [--no-glb]` (`d` = dzień), potem
`karta.py` = montaże. Zestaw brył i paleta z `../rynek-zycie/build.py`, tło renderów z `../rynek-zycie/scena.py`.

- **bard**: ośmiokątny podest ze starych desek (wys. 1.1, jeden stopień), namiotowy dach granat/kość słoniowa z falbaną na 4 słupach,
  rozsunięta kotara ze złotą lamówką 0.3, 4 ciemniejsze deski i jedna wyszczerbiona, lutnia na stojaku, stołek na dywanie, bęben, kosz ze zwojami, skrzynka z monetami, 4 lampiony (2 przy słupach, 2 na
  brzegu podestu), półkole 4 ław, przejście środkiem 4.1 studa.
- **flowers**: trzy stopnie z 11 wiadrami i donicami (tulipany, łubiny, żółte gwiazdy, kremowe stokrotki; każdy kwiat na łodydze), wózek
  na dwóch kołach pełen kwiatów, dyszlem do przodu, z dala od słupa, ciemna mosiężna konewka, kosz ciętych kwiatów, markiza zieleń/kość, 2 lampiony przy słupach.
- **cider**: leżąca beczka 6.4 studa na wozie z kranem nad ladą, złote jabłko (lada i oba dna), 3 beczki-stoliki, 11 małych drewnianych kufli, 2 ławy, stos
  6 beczułek, skrzynia jabłek, daszek ochra/kość, lampion na ladzie i drugi na półce prawego słupa. Dojście do lady od frontu, x −0.9..1.6.

## Budżet i wymiary (Blender: x w prawo, y w głąb, front −Y, z w górę; pivot (0, 0, 0) na gruncie; 1 = 1 stud)
| plik | korzeń | trójkąty | siatki | x | y | wys. |
|---|---|---|---|---|---|---|
| v2_bard.glb | city_rynek_bard_01 | 2872 / 3500 | 8 / 8 | −8.24..8.17 | −6.33..6.89 | 13.90 |
| v2_flowers.glb | city_rynek_flowers_01 | 3419 / 3500 | 8 / 8 | −6.86..6.85 | −4.07..4.15 | 9.60 |
| v2_cider.glb | city_rynek_cider_01 | 3482 / 3500 | 8 / 8 | −7.43..7.54 | −5.56..5.35 | 9.58 |

Bez tekstur, 0 PointLight. Każdy GLB ma już znacznik `<nazwa>__ref` (sześcian 1 stud, środek 0.5 nad pivotem); trójkąty i siatki
podane bez niego. Przy eksporcie przez `tools/kit/town_models.py` znacznika nie dodawać drugi raz.

## Furniture.luau → KINDS (x odwrócone jak w pozostałych wpisach)
```lua
	bard = { box = { -8.17, 8.24, -6.33, 6.89 }, r = 8.8, model = "city_rynek_bard_01" },
	flowerShop = { box = { -6.85, 6.86, -4.07, 4.15 }, r = 7.4, model = "city_rynek_flowers_01" },
	ciderWagon = { box = { -7.54, 7.43, -5.56, 5.35 }, r = 8.2, model = "city_rynek_cider_01" },
```

## Furniture.luau → SCENES (układ Blendera: x, y, z, sx, sy, sz, obrót wokół z; światło: x, y, z, zasięg, jasność)
```lua
	bard = {
		boxes = {
			-- the octagon of the stage out of three slabs, its step
			{ 0, 1.75, 0.55, 8.6, 3.6, 1.1, 0 },
			{ 0, 1.75, 0.55, 3.6, 8.6, 1.1, 0 },
			{ 0, 1.75, 0.55, 6.2, 6.2, 1.1, 0 },
			{ 0, -2.98, 0.28, 3.4, 1, 0.56, 0 },
			{ -2.72, -0.97, 4.7, 0.6, 0.6, 7.2, 0 },
			{ 2.72, -0.97, 4.7, 0.6, 0.6, 7.2, 0 },
			{ -2.72, 4.47, 4.7, 0.6, 0.6, 7.2, 0 },
			{ 2.72, 4.47, 4.7, 0.6, 0.6, 7.2, 0 },
			{ 2, 0.75, 1.95, 1.9, 1.9, 1.7, 0 },
			-- the listeners' benches: free ways of 4.1 in the middle and 1.4 between the pairs
			{ -7.09, -1.12, 0.74, 3.4, 1.15, 1.48, -68 },
			{ -3.83, -4.88, 0.74, 3.4, 1.15, 1.48, -30 },
			{ 3.83, -4.88, 0.74, 3.5, 1.15, 1.48, 30 },
			{ 7.09, -1.12, 0.74, 3.3, 1.15, 1.48, 68 },
		},
		lights = { { 0, -1.9, 5.4, 18, 1 } },
	},
	flowerShop = {
		boxes = {
			{ -1.6, -0.25, 0.43, 7.6, 1.4, 0.85, 0 },
			{ -1.6, 1.15, 0.9, 7.6, 1.4, 1.8, 0 },
			{ -1.6, 2.55, 1.38, 7.6, 1.4, 2.75, 0 },
			{ -1.6, 3.55, 2.05, 8.7, 0.4, 4.1, 0 },
			{ -5.95, -1.55, 3.6, 0.5, 0.5, 7.2, 0 },
			{ 2.75, -1.55, 3.6, 0.5, 0.5, 7.2, 0 },
			{ -5.95, 3.55, 4.65, 0.5, 0.5, 9.3, 0 },
			{ 2.75, 3.55, 4.65, 0.5, 0.5, 9.3, 0 },
			{ -5.7, -2.95, 1, 1.4, 1.4, 2, 0 },
			{ 4.94, -1.15, 1.3, 3.3, 3.2, 2.6, 112 }, -- v2
			{ -2, -3, 0.35, 2, 1.4, 0.7, 11 },
		},
		lights = { { -1.6, -2.6, 5.2, 16, 1 } },
	},
	ciderWagon = {
		boxes = {
			{ -0.7, 2.35, 3.35, 7.6, 4.4, 6.7, 0 },
			{ -5.6, 2.35, 0.7, 2.3, 2, 1.4, 0 },
			{ -0.7, -0.6, 1.53, 6.2, 1.5, 3.05, 0 },
			{ -4.95, -1.75, 3.7, 0.5, 0.5, 7.4, 0 },
			{ 3.55, -1.75, 3.7, 0.5, 0.5, 7.4, 0 },
			{ -4.95, 4.85, 4.65, 0.5, 0.5, 9.3, 0 },
			{ 3.55, 4.85, 4.65, 0.5, 0.5, 9.3, 0 },
			{ -6.05, -3.2, 1.6, 2.2, 2.2, 3.2, 0 },
			{ 3, -3.5, 1.6, 2.2, 2.2, 3.2, 0 },
			{ 6, -1.6, 1.6, 2.2, 2.2, 3.2, 0 },
			{ -2.5, -4.84, 0.75, 3.1, 1.15, 1.5, 6 }, -- v2
			{ 5.7, -4.8, 0.75, 3.5, 1.15, 1.5, -6 },
			{ 5.75, 2.2, 1.5, 3.6, 1.9, 3, 0 },
			{ -6.5, 0.45, 0.7, 1.8, 1.6, 1.4, 7 },
		},
		lights = { { 1.45, -1, 4.2, 16, 1 } },
	},
```
Dachy, falbany, lampiony, lutnia, stołek, konewka i dyszelki wózka bez kolizji. Miejsce grajka (gdyby miał być NPC): (−0.1, 1.7), stopy na 1.1,
twarzą do −Y.

## Kit.luau
```lua
	["prop:streetBard"] = filler("city_rynek_bard_01", 13.9, { 0.035, 0.28 }, 0),
	["prop:streetFlowerShop"] = filler("city_rynek_flowers_01", 9.62, { 0.005, 0.04 }, 0.0019),
	["prop:streetCiderWagon"] = filler("city_rynek_cider_01", 9.58, { -0.055, -0.105 }, 0),
```

## KitColors.luau
```lua
	city_rynek_bard_01 = table.freeze({ -- rynek-zycie2 v2_bard.glb
		ryz_bard_belki = "#3B2A1F",
		ryz_bard_bordo = "#6C3830",
		ryz_bard_deski = "#6A5139",
		ryz_bard_deski_stare = "#4F3E2F",
		ryz_bard_granat = "#1E2A44",
		ryz_bard_okna = "#FFB35C",
		ryz_bard_plotno = "#B9AC8E",
		ryz_bard_zloto = "#C9A050",
	}),
	city_rynek_cider_01 = table.freeze({ -- rynek-zycie2 v2_cider.glb
		ryz_cider_belki = "#3B2A1F",
		ryz_cider_deski = "#6A5139",
		ryz_cider_deski_stare = "#4F3E2F",
		ryz_cider_ochra = "#8A6234",
		ryz_cider_okna = "#FFB35C",
		ryz_cider_plotno = "#B9AC8E",
		ryz_cider_zelazo = "#1E1E22",
		ryz_cider_zloto = "#C9A050",
	}),
	city_rynek_flowers_01 = table.freeze({ -- rynek-zycie2 v2_flowers.glb
		ryz_flowers_belki = "#3B2A1F",
		ryz_flowers_deski = "#6A5139",
		ryz_flowers_glina = "#8E4438",
		ryz_flowers_okna = "#FFB35C",
		ryz_flowers_plotno = "#B9AC8E",
		ryz_flowers_wrzos = "#604A74",
		ryz_flowers_zielen = "#3A5638",
		ryz_flowers_zolte = "#A28337",
	}),
```
Materiały: belki Wood; deski, deski_stare WoodPlanks; plotno, granat, bordo, zielen, ochra Fabric; zloto, zolte, zelazo, glina, wrzos
SmoothPlastic; okna Neon.

## tools/kit/town_models.py
```python
    'city_rynek_bard_01': 'rynek-zycie2 v2_bard.glb',
    'city_rynek_flowers_01': 'rynek-zycie2 v2_flowers.glb',
    'city_rynek_cider_01': 'rynek-zycie2 v2_cider.glb',
```

## Treść
Bez krzyży (koła po 7 szprych, deski na zakład bez prześwitów, sznury bębna w zygzak, gwiazdy o 5 płatkach), bez kształtu szubienicy (każdy dach na
4 słupach z zastrzałami; lampiony przy słupie na półce albo stojące), nic nie wisi w powietrzu.
