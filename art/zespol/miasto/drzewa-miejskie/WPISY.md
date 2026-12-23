# Drzewa miejskie (miasto.drzewa-miejskie, R21): wpisy dla integracji

Siedem modeli w dwóch wersjach (`v1_<model>.glb`, `v2_<model>.glb`): dąb a, dąb b, wierzba, brzoza, jabłoń b, krzak a, krzak b.
Źródło: `python3 build.py` (GLB + `budzet.txt`), rendery `python3 scene.py v1 1,2,3 [próbki] [procent]`, montaż `python3 karta.py`.
Sprawdzenie tylnych ścian: `BF=1 python3 scene.py v1 wierzba,brzoza 8 60` (tylna strona świeci na różowo, pliki w /tmp/drz).

- **v1 „bryły”**: korony z dużych fasetowanych brył jak stary dąb z cmentarza, konary widoczne w prześwitach. Dąb a szeroki i niski,
  dąb b wyższy, pochylony, z dolnym konarem w lewo; wierzba z 3 niskich brył i 16 zwisających pasm różnej długości (do 0.5 studa nad ziemię);
  brzoza ze stromo ustawionych kęp; jabłoń b rozwidlona nisko w dwa pnie, 9 jabłek; krzak a z trzech brył; krzak b w drobnych kwiatach.
- **v2 „warstwy”**: korony z płaskich postrzępionych kęp piętrami jak tarasy, pień widoczny do samej góry. Dąb b wygięty w S, wierzba z 8
  pofałdowanych rozdartych zasłon, brzoza o dwóch pniach, jabłoń o jednym krzywym pniu, krzak b z kłosami kwiatów stojącymi do góry.
- Te same kolory w obu wersjach. Bez tekstur i przezroczystości, 0 świateł. Ściany schowane wewnątrz innych brył są usunięte.

## Wymiary (study) i budżet (drzewo ≤ 450 trójkątów i 4 siatki, krzak ≤ 120 i 2)
| v | model | trójkąty | siatki | szer. × gł. × wys. nad ziemią | pod ziemią |
|---|---|---|---|---|---|
| v1 | dab_a | 445 | 4 | 12.1 × 10.7 × 12.8 | 0.50 |
| v1 | dab_b | 363 | 4 | 9.6 × 7.0 × 14.5 | 0.50 |
| v1 | wierzba | 389 | 4 | 10.7 × 9.2 × 11.4 | 0.50 |
| v1 | brzoza | 349 | 4 | 6.4 × 5.6 × 14.3 | 0.50 |
| v1 | jablon_b | 319 | 4 | 7.3 × 5.3 × 8.6 | 0.50 |
| v1 | krzak_a | 113 | 2 | 4.4 × 3.4 × 3.1 | 0.19 |
| v1 | krzak_b | 116 | 2 | 3.6 × 2.7 × 2.7 | 0.13 |
| v2 | dab_a | 350 | 4 | 11.9 × 10.0 × 12.2 | 0.50 |
| v2 | dab_b | 352 | 4 | 10.6 × 7.7 × 13.9 | 0.50 |
| v2 | wierzba | 385 | 4 | 10.0 × 8.5 × 11.8 | 0.50 |
| v2 | brzoza | 302 | 4 | 6.8 × 4.4 × 14.3 | 0.50 |
| v2 | jablon_b | 296 | 4 | 8.1 × 5.3 × 8.6 | 0.50 |
| v2 | krzak_a | 106 | 2 | 4.0 × 3.5 × 2.9 | 0.02 |
| v2 | krzak_b | 115 | 2 | 3.3 × 3.4 × 2.8 | 0.12 |

Pivot GLB = środek pnia na poziomie gruntu (węzeł `drz_<model>`), przód −Y (Blender) = −Z (Roblox); wierzba pochyla się i zwisa na przód.
Importer stawia pivot w środku obwiedni, dlatego niżej `anchor` i `sink`. Siatki: `drz_<model>_<kolor>__<Materiał>`
(kora: Wood, liście, kwiaty i jabłka: SmoothPlastic).

## Propozycja slotów `Data/Kit.luau` (biom `city`)
`size` slotów zostaje (wspólny z łąkami); skala podana tak, że przy skali slotu 1 model ma wysokość z tabeli ± ok. 7 %
(dęby i brzoza ok. 5–15 % wyższe niż dziś, wierzba i jabłoń jak dziś). Sosny bez zmian.

**v1**
```lua
-- ["tree:oak"] (size = 17)
city = {
	{ model = "city_tree_oak_01", weight = 3, scale = { 0.73, 0.84 }, yaw = true, sink = 0.038, anchor = { 0.11, 0.16 } },
	{ model = "city_tree_oak_02", weight = 2, scale = { 0.83, 0.95 }, yaw = true, sink = 0.033, anchor = { 0.06, 0.09 } },
}
-- ["tree:willow"] (size = 15)
city = {
	{ model = "city_tree_willow_01", weight = 1, scale = { 0.75, 0.85 }, yaw = true, sink = 0.042, anchor = { 0.11, -1.23 } },
}
-- ["tree:birch"] (size = 19)
city = {
	{ model = "city_tree_birch_01", weight = 1, scale = { 0.73, 0.83 }, yaw = true, sink = 0.034, anchor = { -0.24, 0.08 } },
}
-- ["tree:apple"] (size = 9)
city = {
	{ model = "city_garden_appletree_01", weight = 1, scale = { 0.9, 1 }, yaw = true, anchor = { -0.117, -0.153 } },
	{ model = "city_tree_apple_01", weight = 5, scale = { 0.95, 1.08 }, yaw = true, sink = 0.055, anchor = { -0.15, 0.30 } },
}
-- ["under:bush"] (size = 3.2)
city = {
	{ model = "city_bush_01", weight = 3, scale = { 0.96, 1.09 }, yaw = true, sink = 0.058, anchor = { 0.02, 0.27 } },
	{ model = "city_bush_02", weight = 1, scale = { 0.83, 0.94 }, yaw = true, sink = 0.046, anchor = { -0.12, 0.03 } },
}
```

**v2**
```lua
-- ["tree:oak"] (size = 17)
city = {
	{ model = "city_tree_oak_01", weight = 3, scale = { 0.70, 0.80 }, yaw = true, sink = 0.039, anchor = { 0.22, 0.05 } },
	{ model = "city_tree_oak_02", weight = 2, scale = { 0.80, 0.91 }, yaw = true, sink = 0.035, anchor = { -0.04, -0.12 } },
}
-- ["tree:willow"] (size = 15)
city = {
	{ model = "city_tree_willow_01", weight = 1, scale = { 0.77, 0.88 }, yaw = true, sink = 0.041, anchor = { -0.03, -0.70 } },
}
-- ["tree:birch"] (size = 19)
city = {
	{ model = "city_tree_birch_01", weight = 1, scale = { 0.73, 0.83 }, yaw = true, sink = 0.034, anchor = { 0.06, -0.20 } },
}
-- ["tree:apple"] (size = 9)
city = {
	{ model = "city_garden_appletree_01", weight = 1, scale = { 0.9, 1 }, yaw = true, anchor = { -0.117, -0.153 } },
	{ model = "city_tree_apple_01", weight = 5, scale = { 0.95, 1.08 }, yaw = true, sink = 0.055, anchor = { -0.21, -0.24 } },
}
-- ["under:bush"] (size = 3.2)
city = {
	{ model = "city_bush_01", weight = 3, scale = { 0.85, 0.97 }, yaw = true, sink = 0.007, anchor = { -0.15, -0.07 } },
	{ model = "city_bush_02", weight = 1, scale = { 0.85, 0.97 }, yaw = true, sink = 0.042, anchor = { -0.07, -0.10 } },
}
```

- `city_garden_appletree_01` ma 1752 trójkąty i 13 siatek: na 156 jabłoni waga 1 : 5 daje ok. 26 sztuk (ok. 46 tys. trójkątów). Jeśli
  budżet ma być najniższy, zostawić w sadach samą `city_tree_apple_01`, a stary model tylko w `prop:greenAppletree`.
- Wierzba: `yaw = true` działa (pasma są dookoła), ale najlepiej stoi przodem (−Z) do wody.
- Kolizja: `tree:` i `under:` są w `Kit.KEEP_PIECES`, więc zostaje tylko pień generatora (śr. 1 × skala); siatki modeli
  `CanCollide = false`, `CanQuery = false`. Pnie modeli mają przy ziemi śr. 1.7–2 (dęby, wierzba), 1 (brzoza), 1.2 (jabłoń).
- Korona dębu a ma 12 studów (dzisiejsza kula generatora 8.5): przy domach bliżej niż 6 studów gałęzie wejdą w ścianę;
  dąb b w stronę węższą ma ok. 7.5.

## `tools/kit/town_models.py` → `KIT` (KitColors robi się samo)
```python
'city_tree_oak_01': 'drzewa-miejskie v1_dab_a.glb',
'city_tree_oak_02': 'drzewa-miejskie v1_dab_b.glb',
'city_tree_willow_01': 'drzewa-miejskie v1_wierzba.glb',
'city_tree_birch_01': 'drzewa-miejskie v1_brzoza.glb',
'city_tree_apple_01': 'drzewa-miejskie v1_jablon_b.glb',
'city_bush_01': 'drzewa-miejskie v1_krzak_a.glb',
'city_bush_02': 'drzewa-miejskie v1_krzak_b.glb',
```
(dla v2: `v2_…`.)

## KitColors (jednakowe w obu wersjach)
```lua
city_tree_oak_01 = table.freeze({
	drz_dab_a_dab_ciemny = "#2E4729",
	drz_dab_a_dab_jasny = "#5E7D43",
	drz_dab_a_dab_sredni = "#456537",
	drz_dab_a_kora = "#4B3A35",
}),
city_tree_oak_02 = table.freeze({
	drz_dab_b_dab_ciemny = "#2E4729",
	drz_dab_b_dab_jasny = "#5E7D43",
	drz_dab_b_dab_sredni = "#456537",
	drz_dab_b_kora = "#4B3A35",
}),
city_tree_willow_01 = table.freeze({
	drz_wierzba_kora = "#4B3A35",
	drz_wierzba_wierzba_ciemna = "#405331",
	drz_wierzba_wierzba_jasna = "#7F8E4E",
	drz_wierzba_wierzba_srednia = "#5F7440",
}),
city_tree_birch_01 = table.freeze({
	drz_brzoza_brzoza_ciemna = "#566F3A",
	drz_brzoza_brzoza_jasna = "#81914F",
	drz_brzoza_kora_jasna = "#BDB6A6",
	drz_brzoza_kora_plamy = "#2E2A28",
}),
city_tree_apple_01 = table.freeze({
	drz_jablon_b_jablka = "#A8402F",
	drz_jablon_b_jablon_ciemna = "#3A5A30",
	drz_jablon_b_jablon_jasna = "#5A7E43",
	drz_jablon_b_kora = "#4B3A35",
}),
city_bush_01 = table.freeze({
	drz_krzak_a_krzak_ciemny = "#37512E",
	drz_krzak_a_krzak_jasny = "#58743F",
}),
city_bush_02 = table.freeze({
	drz_krzak_b_krzak_kwitnacy = "#48653A",
	drz_krzak_b_kwiaty = "#B98E98",
}),
```

## Treść
Bez symboli religijnych i napisów; żaden konar nie ma nic zwisającego (jabłka siedzą w liściach). Kwiaty stonowany róż, jabłka ciemna czerwień.
