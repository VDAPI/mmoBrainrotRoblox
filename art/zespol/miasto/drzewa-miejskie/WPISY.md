# Drzewa miejskie (miasto.drzewa-miejskie, R21): wpisy dla integracji

**Do gry idzie v3** (`v3_<model>.glb`); v1 i v2 to wcześniejsze propozycje. Siedem modeli w każdej wersji: dąb a, dąb b, wierzba, brzoza, jabłoń b, krzak a, krzak b.
Źródło: `python3 build.py v3` (GLB + `budzet.txt`), rendery `python3 scene.py v3 1,2,3 [próbki] [procent]`, montaż `python3 karta.py`.
Sprawdzenie tylnych ścian: `BF=1 python3 scene.py v1 wierzba,brzoza 8 60` (tylna strona świeci na różowo, pliki w /tmp/drz).

- **v1 „bryły”**: korony z dużych fasetowanych brył jak stary dąb z cmentarza, konary widoczne w prześwitach. Dąb a szeroki i niski,
  dąb b wyższy, pochylony, z dolnym konarem w lewo; wierzba z 3 niskich brył i 16 zwisających pasm różnej długości (do 0.5 studa nad ziemię);
  brzoza ze stromo ustawionych kęp; jabłoń b rozwidlona nisko w dwa pnie, 9 jabłek; krzak a z trzech brył; krzak b w drobnych kwiatach.
- **v2 „warstwy”**: korony z płaskich postrzępionych kęp piętrami jak tarasy, pień widoczny do samej góry. Dąb b wygięty w S, wierzba z 8
  pofałdowanych rozdartych zasłon, brzoza o dwóch pniach, jabłoń o jednym krzywym pniu, krzak b z kłosami kwiatów stojącymi do góry.
- **v3 = v1 po poprawkach krytyka**: brzoza o dwóch pniach z v2 (górna kępa niższa i szersza, kształt już nie jak świerk), dąb b z pniem w S
  z v2 pod koroną z v1; krzaki spłaszczone, nieregularne, z nierównym dołem; krzak b ma 5 kępek po 2–3 płaskie płatki w przygaszonym różu;
  najdłuższe pasmo wierzby kończy się 1.6 studa nad ziemią, końce ucięte skosem; jabłoń ma 6 jabłek do połowy wsuniętych w spód koron;
  każda kępa ma swój przeważający odcień (jasna, średnia, ciemna).
- v1 i v2 mają te same kolory, v3 ma szerzej rozsunięte odcienie i matowe liście (chropowatość 1, bez odbić). Bez tekstur i przezroczystości, 0 świateł. Ściany schowane wewnątrz innych brył są usunięte.

## Wymiary (study) i budżet (drzewo ≤ 450 trójkątów i 4 siatki, krzak ≤ 120 i 2)
| v | model | trójkąty | siatki | szer. × gł. × wys. nad ziemią | pod ziemią |
|---|---|---|---|---|---|
| v3 | dab_a | 445 | 4 | 12.1 × 10.7 × 12.8 | 0.50 |
| v3 | dab_b | 366 | 4 | 10.5 × 7.1 × 14.4 | 0.50 |
| v3 | wierzba | 421 | 4 | 10.7 × 9.2 × 11.4 | 0.50 |
| v3 | brzoza | 273 | 4 | 7.0 × 5.0 × 12.7 | 0.50 |
| v3 | jablon_b | 301 | 4 | 7.3 × 5.3 × 8.6 | 0.50 |
| v3 | krzak_a | 116 | 2 | 4.5 × 3.6 × 2.4 | 0.10 |
| v3 | krzak_b | 118 | 2 | 4.2 × 3.0 × 2.2 | 0.06 |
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

## Sloty `Data/Kit.luau` (biom `city`), v3
`size` slotów zostaje (wspólny z łąkami); skala podana tak, że przy skali slotu 1 model ma wysokość z tabeli ± 7 %. Sosny bez zmian.
```lua
-- ["tree:oak"] (size = 17)
city = {
	{ model = "city_tree_oak_01", weight = 3, scale = { 0.73, 0.84 }, yaw = true, sink = 0.038, anchor = { 0.11, 0.16 } },
	{ model = "city_tree_oak_02", weight = 2, scale = { 0.82, 0.94 }, yaw = true, sink = 0.034, anchor = { 0.11, -0.07 } },
}
-- ["tree:willow"] (size = 15)
city = {
	{ model = "city_tree_willow_01", weight = 1, scale = { 0.74, 0.85 }, yaw = true, sink = 0.042, anchor = { 0.07, -1.22 } },
}
-- ["tree:birch"] (size = 19)
city = {
	{ model = "city_tree_birch_01", weight = 1, scale = { 0.65, 0.74 }, yaw = true, sink = 0.038, anchor = { -0.06, -0.11 } },
}
-- ["tree:apple"] (size = 9)
city = {
	{ model = "city_tree_apple_01", weight = 1, scale = { 0.94, 1.08 }, yaw = true, sink = 0.055, anchor = { -0.14, 0.30 } },
}
-- ["under:bush"] (size = 3.2)
city = {
	{ model = "city_bush_01", weight = 3, scale = { 0.72, 0.83 }, yaw = true, sink = 0.040, anchor = { 0.08, 0.23 } },
	{ model = "city_bush_02", weight = 1, scale = { 0.67, 0.77 }, yaw = true, sink = 0.026, anchor = { -0.18, 0.15 } },
}
```

- `tree:apple` w mieście to sama `city_tree_apple_01`. Stary model `city_garden_appletree_01` (1752 trójkąty) zostaje tylko w slocie
  `prop:greenAppletree` (dziś 29 sztuk), bez zmian.
- Wierzba: `yaw = true` działa (pasma są dookoła), ale najlepiej stoi przodem (−Z) do wody.
- **Kolizja tylko pnia**: `tree:` i `under:` są w `Kit.KEEP_PIECES`, więc zostaje sam pień generatora; siatki modeli `CanCollide = false`,
  `CanQuery = false`. Pnie przy ziemi mają śr. 1.7–2 (dęby, wierzba), 1 (brzoza), 1.2 (jabłoń).
- Korona dębu a ma 12 studów: przy domach bliżej niż 6 studów gałęzie wejdą w ścianę; dąb b w stronę węższą ma ok. 7.

## `tools/kit/town_models.py` → `KIT` (KitColors robi się samo)
```python
'city_tree_oak_01': 'drzewa-miejskie v3_dab_a.glb',
'city_tree_oak_02': 'drzewa-miejskie v3_dab_b.glb',
'city_tree_willow_01': 'drzewa-miejskie v3_wierzba.glb',
'city_tree_birch_01': 'drzewa-miejskie v3_brzoza.glb',
'city_tree_apple_01': 'drzewa-miejskie v3_jablon_b.glb',
'city_bush_01': 'drzewa-miejskie v3_krzak_a.glb',
'city_bush_02': 'drzewa-miejskie v3_krzak_b.glb',
```

## KitColors (v3)
```lua
city_tree_oak_01 = table.freeze({
	drz_dab_a_dab_ciemny = "#2A4227",
	drz_dab_a_dab_jasny = "#6C8A49",
	drz_dab_a_dab_sredni = "#476638",
	drz_dab_a_kora = "#4B3A35",
}),
city_tree_oak_02 = table.freeze({
	drz_dab_b_dab_ciemny = "#2A4227",
	drz_dab_b_dab_jasny = "#6C8A49",
	drz_dab_b_dab_sredni = "#476638",
	drz_dab_b_kora = "#4B3A35",
}),
city_tree_willow_01 = table.freeze({
	drz_wierzba_kora = "#4B3A35",
	drz_wierzba_wierzba_ciemna = "#3B4E2E",
	drz_wierzba_wierzba_jasna = "#879352",
	drz_wierzba_wierzba_srednia = "#62763F",
}),
city_tree_birch_01 = table.freeze({
	drz_brzoza_brzoza_ciemna = "#526B38",
	drz_brzoza_brzoza_jasna = "#889653",
	drz_brzoza_kora_jasna = "#BDB6A6",
	drz_brzoza_kora_plamy = "#2E2A28",
}),
city_tree_apple_01 = table.freeze({
	drz_jablon_b_jablka = "#A8402F",
	drz_jablon_b_jablon_ciemna = "#365530",
	drz_jablon_b_jablon_jasna = "#688A4A",
	drz_jablon_b_kora = "#4B3A35",
}),
city_bush_01 = table.freeze({
	drz_krzak_a_krzak_ciemny = "#344D2D",
	drz_krzak_a_krzak_jasny = "#667F47",
}),
city_bush_02 = table.freeze({
	drz_krzak_b_krzak_kwitnacy = "#48653A",
	drz_krzak_b_kwiaty = "#98727D",
}),
```

## Treść
Bez symboli religijnych i napisów; żaden konar nie ma nic zwisającego (jabłka siedzą w liściach). Kwiaty stonowany róż, jabłka ciemna czerwień.
