# miasto.stragany v03: wpisy do plików wspólnych (do przeniesienia przez Producenta / dyrektora-tech)

Do gry: `v03_b.glb` (styl B, dwuspadowy namiot; ostatnia wersja). Starsze: `v02_b.glb`, `v02_a.glb` (styl A
w zapasie, bez poprawek v03), `v01_*`. Źródło: `build.py` (`python3 build.py B` → `v03_b.glb`; `VERSION=v02`
zmienia tylko nazwę pliku, geometria jest już v03).

v03 (po krytyku 3,8): szczyty w szachulcu (słupek + 2 zastrzały, wypełnienie `szczyt*__Plaster` w 3 odcieniach
ok. #9A8F78, sadza pod kalenicą), na każdym kramie latarnia z szybką `latarnia__Neon` (#FFB35C; PointLight tylko
na 3 jak w v02), duży znak towaru na przedniej belce daszku (precel, bela sukna, dzban, ryba 2,6 studa, wianek,
waga), szyld na ramieniu +50%, chleb na ladzie 11 segmentów w 2 tonach z nacięciami, lada: grube dolne końce desek
(`deski_brudne`), przetarta krawędź blatu (`blat_przetarty`), płótno z ugięciem 0,34 między krokwiami, łaty
(`lata__Fabric`) i zacieki (`zacieki__Fabric`) przy dolnej krawędzi.

## Węzły (każdy osobny obiekt w GLB; pivot = środek podstawy na gruncie, przód = klient)
Blender −Y = przód kramu (lada). Słupki i fartuch lady schodzą 1,5 / 1,0 studa pod Z 0, żeby na pochyłym bruku nie było
szpary (osadzić węzeł tak, by Z 0 = grunt w środku podstawy).

| Węzeł | Co | Podstawa | Wys. B | Tri B (v03) |
|---|---|---|---|---|
| `city_stall_bread_01` | piekarz: bochenki (na ladzie 11-segmentowe), chałki, precle na drążku, kosze bułek, worki mąki; znak: wielki precel | 10 × 5 | 14,6 | 4993 |
| `city_stall_cloth_01` | sukiennik: bele sukna, rozwinięte poły, plisowane tkaniny, półki ze złożonym suknem; znak: rozwinięta bela | 10 × 5 | 14,6 | 4414 |
| `city_stall_pottery_01` | garncarz: półka 3-stopniowa z dzbanami, misami, talerzami; stągwie; znak: duży dzban | 10 × 5 | 14,6 | 4976 |
| `city_stall_fish_01` | rybak: skrzynie z lodem i rybami, ryby na hakach, waga, beczka z lodem, liny (bez krwi); znak: ryba 2,6 | 10 × 5 | 14,6 | 4979 |
| `city_stall_herbs_01` | zielarz / owoce: kosze jabłek i gruszek, kapusty, wianki, pęki ziół pod belką; znak: wianek ziół | 10 × 5 | 14,6 | 4990 |
| `city_stall_general_01` | handlarz: worki, skrzynie, beczka, waga, skrzynia okuta, półki; znak: waga | 10 × 5 | 14,6 | 4973 |
| `city_market_cart_01` | wóz z towarem (worki, skrzynie, beczka, plandeka z linami) | 10,5 × 4,4 | 5,0 | 1780 |
| `city_market_barrels_01` | 4 beczki (jedna leży, jedna z wodą), czerpak, worek | 6 × 4,4 | 2,8 | 948 |
| `city_market_crates_01` | stos 5 skrzyń, otwarta skrzynia ze słomą i kapustą | 5,7 × 3,5 | 4,2 | 942 |
| `city_market_applebasket_01` | duży kosz jabłek z pałąkiem, kosz gruszek, deska | 3,5 × 2,7 | 1,8 | 640 |
| `city_market_basketrack_01` | wieszak (dwie kozły) z 5 wiszącymi koszami, stos koszy | 4,5 × 2,6 | 5,7 | 1322 |
| `city_market_priceboard_01` | tablica-kozioł z cenami kredą (bez liter: piktogramy i kreski) | 2,6 × 1,7 | 4,0 | 668 |
| `city_market_well_01` | kamienna studnia z daszkiem z łupka, kołowrót, wiadro, koryto obok | 10 × 6 | 7,8 | 1144 |
| `city_market_table_01` | zadaszony stół z ławami, kufle, dzban, chleb, lampion pod płótnem | 7,8 × 6,3 | 8,2 | 1326 |

Gabaryt kramu B: 15,8 (x) × 10,6 (y) × 16,1 (z od −1,5); szerszy niż podstawa przez szyld na żelaznym ramieniu
(v03: 2,85 × 1,95, wysięg 3,75) i linki daszku. Znak towaru stoi na belce przedniego daszku (y −5,6, z 5,9–8,8),
nad głową NPC.
Siatki: `<prefiks>_<część>__<MateriałRoblox>` (prefiks: bread, cloth, pottery, fish, herbs, general, cart, barrels,
crates, apples, rack, board, well, table). Brak siatek `dach_*` (nie ma wnętrz). Kolizja: tylko lada i słupki
(`*_belki__Wood`, `*_deski*`), towar i płótno bez kolizji.

## Światła (PointLight 255,186,110, Brightness 2.2, Range 16; 4 w całym zestawie, w limicie propu ≤ 6)
Latarnie na pastorałach stoją na wszystkich 6 kramach (szybka `<prefiks>_latarnia__Neon`, rdzeń `ogien__Neon`);
sukiennik, rybak i zielarz świecą samym Neonem, bez PointLight.
| Węzeł | Pozycja lokalna Blender (x, y, z) → w grze (x, z, −y) | Styl |
|---|---|---|
| `city_stall_bread_01` | (3,45; −2,00; 4,85) w obu stylach | latarnia na żelaznym pastorale na prawym rogu lady |
| `city_stall_pottery_01` | jw. | |
| `city_stall_general_01` | jw. | |
| `city_market_table_01` | (0; 0; 5,81) | lampion pod płótnem |

## src/shared/Data/Town/city.luau (sekcja `stalls`, propozycja dla `miasto.uklad`)
- Kolor `color` straganów zostaje tylko jako dane awaryjne; nowy model ma własne barwy daszków (paleta C, przygaszone):
  bread #A27A36 (ochra), cloth #5E3A52 (śliwka), pottery #8A3A30 (marzanna), fish #2F5E5E (morski), herbs #4F6A3A
  (mech), general/merchant #2F3F66 (indygo). Lamówka/dagi o ~30% ciemniejsze.
- Mapowanie: `stall_bread` → `city_stall_bread_01`, `stall_cloth` → `cloth`, `stall_pottery` → `pottery`,
  `stall_fish` → `fish`, `stall_merchant` → `general`, `stall_backpacker` → `general` (albo `cloth`; plecaki jako
  osobny szyld z `miasto.szyldy`), nowy `stall_herbs` → `herbs`.
- NPC dalej 6 studów przed środkiem kramu (styl B: pod przednim płótnem, które sięga 5,6 przed środek; głowa NPC 5,5 <
  dół falbany ok. 5,9).
- Ustawienie (v03, render): dwa rzędy w jodełkę, każdy kram obrócony o 45° do alejki i w stronę wejścia na
  plac (rozstaw 13 wzdłuż, 24 między osiami rzędów), żeby lady i znaki towaru patrzyły na nadchodzącego gracza.
- Propy placu wokół hali (kolejność ważności): studnia na środku rynku, wóz przy wjeździe w uliczkę, tablica z cenami
  przy kramach, stół zadaszony przy hali, beczki/skrzynie/kosze między kramami.

## src/shared/Data/Kit.luau (propozycja)
```
["prop:stallBread"]   = { fit = "height", size = <wys. wybranego stylu>, city = { fixed("city_stall_bread_01", 0) } },
... (cloth, pottery, fish, herbs, general analogicznie)
["prop:marketCart"]   = { fit = "height", size = 5.0,  default = { fixed("city_market_cart_01", 0) } },
["prop:marketWell"]   = { fit = "height", size = 7.8,  default = { fixed("city_market_well_01", 0) } },
["prop:marketTable"]  = { fit = "height", size = 8.2,  default = { fixed("city_market_table_01", 0) } },
```
`prop:stallFruit` (`city_stall_01`) można zastąpić `city_stall_herbs_01`.

## src/shared/Data/KitColors.luau
Każda siatka ma jeden kolor z palety w `build.py` (`mat(...)`). Wygenerowanie tabeli: `COLORS=1 python3 build.py B`
drukuje wiersze `KITCOLORS <węzeł> {część: kolor}` do przeklejenia.

## docs/zespol/miasto/KARTA.md (tabela Rzeczy)
| `miasto.stragany` | modelarz-blender | `art/zespol/miasto/stragany/` | v3 (B) | krytyk 3,8 dla v2 (POPRAWKA); v3 po poprawkach | do oceny |
