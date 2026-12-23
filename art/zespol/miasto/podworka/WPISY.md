# Podwórka (miasto.podworka, R23): płoty, wóz, drewno, siano, drogowskaz

Źródło: `python3 build.py v1|v2|v3` (GLB + liczby), `... render 1|2|3` (scena z `scena.py`), `... karta`. Osobne GLB
`vN_<rzecz>.glb` (rodzic nosi nazwę do importu), `vN.glb` = zestaw obok siebie, tylko podgląd. Bez tekstur, 0 świateł, 0 Neon.

- **v1**: łupane żerdzie, dranice na dwóch żerdziach, wiklina pleciona wokół słupków; wóz ze szprychami (7) i workami, sąg polan
  pod daszkiem z desek, stóg na żerdzi z widłami, tablica na słupie z dwoma zastrzałami pod gontem.
- **v2**: grube nieokorowane pale: dwie kłody na przęsło, ostrokół, gruby splot pod wałkiem z faszyny; wóz na pełnych
  kołach z desek, burty z dranic, siano; dłużyce między kołkami z siekierą, bróg (dach ze strzechy na 4 słupach), tablica w rozwidlonym pniu.
- **v3** (wybrana przez krytyka mieszanka): z v2 płot żerdziowy i drogowskaz, z v1 płot z desek, wiklina, słupek, wóz, drewno i stóg.
  Jedna paleta drewna, słupek końcowy grubszy (promień 0.31 u ziemi, 0.29 w środku), krótka deska 2.0 w `_a`, złamana (1.45) tylko w `_b`.

## v3: liczby (sloty, osie i `turn` jak w tabeli niżej)
| Rzecz | tris / siatki | limit | Pudło (x; y; z) |
|---|---|---|---|
| plot_zerdzie_a / _b | 89 / 89, 2 | 90, 2 | ±2.7; ±0.49 / 0.51; −1..2.8 |
| plot_deski_a / _b | 87 / 87, 2 | 90, 2 | ±2.7; ±0.43 / 0.39; −1..2.8 |
| plot_wiklina_a / _b | 87 / 87, 2 | 90, 2 | ±2.7; ±0.44 / 0.52; −1..2.8 |
| slupek | 23, 1 | 30, 1 | ±0.3; ±0.29; −1..2.8 |
| woz | 600, 5 | 600, 5 | ±2.19; −4.95..2.85; 0..3.84 |
| drewno | 598, 4 | 600, 5 | ±2.2; ±1.51; 0..3.2 |
| stog | 516, 4 | 600, 5 | ±2.3; ±2.28; 0..5.63 |
| drogowskaz | 349, 4 | 400, 4 | ±4.2; ±1.0; 0..8.46 |

Kolory v3, zmienione względem listy na końcu: wszystkie płoty, słupki i kora **#564A3E** (Wood, także deski płotu: słupek i deski to jedna
siatka, więc mają wspólny kolor i materiał); deski wozu, daszka drewna i tablicy **#74654F** (WoodPlanks); dyszle, koła i belki bez zmian #3B2C20.
Nazwy do importu v3 mają numer 04 (`city_fencerail_04`, `_04b` …).

## Osie i pivot
1 jednostka = 1 stud, Blender Z w górę, front −Y. GLB: (x, y, z) → (x, z, −y), czyli bez obrotu Blender +X = lokalne +X slotu,
−Y = lokalne +Z. Zero modelu = grunt. **Pivot gry = środek dolnej krawędzi pudła**: wszystkie modele są na nim wyśrodkowane
(anchor 0,0), oprócz wozu (y −1.05), którego slot już ma to przesunięcie.

| Rzecz (siatki `pod_…`) | v1 tris / siatki | v2 | limit | Pudło (x; y; z) v1 | Slot, `turn` |
|---|---|---|---|---|---|
| plot_zerdzie_a / _b | 78 / 79, 2 | 89 / 89, 2 | 90, 2 | ±2.7; ±0.41 / 0.47; −1..2.8 | `prop:fenceRail`, height 3.8, 0 |
| plot_deski_a / _b | 87 / 87, 2 | 90 / 90, 2 | 90, 2 | ±2.7; ±0.42 / 0.38; −1..2.8 | `prop:fencePicket`, height 3.8, 0 |
| plot_wiklina_a / _b | 87 / 87, 2 | 81 / 81, 2 | 90, 2 | ±2.7; ±0.44 / 0.52; −1..2.8 | `prop:fenceWattle`, height 3.8, 0 |
| slupek | 23, 1 | 30, 1 | 30, 1 | ±0.24; ±0.23; −1..2.8 | `prop:fencePost`, height 3.8, 0 |
| woz | 600, 5 | 512, 5 | 600, 5 | ±2.19; −4.95..2.85; 0..3.84 | `prop:cart`, width 7.8, **180** (jak dziś) |
| drewno | 598, 4 | 428, 4 | 600, 5 | ±2.2; ±1.51; 0..3.2 | `prop:woodpile`, height 3.2, 0 |
| stog | 516, 4 | 586, 4 | 600, 5 | ±2.3; ±2.28; 0..5.63 | `prop:haystack`, **width 2.3** (r = 2 → 1:1) |
| drogowskaz | 313, 4 | 349, 4 | 400, 4 | ±4.18; ±0.72; 0..8.46 | `Prefabs.signpost`, `SIGN_MODEL_HEIGHT` 8.46 |

v2: te same pudła poza grubością płotów (y do ±0.63), wozem (x ±2.21, z 3.78), brogiem (wys. ok. 6.7) i drogowskazem (x ±4.2, y ±1.0).

## Płoty
- Przęsło ma nominalnie 5.4, tak jak modele dzisiejsze (nie 4): `KitSeat.stretch` rozciąga 0.6–1.6×, więc bez szpar obsługuje
  3.24–8.64, a `Parts.fence` stawia słupki co 4–8 (krótkie resztki 1–3.2 wystają poza koniec, tak samo jak dziś).
  Skala 1:1, przęsło 4 studów = 0.74×.
- Słupek na końcu −X (środek x −2.5, bok płasko na −2.7), żerdzie kończą się równo na +2.7, więc dotykają słupka następnego przęsła.
  Ziemia z = 0, słupek 1 stud pod ziemią. Trawa u stóp jest w siatce `_trawa__Grass`.
- `_a` i `_b` to dwa warianty tego samego płotu (inne wysokości, złamana żerdź), żeby 1500 przęseł nie było identycznych. Propozycja:
  dwa warianty w slocie z wagami 2 i 1, `yaw = false`. Gdy ma być jeden model, wystarczy `_a`.
- Nazwy do importu (v1 = 02, v2 = 03): `city_fencerail_02`, `_02b`, `city_fencepicket_02`, `_02b`, `city_fencewattle_02`, `_02b`,
  `city_fencepost_02`, `city_cart_02`, `city_woodpile_02`, `city_haystack_02`, `city_signpost_02`. Tylko miasto: klucz `city = {…}` w
  slocie, `default` zostaje przy `common_*`.

## Wóz, drewno, siano
- Wóz: dyszle do Blender −Y (po `turn = 180` lokalne −Z), oś kół y 0.6, z 1.4, koła Ø 2.8 na x ±1.88. Cały wóz oparty na dyszlach.
- Drewno rozciąga się wzdłuż X (4.4 nominalnie: 2.64–7.04 bez szpar). v1 ma czoła polan z obu stron, więc każda strona może stać do ściany.
- Stóg: v1 wysoki na ok. 2.8 r, bróg v2 na ok. 3.35 r; pod dachem i konarami sprawdzić miejsce.

## Drogowskaz: miejsce na napis
- Prostokąt **7.0 × 2.6, środek na wysokości 6** (x −3.4..3.4 wolne między listwami, z 4.7..7.3), po obu stronach, płaszczyzna y = 0,
  deski w ±0.1: niewidzialna tablica gry 0.3 grubości stoi tuż przed nimi, bez zmian w `SignController`.
- Model ma jeden słup na środku. `Prefabs.signpost` stawia dziś dwa niewidzialne słupki na x ±3.75 (`SIGN_POST_X`): dla tego modelu dać
  jeden `0.8 × 4.5 × 0.8` na środku (inaczej gracz zderza się z powietrzem). `SIGN_MODEL` tylko w mieście, inne mapy zostają.

## Kolizja
Bez zmian: ukryte klocki generatora (płot: słupek i żerdzie, wóz: skrzynia, drewno: walce, siano bez kolizji). Kolizji z siatek nie włączać;
`CanCollide = false` na trawie, sianie i workach. Jeśli slot ma używać klocków, dopisać go do `Kit.KEEP_PIECES`.

## Kolory (materiał Roblox)
żerdzie #665847, wiklina #5E4E38, słupek #574B3F, kora #4A3F35, belki #3B2C20, czoła cięcia #7F6A4A (Wood); deski #6B5D4C (WoodPlanks);
gont #463A33 (RoofShingles); żelazo #2A2A2E (Metal); worki #857658, siano #857244, siano_ciemne #6C5A36, strzecha #6F5D42 (Fabric);
kamień #67625A (Slate); trawa #4C6A3C (Grass). Dopisać do `Data/KitColors`.

## Treść
Koła mają 7 szprych (bez krzyża), żadnych X ani + z żerdzi, zastrzały drogowskazu symetryczne (nie szubienica), widły drewniane oparte o stóg.
Źdźbła trawy są dwustronne, kosmyki siana jednostronne na bryle.
