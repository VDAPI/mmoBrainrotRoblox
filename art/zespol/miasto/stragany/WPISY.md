# miasto.stragany v02: wpisy do plików wspólnych (do przeniesienia przez Producenta / dyrektora-tech)

Do gry: `v02_b.glb` (styl B, dwuspadowy namiot; wybrany po porównaniu A/B). Porównanie: `v01_a.glb` (styl A, pasiaste
płótno) i `v01_b.glb`; `v02_a.glb` to styl A z poprawkami v02, gdyby właściciel wolał A (te same węzły i nazwy).
Źródło: `build.py` (`python3 build.py A|B`, `VERSION=v01` odtwarza pierwszą wersję tylko w przybliżeniu).

## Węzły (każdy osobny obiekt w GLB; pivot = środek podstawy na gruncie, przód = klient)
Blender −Y = przód kramu (lada). Słupki i fartuch lady schodzą 1,5 / 1,0 studa pod Z 0, żeby na pochyłym bruku nie było
szpary (osadzić węzeł tak, by Z 0 = grunt w środku podstawy).

| Węzeł | Co | Podstawa | Wys. A / B | Tri B (v02) |
|---|---|---|---|---|
| `city_stall_bread_01` | piekarz: bochenki, chałki, precle na drążku, kosze bułek, worki mąki, latarnia | 10 × 5 | 9,9 / 14,6 | 4842 |
| `city_stall_cloth_01` | sukiennik: bele sukna, rozwinięte poły, rząd plisowanych tkanin, półki ze złożonym suknem | 10 × 5 | 9,9 / 14,6 | 5084 |
| `city_stall_pottery_01` | garncarz: półka 3-stopniowa z dzbanami, misami, talerzami; duże stągwie, latarnia | 10 × 5 | 9,9 / 14,6 | 4974 |
| `city_stall_fish_01` | rybak: skrzynie z lodem i rybami, ryby na hakach, waga, beczka z lodem, zwoje lin (bez krwi) | 10 × 5 | 9,9 / 14,6 | 5100 |
| `city_stall_herbs_01` | zielarz / owoce: kosze jabłek i gruszek, kapusty, wianki ziół, pęki ziół pod belką | 10 × 5 | 9,9 / 14,6 | 5524 |
| `city_stall_general_01` | handlarz: worki, skrzynie, beczka, waga, skrzynia okuta, półki, latarnia | 10 × 5 | 9,9 / 14,6 | 4794 |
| `city_market_cart_01` | wóz z towarem (worki, skrzynie, beczka, plandeka z linami) | 10,5 × 4,4 | 5,0 | 1940 |
| `city_market_barrels_01` | 4 beczki (jedna leży, jedna z wodą), czerpak, worek | 6 × 4,4 | 2,8 | 1588 |
| `city_market_crates_01` | stos 5 skrzyń, otwarta skrzynia ze słomą i kapustą | 5,7 × 3,5 | 4,2 | 942 |
| `city_market_applebasket_01` | duży kosz jabłek z pałąkiem, kosz gruszek, deska | 3,5 × 2,7 | 1,8 | 716 |
| `city_market_basketrack_01` | wieszak (dwie kozły) z 5 wiszącymi koszami, stos koszy | 4,6 × 2,6 | 5,7 | 1616 |
| `city_market_priceboard_01` | tablica-kozioł z cenami kredą (bez liter: piktogramy i kreski) | 2,6 × 1,7 | 4,0 | 668 |
| `city_market_well_01` | kamienna studnia z daszkiem z łupka, kołowrót, wiadro, koryto obok | 10 × 6 | 7,8 | 1144 |
| `city_market_table_01` | zadaszony stół z ławami, kufle, dzban, chleb, lampion pod płótnem | 7,8 × 6,3 | 8,2 | 1350 |

Rozmiar B jest szerszy (14,6) przez szyld na żelaznym ramieniu i linki daszku; sama podstawa 10 × 5.
Siatki: `<prefiks>_<część>__<MateriałRoblox>` (prefiks: bread, cloth, pottery, fish, herbs, general, cart, barrels,
crates, apples, rack, board, well, table). Brak siatek `dach_*` (nie ma wnętrz). Kolizja: tylko lada i słupki
(`*_belki__Wood`, `*_deski*`), towar i płótno bez kolizji.

## Światła (PointLight 255,186,110, Brightness 2.2, Range 16; 4 w całym zestawie, w limicie propu ≤ 6)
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
| `miasto.stragany` | modelarz-blender | `art/zespol/miasto/stragany/` | v2 (B; A w zapasie) | samoocena 4,0 (krytyk niedostępny) | do oceny |
