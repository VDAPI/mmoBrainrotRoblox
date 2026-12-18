# miasto.kamienice (R10): kamienice mieszczan, zestaw 3 domów, wersje v1 i v2

Jeden skrypt `build.py` robi cały zestaw: `python3 build.py v1` → `v1.glb`, `python3 build.py v1 render N` → `v1_N.png`
(1 front 3/4 wieczorem, 2 tył/bok, 3 kamera gry z góry), `python3 build.py v1 karta` → `v1_karta.jpg` (1280 × 1080).
To samo dla `v2`. Rendery: Cycles CPU, 40 próbek + odszumianie. Eevee w chmurze nie działa (brak libEGL).

Każdy GLB ma trzy domy obok siebie jako osobne puste obiekty-rodzice: `city_townhouse_3f` (x −10),
`city_townhouse_2f` (x 2) i `city_townhouse_narrow` (x 12). Rodzic = pivot domu (środek obrysu na wysokości progu, z = 0).
Dzieci to siatki `<prefiks>_<część>__<Materiał Roblox>` (prefiksy `t3f_`, `t2f_`, `tnw_`), jedna siatka na materiał.

## Osie i wymiary (study)
- 1 jednostka = 1 stud. Front = Blender −Y, Z w górę. GLB Y w górę: (x, y, z) → (x, z, −y), front na −Z jak w `Data/Kit`.
- Lico pięter od ulicy y = −8, tył y = +8 (głębokość 16). Boki dokładnie ±W/2 (12 albo 8; zmierzone ±6.02 / ±4.05),
  nic nie wystaje w bok, więc domy mogą stać ściana w ścianę. Do przodu wystają tylko okap, szyld, wsporniki i
  wykusz (y do −11.5).
- Parter 6.5, piętra 5.75 (3f) albo 5.5 (2f, wąska): ściany 18 / 12 / 12 jak w planie slotów (kondygnacja ≈ 6).
- Cokół schodzi do z = −0.8 na pochyłe działki.
- Drzwi (zamknięte, z deskami i okuciami; dom nie jest do wchodzenia):
  - v1: 3f x = −3.6, 2f x = +3.6, wąska x = −1.7.
  - v2: drzwi sklepu w podcieniu y = −4.6, 12-tki x = −3, wąska x = −1.6.

| Dom | v1 trójkąty / siatki | v2 trójkąty / siatki | najwyższy punkt v1 / v2 |
|---|---|---|---|
| city_townhouse_3f | 2761 / 14 | 2902 / 14 | 30.0 / 31.1 |
| city_townhouse_2f | 2348 / 14 | 2435 / 14 | 23.0 / 22.5 |
| city_townhouse_narrow | 1834 / 13 | 1819 / 14 | 25.4 / 26.5 |

Limit: ≤ 3000 trójkątów i ≤ 14 siatek na dom, 0 PointLight (światło tylko z `okna__Neon`).

## v1 „Mur pruski”
Kamienny parter z boniami narożnymi, łukowymi drzwiami z klińców, latarenką i witryną z opuszczaną ladą i daszkiem.
Wyżej wystające piętra z muru pruskiego na wspornikach: ciemne belki, zastrzały bez krzyży, okiennice, skrzynki z
kwiatami. Dach z czerwonej dachówki z listwami.
- **3f**: dwa wystające piętra, szczyt do ulicy z drzwiczkami strychu i belką wyciągu (bloczek, lina, hak), komin.
- **2f**: kalenica wzdłuż ulicy, duża facjata z własnym szczytem, szyld szewca (but) na kutym wysięgniku.
- **Wąska**: bardzo stromy szczyt z naczółkiem i wykusz na kamiennym wsporniku.

## v2 „Rynek”
Murowane kamienice rynkowe w trzech odcieniach tynku: ciągłe podcienie arkadowe, w których świecą witryny i
latarnie, kamienne obramienia okien z kluczem, bonie, gzymsy, czerwona dachówka.
- **3f**: wysoki szczyt schodkowy z kamienia z niszami i sterczyną, szyld piekarza na podcieniu.
- **2f**: kalenica wzdłuż ulicy i schodkowa wystawka z drzwiami i wyciągiem.
- **Wąska**: gotycki szczyt z kamienia: obróbka, trzy sterczyny, świecący okulus, nisze.

## Proponowane wpisy (robi integrator, `Data/Kit.luau`, nie ruszane)
- Nowe modele w `Assets.Kit.city`: `city_townhouse_3f`, `city_townhouse_2f`, `city_townhouse_narrow` (z wybranej wersji).
- `house:burgher:3` → `house("city_townhouse_3f", 6, d)`; `house:burgher:2` → `house("city_townhouse_2f", 6, d)` i
  `house("city_townhouse_narrow", 4, d)`. `HOUSE_PLAN`: wszystkie `d = 8`; `floors` 3 / 2 / 2. Drzwi `d` w jednostkach
  kitu (2 study) od środka frontu:
  - v1: 3f −1.8, 2f +1.8, wąska −0.85;
  - v2: −1.5 / −1.5 / −0.8 (drzwi stoją w podcieniu, 3.4 studa za licem).
- Domy mają własne zamknięte drzwi i okna, więc `Util/KitAssets.closeHouse` (blok drzwi + ciemny rdzeń) nie powinien
  dla nich nic dokładać. Wnętrza nie ma: obrys parteru i pięter to pełne bryły.
- Materiał dachu to `ClayRoofTiles` (jak `Logic/TownGen/Palette.tiles`). Jeśli importer przyjmuje tylko starsze
  materiały, zmień na `Slate`.
