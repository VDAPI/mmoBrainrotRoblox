# miasto.baszty (R13): wpisy do plików wspólnych

## Pliki
Każda wersja to para wariantów (osobne GLB), `build.py export 1|2` + `build.py render 1|2`, montaż `karta.py 1|2`.
Pomocnicze `kit.py` (ciosy, dachy, kolory) skopiowane z mur-brama v1, żeby kamień był ten sam co w murze.

| Plik | Co to | Trójkąty (limit 3500) | Siatki | Wymiary X x Y x Z (studs) |
|---|---|---|---|---|
| `v1_a.glb` | okrągła R 7,5: cokół, ciosy, gzyms, machikuły, blanki do 24,8, stożek z łupka (szczyt 41), lukarna, proporzec | 2796 | 20 | 19,0 x 18,9 x 47,8 (z −2,4..45,5) |
| `v1_b.glb` | czworoboczna 13,2 x 13,2: kamień do 18,6, drewniany ganek dookoła (wsporniki z zastrzałami), daszek z czerwonej dachówki, komin | 1797 | 22 | 19,7 x 19,7 x 36,8 (z −2,4..34,4) |
| `v2_a.glb` | ośmioboczna (R 8): kamień do 15, nadwieszone piętro szachulcowe 15,9–24,6 na kamiennych wspornikach, wysoki hełm z łupka, żelazna chorągiewka | 1853 | 20 | 19,8 x 19,8 x 48,5 (z −2,4..46,1) |
| `v2_b.glb` | półokrągła otwarta od miasta (R 7,5, łupina 1,6, tył otwarty na y = −5): stropy 8 / 16 / 21, drabiny, beczki, 2 latarnie w środku, blanki, daszek z dachówki nad platformą | 3204 | 21 | 18,9 x 15,7 x 37,9 (z −2,4..35,5) |

Osie: 1 jednostka = 1 stud, Z w górę, na zewnątrz miasta = Blender +Y (jak kit muru), strona miasta = −Y (drzwi,
ciepłe okna). Pivot = oś baszty na gruncie (z = 0); skały fundamentu do z ≈ −2,4. Korpus do 22 (machikuły
19,4–21), blanki 22–24,8 (v1_a, v2_b); v1_b ganek 19–24,8; v2_a piętro do 24,6. Siatki `bsz_<materiał>__<Roblox>`.

## Proponowane wpisy `Data/Kit.luau` (slot `wall:tower`, dziś `city_tower_02`, fit "height", size 1.664)
Generator mierzy slot od `lo − 0,5` do `top + 2,8` (ok. 25,3 na płaskim). `size` = cała wysokość modelu / 25,3,
`sink` = 2,4 / cała wysokość:

| Model | Plik | size | sink |
|---|---|---|---|
| `city_tower_03` | v1_a / v2_a | 1.89 / 1.92 | 0.050 / 0.049 |
| `city_tower_04` | v1_b / v2_b | 1.45 / 1.50 | 0.065 / 0.063 |

Dwa warianty w `city = { ... }` z wagami np. 2 : 1, żeby mur nie był monotonny. `tools/kit/town_models.py` KIT:
`'city_tower_03': 'baszty v<N>_a.glb'`, `'city_tower_04': 'baszty v<N>_b.glb'`.

## Uwagi dla programisty
- Wariant b (v1: ganek i drzwi, v2: otwarty tył) ma stronę miasta −Y. Dziś `tower()` stawia baszty z `rot = 0`
  i kit ma `yaw = false`, więc b musi dostać obrót „tyłem do środka miasta” (kąt od baszty do środka), inaczej
  otwarta łupina v2_b patrzy na pole. Okrągła a może zostać z rot 0.
- Ciepłe okna i latarnie są Neonem; 0 PointLight w modelu.
- Rendery pokazują zastępczy mur (te same odcienie i ciosy co mur-brama): w `city_wall_02` (mur-brama v01_a) strzelnice
  w blankach mają poprzeczkę, czyli wyglądają jak krzyż. Do poprawy w murze (osobna rzecz), nie w basztach.

## v3 (= v1 + poprawki krytyka, ocena właściciela v1: 100)
`build.py export 3` / `render 3`; ten sam kształt co v1 (flaga `V3` w funkcjach v1).

| Plik | Trójkąty (limit 3500) | Siatki | Wymiary X x Y x Z |
|---|---|---|---|
| `v3_a.glb` | 2970 | 20 | 19,0 x 18,9 x 47,8 (z −2,4..45,5) |
| `v3_b.glb` | 1889 | 22 | 19,7 x 19,7 x 36,8 (z −2,4..34,4) |

- Kamień (a i b): cokół do 2,0 studa w jednym tonie `k_cokol` 403E3B (−25 %), najjaśniejszy cios 8E8B85 (−15 %),
  środkowy 817E79; pionowe zacieki pod każdą strzelnicą, pod blankami (przedpiersie) i pod machikułami; pełny rdzeń
  (`fuga` za ciosami), w zbliżeniach brak prześwitów.
- Strzelnice: ramki w tonie kamienia (`k_mid`, parapet i nadproże `k_dark`), szczelina prawie czarna 0B0B0B.
  Ramki drzwi i okna od miasta też w `k_mid` zamiast jasnego.
- a: od zewnątrz (+Y) jedno małe prostokątne okienko Neon 1 x 1,6 z dwoma pionowymi szczeblinami na z 15,6
  (zamiast górnej strzelnicy na tej ścianie).
- b: okna prostokątne 1 x 1,6 z dwoma pionowymi szczeblinami (koniec kształtu łopaty / dziurki od klucza): w ganku
  oraz dwa w kamieniu od miasta (z 12, s ±2,6); drewno ganku, drzwi i wsporników o ton jaśniejsze (`*_j`).
- Osie bez zmian: +Y = zewnątrz miasta, −Y = miasto (drzwi), pivot = oś na gruncie. Wpisy Kit jak v1
  (`city_tower_03` = v3_a, `city_tower_04` = v3_b, size/sink jak v1, bo wymiary te same).
