# miasto.rynek-zycie3 (R31): teatrzyk, stara lipa, piekarz, wersja v2

Budowa: `python3 build.py [--only puppet,linden,baker] [--render puppet_1,puppet_1d,...] [--samples 16] [--no-glb]` (`d` = dzień, `_4` = z 40 studów;
`CULL=1` chowa ściany widziane od tyłu, jak Roblox; `OUT=katalog`). Zestaw brył i paleta z `../rynek-zycie/build.py` i `../rynek-zycie2/build.py`.

- **puppet**: wąska budka w pasy granat/kość, namiotowy daszek ze złotą gałką i proporcem, granatowy szczyt z maską, scena z księżycem i bordową
  kotarą, smok i rycerz z pasiastą kopią, 2 lampiony na ladzie, 3 niskie ławki, kosz z kukiełkami, konik na kiju oparty o róg.
- **linden**: korona z 6 brył w 2 zieleniach z kępkami liści, pień z odziomkiem i 4 konarami, donica z 2 warstw ciosów z czapą, ława dookoła,
  2 lampiony na krótkich sznurkach tuż pod koroną, stolik z planszą i 8 pionkami, 2 stołki.
- **baker**: kopuła z cegieł na cokole, łuk z klińców, żar i 2 polana, drewno pod piecem, komin, łopata; regał z bochnami niesie tył daszku ochra/kość,
  przód na 2 słupach; wielki precel nad okapem; lada z bochnami, preclami na pochyłej desce i lampionem; 2 worki mąki, kosz bagietek.

v1 → v2: księżyc i gwiazdy było widać jako czerń → tło bliżej, większe; rycerz tyłem i bez pióropusza → przyłbica, złoty pióropusz, jaśniejsza kopia;
kolce na koronie lipy → kępki leżące jak gont, korona pełniejsza, lampiony większe i bliżej liści, stolik ciemniejszy od ławy; żar w piecu zasłaniała
kopuła → głębia i świecące dno; precle odwrócone tyłem → deska do gracza; bochny bardziej płaskie; 2920 → 2591 trójkątów; odwrócone ściany usunięte.

## Budżet i wymiary (Blender: x w prawo, y w głąb, front −Y, z w górę; pivot (0, 0, 0) na gruncie; 1 = 1 stud)
| plik | korzeń | trójkąty | siatki | x | y | wys. |
|---|---|---|---|---|---|---|
| v2_puppet.glb | city_rynek_puppet_01 | 2076 / 2600 | 8 / 8 | −4.40..3.99 | −4.08..4.73 | 10.95 (budka 9.0, z gałką 9.9) |
| v2_linden.glb | city_rynek_linden_01 | 2419 / 2600 | 8 / 8 | −5.66..5.11 | −5.42..5.44 | 14.96 |
| v2_baker.glb | city_rynek_baker_01 | 2591 / 2600 | 8 / 8 | −5.55..5.51 | −4.34..3.75 | 9.28 |

Bez tekstur, 0 PointLight. Każdy GLB ma już znacznik `<nazwa>__ref` (sześcian 1 stud, środek 0.5 nad pivotem); trójkąty i siatki podane bez niego.

## Furniture.luau → KINDS (x odwrócone jak w pozostałych wpisach)
```lua
	puppetBooth = { box = { -3.99, 4.4, -4.08, 4.73 }, r = 5.6, model = "city_rynek_puppet_01" },
	oldLinden = { box = { -5.11, 5.66, -5.42, 5.44 }, r = 6.4, model = "city_rynek_linden_01" },
	baker = { box = { -5.51, 5.55, -4.34, 3.75 }, r = 6.7, model = "city_rynek_baker_01" },
```

## Furniture.luau → SCENES (układ Blendera: x, y, z, sx, sy, sz, obrót wokół z; światło: x, y, z, zasięg, jasność)
```lua
	puppetBooth = {
		boxes = {
			{ 0, 2.55, 4.5, 5, 3.5, 9, 0 },
			{ 0, 0.45, 3.35, 5.4, 0.9, 0.3, 0 }, -- the playboard
			{ -2, -1.15, 0.5, 3, 1.15, 1, 9 },
			{ 2.1, -1.35, 0.5, 3, 1.15, 1, -10 },
			{ -0.1, -3.45, 0.53, 3.6, 1.15, 1.05, 2 },
			{ -3.45, 0.55, 0.52, 1.6, 1.6, 1.04, 17 },
		},
		lights = { { 0, -0.4, 5.4, 14, 1 } },
	},
	oldLinden = {
		boxes = {
			-- the ring bench out of three slabs, the planter, the trunk
			{ -0.7, 0.95, 0.78, 7.8, 3.6, 1.55, 0 },
			{ -0.7, 0.95, 0.78, 3.6, 7.8, 1.55, 0 },
			{ -0.7, 0.95, 0.78, 6, 6, 1.55, 0 },
			{ -0.7, 0.95, 1.18, 5.6, 3.4, 2.35, 0 },
			{ -0.7, 0.95, 1.18, 3.4, 5.6, 2.35, 0 },
			{ -0.6, 0.95, 5, 1.9, 1.9, 6, 0 },
			{ 2.85, -3.75, 1.32, 2, 2, 2.63, 0 },
			{ 4.5, -3.3, 0.78, 1, 1, 1.55, 0 },
			{ 2.45, -4.85, 0.78, 1, 1, 1.55, 0 },
		},
		lights = { { 0, -1.6, 6.4, 18, 1 } },
	},
	baker = {
		boxes = {
			{ -3, 1.2, 1.15, 4.6, 4.6, 2.3, 0 },
			{ -3, 1.2, 3.3, 3.6, 3.6, 2, 0 },
			{ -3, -1.3, 2.15, 3, 1.2, 0.3, 0 }, -- the oven's shelf
			{ -3, 1.95, 5.6, 1.5, 1.5, 2.6, 0 },
			{ 2.35, 3.1, 3.2, 5.9, 1.2, 6.4, 0 },
			{ 2.35, -2.05, 1.5, 4.9, 1.5, 3, 0 },
			{ -0.45, -1.95, 3.4, 0.5, 0.5, 6.8, 0 },
			{ 5.15, -1.95, 3.4, 0.5, 0.5, 6.8, 0 },
			{ 4.6, -3.45, 0.85, 1.5, 1.4, 1.7, 0 },
			{ 3.35, -3.5, 0.65, 1.5, 1.5, 1.3, 0 },
			{ 0.15, -3.45, 0.55, 1.4, 1.4, 1.1, 0 },
		},
		lights = { { -3, -2.3, 3.4, 14, 1.2 }, { 3, -1, 5, 14, 0.9 } },
	},
```
Daszki, falbany, korona, konary, lampiony, konik, łopata i precel bez kolizji. Miejsca NPC (stopy na 0, twarzą do −Y): piekarz (2.3, 0.5) między ladą a
regałem; gracz w szachy na stołku (4.5, −3.3) albo (2.45, −4.85), siedzisko 1.55; dzieci na ławkach, siedzisko 1.0.

## Kit.luau
```lua
	["prop:streetPuppets"] = filler("city_rynek_puppet_01", 10.95, { 0.205, 0.325 }, 0),
	["prop:streetLinden"] = filler("city_rynek_linden_01", 14.96, { 0.275, 0.01 }, 0),
	["prop:streetBaker"] = filler("city_rynek_baker_01", 9.28, { 0.02, -0.295 }, 0),
```

## KitColors.luau
```lua
	city_rynek_puppet_01 = table.freeze({ -- rynek-zycie3 v2_puppet.glb
		ryz_puppet_belki = "#3B2A1F",
		ryz_puppet_bordo = "#6C3830",
		ryz_puppet_deski = "#6A5139",
		ryz_puppet_granat = "#1E2A44",
		ryz_puppet_okna = "#FFB35C",
		ryz_puppet_plotno = "#B9AC8E",
		ryz_puppet_smok = "#587544",
		ryz_puppet_zloto = "#C9A050",
	}),
	city_rynek_linden_01 = table.freeze({ -- rynek-zycie3 v2_linden.glb
		ryz_linden_belki = "#3B2A1F",
		ryz_linden_deski = "#6A5139",
		ryz_linden_kamien = "#8E8C88",
		ryz_linden_kamien_ciemny = "#5E5C59",
		ryz_linden_kora = "#5A4A3C",
		ryz_linden_lisc = "#55733C",
		ryz_linden_lisc_ciemny = "#34502F",
		ryz_linden_okna = "#FFB35C",
	}),
	city_rynek_baker_01 = table.freeze({ -- rynek-zycie3 v2_baker.glb
		ryz_baker_belki = "#3B2A1F",
		ryz_baker_cegla = "#8A5240",
		ryz_baker_cegla_ciemna = "#5B3A31",
		ryz_baker_chleb = "#B5793A",
		ryz_baker_deski = "#6A5139",
		ryz_baker_ochra = "#8A6234",
		ryz_baker_plotno = "#B9AC8E",
		ryz_baker_zar = "#FF9A48",
	}),
```
Materiały: belki, kora Wood; deski WoodPlanks; plotno, granat, bordo, ochra Fabric; zloto, smok, chleb SmoothPlastic; kamien, kamien_ciemny Slate;
lisc, lisc_ciemny Grass; cegla, cegla_ciemna Brick; okna, zar Neon.

## tools/kit/town_models.py
```python
    'city_rynek_puppet_01': 'rynek-zycie3 v2_puppet.glb',
    'city_rynek_linden_01': 'rynek-zycie3 v2_linden.glb',
    'city_rynek_baker_01': 'rynek-zycie3 v2_baker.glb',
```

## Treść
Bez krzyży (rycerz ma kopię, nie miecz; gwiazdy o 5 ramionach; deski pionowe), bez kształtu szubienicy (lampiony lipy tuż pod liśćmi, daszek
piekarza na regale i 2 słupach z zastrzałami), nic nie wisi w powietrzu.
