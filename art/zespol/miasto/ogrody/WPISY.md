# Ogrody (miasto.ogrody, R11) v1–v4: wpisy dla integracji

Zieleń podwórek pod murem (brief R11 pkt 2): sześć osobnych modeli, każdy na własnej płycie darni / ściółki grubości
0.2, która zakrywa gołą ziemię. Źródło: `python3 art/zespol/miasto/ogrody/build.py --variant 1|2|3|4 [--render 1,2,cells]`,
montaż `python3 art/zespol/miasto/ogrody/karta.py 1|2|3|4` (robi `vN_3.png` = siatka 6 zbliżeń z nazwami i `vN_karta.jpg`).
Rendery: Cycles CPU, 32 próbki + odszumianie (Eevee w kontenerze nie startuje: brak EGL/GPU), wieczór stylu C.

- **v1 „ogród przydomowy”**: plecionka z wikliny, drewniana pergola z winoroślą i winogronami, jabłoń, okrągły klomb
  w polnych kamieniach, skrzyniowy kompostownik z deszczułek.
- **v2 „ogród ziołowy w murkach”**: suche murki z kamienia zamiast płotków, żywopłot cisowy na kamiennej podmurówce,
  kwadratowy klomb z lawendą i zegarem słonecznym, pergola na kamiennych filarach z różami pnącymi i latarenką, grusza
  w kamiennym kręgu do siedzenia, ogród ziołowy ze ślimakiem ziołowym, kompost w trzech murkach + kosz na liście.

- **v3 „ogród przydomowy z pergolą różaną”** (styl v1 + najmocniejsze bryły v2 + poprawki krytyka): żywopłot jako
  prostopadłościan 8 × 1.6 × 3 z płaskim wierzchem, ściętymi górnymi krawędziami 0.3 i 5 kępami, liście o 15 % jaśniejsze;
  klomb w obrzeżu z beżowo-szarych kamieni (3 odcienie, ciemniejsza zabrudzona dolna warstwa bez szczelin) z niską
  kamienną donicą pośrodku (szer. 2.2, wys. 0.66), bez zegara i słupków; drewniana pergola v1 z różami pnącymi v2
  i latarenką Neon; jabłoń z koroną z 6 spłaszczonych gładkich brył w 2 zieleniach, 12 owoców 0.6 (czerwone
  i pomarańczowe) na zewnątrz korony + 4 w trawie + kosz; grządki w plecionce wys. 1.2; kompostownik v1. Darń / ściółka
  0.2 pod każdym modelem, min. 0.5 poza obrys części stojących na ziemi (skrypt drukuje zapas dla każdego modelu).

- **v4 „ogród przydomowy III”** (v3 + poprawki krytyka v3, „poważne fantasy, nie kreskówka”): żywopłot bez kul, boki
  i wierzch to siatka co ok. 0.7 × 0.5 z wierzchołkami przesuniętymi losowo o 0.15–0.25 wzdłuż normalnej i fasetami
  liści (każdy czworokąt na 4 trójkąty wokół wypchniętego środka), górna krawędź sfazowana 0.32 i nierówna ±0.2, końce
  ±4 płaskie z tym samym profilem (łączenie co 8), drobne gałązki łamią obrys; zieleń w 3 tonach ok. 18 % ciemniejsza
  i 25 % mniej nasycona (#435B3E / #58724D / #324530); pod spodem zielona darń ±1.73 (v3: ściółka ±1.46). Jabłoń:
  owoce r 0.15 (v3: 0.3), 9 w koronie + 3 na ziemi, korona 2 tony ciemniejsza (#3F6432 / #5A7E43) ze spodem #2E4727,
  pień przy ziemi r 1.05 (v3: 0.75) + 4 korzenie. Grządki: prawdziwa plecionka 1.2 (paliki co ok. 1.05, 5 prętów
  wikliny r 0.1 na przemian przed i za palikiem, sąsiednie pręty w przeciwnej fazie), obrzeża grządek z okrąglaków
  zamiast desek, cały ogródek na zielonej darni. Kompost: niska kopa (wys. 1.1, ścianki 1.7) w 2 ciemnych brązach
  (#3A2C20 / #4E3B2A) + 14 płaskich liści w kolorze rdzy, na zielonej darni. Klomb: w donicy 8 wysokich kwiatów
  (malwy / ostróżki) 1.6–1.9 nad rantem. Pergola bez zmian (funkcja v3).

## Pliki GLB i pivot
- Osobno: `vN_zywoplot.glb`, `vN_klomb.glb`, `vN_pergola.glb`, `vN_drzewko.glb`, `vN_grzadki.glb`, `vN_kompost.glb`.
  Każdy ma pusty węzeł-rodzic `ogr_<model>` w (0, 0, 0) i siatki-dzieci `ogr_<model>_<materiał>__<MateriałRoblox>`
  (jedna siatka = jeden materiał, kolor w materiale, bez tekstur).
- Pivot = środek podstawy na poziomie gruntu (spód płyty darni), front = −Y w Blenderze = −Z w Roblox (Y w górę).
  Importer Roblox stawia pivot w środku obwiedni: ustaw `Model.WorldPivot` na pozycję rodzica.
- `vN.glb` = cały zestaw w układzie podwórka z renderu (jeden moduł żywopłotu), tylko do podglądu.
- **Żywopłot to moduł 8 studów**: końce płaskie w x = ±4, szum kształtu okresowy co 8, więc moduły stawiane co 8 wzdłuż
  osi X łączą się bez szwu (na renderze 3 moduły w rzędzie). Płyta ściółki też kończy się prosto na ±4.

## Budżet (zmierzone; limit 2000 trójkątów; 0 PointLight)
| v | model | trójkąty | siatki | obwiednia X × Y (Blender, studs) | wys. |
|---|---|---|---|---|---|
| 1 | zywoplot: żywopłot grabowy, moduł 8 | 1250 | 9 | −4.00..4.00 × −1.46..1.43 | 3.05 |
| 1 | klomb: okrągły klomb w 15 polnych kamieniach, kula bukszpanu | 1218 | 15 | −3.00..3.00 × −3.00..2.97 | 2.39 |
| 1 | pergola: 6 słupów, zastrzały, winorośl, winogrona, ławka, latarenka Neon | 1670 | 19 | −4.00..4.00 × −3.18..3.00 | 7.31 |
| 1 | drzewko: jabłoń, 10 brył korony, 18 jabłek, kosz, spady | 1074 | 11 | −4.27..4.50 × −3.60..3.80 | 10.41 |
| 1 | grzadki: plecionka z furtką, 2 grządki w deskach, kapusta, marchew, fasola na tyczkach | 1696 | 17 | −5.05..5.06 × −4.12..3.98 | 3.88 |
| 1 | kompost: skrzynia z deszczułek, kopa liści, widły, kosz wiklinowy | 693 | 14 | −2.84..3.00 × −2.58..2.59 | 3.67 |
| 2 | zywoplot: cis na murku z kamienia, moduł 8 | 929 | 12 | −4.06..4.02 × −1.50..1.51 | 3.12 |
| 2 | klomb: kwadratowy murek, lawenda, szałwia, zegar słoneczny | 1670 | 11 | −3.00..3.00 × −3.00..2.98 | 3.39 |
| 2 | pergola: 4 kamienne filary, belki, róże pnące, kamienna ława, latarenka Neon | 1858 | 14 | −4.00..3.99 × −3.50..2.96 | 7.28 |
| 2 | drzewko: grusza w kamiennym kręgu (siedzisko), 16 gruszek, skrzynka | 1395 | 17 | −3.80..3.80 × −3.70..3.80 | 10.45 |
| 2 | grzadki: murki z bramką i kulami, 2 grządki ziół, ślimak ziołowy, koryto | 1957 | 13 | −5.00..5.00 × −4.00..4.01 | 2.30 |
| 2 | kompost: trzy murki, deski z przodu, kopa liści, grabie, kosz na liście | 754 | 13 | −3.02..2.90 × −2.58..2.58 | 3.19 |
| 3 | zywoplot: strzyżony prostopadłościan, fazy 0.3, 5 kęp, moduł 8 | 640 | 9 | −4.00..4.00 × −1.46..1.49 | 3.34 |
| 3 | klomb: obrzeże 17 kamieni na brudnej podstawie, niska kamienna donica, 15 kęp kwiatów | 1396 | 15 | −3.05..3.03 × −3.02..2.99 | 2.03 |
| 3 | pergola: 6 słupów, zastrzały, róże pnące, ławka, latarenka Neon | 1796 | 17 | −4.04..4.05 × −3.39..3.05 | 7.29 |
| 3 | drzewko: jabłoń, 6 brył korony (gładkie), 12 + 4 jabłka r 0.3, kosz | 1570 | 12 | −3.29..3.30 × −3.28..3.30 | 9.69 |
| 3 | grzadki: plecionka wys. 1.2 z wejściem, 2 grządki w deskach, kapusta, marchew, fasola | 1491 | 18 | −5.08..5.10 × −4.09..4.08 | 3.63 |
| 3 | kompost: skrzynia z deszczułek, kopa liści, widły, kosz wiklinowy | 699 | 14 | −3.19..3.35 × −2.84..2.70 | 3.67 |
| 4 | zywoplot: szorstka siatka liści, fazy 0.32, bez kul, darń, moduł 8 | 1202 | 9 | −4.00..4.00 × −1.73..1.74 | 3.29 |
| 4 | klomb: obrzeże 17 kamieni, donica z 8 wysokimi kwiatami, 10 kęp | 1608 | 17 | −3.13..3.13 × −3.04..3.05 | 3.39 |
| 4 | pergola: jak v3 | 1796 | 17 | −4.02..4.06 × −3.39..3.04 | 7.33 |
| 4 | drzewko: jabłoń, ciemniejsza korona ze spodem, 9 + 3 jabłka r 0.15, szeroki pień | 1560 | 13 | −3.26..3.30 × −3.29..3.29 | 9.70 |
| 4 | grzadki: plecionka 1.2 (paliki co 1, 5 prętów), obrzeża z okrąglaków, darń | 1835 | 18 | −5.10..5.07 × −4.06..4.09 | 3.57 |
| 4 | kompost: niska kopa w 2 brązach, liście rdzawe, darń | 872 | 15 | −3.17..3.34 × −2.84..2.68 | 3.47 |

v3: zapas darni/ściółki poza obrys części przy gruncie (bez trawy i liści na płycie) zmierzony skryptem: żywopłot
0.53/0.57 w poprzek (końce równo ±4 dla łączenia), klomb ≥ 0.51, pergola ≥ 0.51, drzewko ≥ 0.76, grządki ≥ 0.53,
kompost ≥ 0.54. v4: żywopłot 0.67/0.73 w poprzek, klomb ≥ 0.53, pergola ≥ 0.49, drzewko ≥ 0.80, grządki ≥ 0.51,
kompost ≥ 0.52. Korona drzewa i owoce mają gładkie cieniowanie (reszta płaskie).

Liście korony, róże i pnącza wystają do ok. 0.5 poza nominalną podstawę (8 × 6, 6 × 6, 10 × 8); płyty darni trzymają
wymiar z briefu.

## Światło
- 0 PointLight. Latarenki pergoli (`ogr_pergola_okna__Neon`) świecą tylko Neonem; jeśli gra chce plamę światła:
  PointLight ok. (0, 4.7, 2.35) lokalnie v1, (0, 4.7, 2.3) v3 / (−1.75, 3.3, 2.35) v2 (Roblox), 255,186,110, Range 14, Brightness 1.6.

## Kolizje (propozycja)
- `CanCollide = false`, `CanQuery = false`: płyty darni/ściółki/żwiru, trawa, kwiaty, liście, owoce, winorośl, róże.
- `CollisionFidelity = Box/Hull`: żywopłot (cały moduł jak ściana), murki, słupy i filary pergoli, ławki, pień drzewa,
  skrzynia kompostu, kosze. Ławki pergoli mają siedzisko na wys. ok. 1.3 nad gruntem.

## Treść
- Bez symboli religijnych: słupy i filary kończą się pod belkami (kształt T, nic nie wystaje nad poprzeczkę), oparcia ław
  kończą się pod górną listwą, plecionka nie ma poprzeczek (tylko pręty wikliny między palikami), zegar słoneczny ma
  trójkątny gnomon, bramka ogrodu ziołowego ma kule na filarach. Brak „ścieżek na krzyż” (w v2 ścieżki tworzą U).
- Kolory z palety stylu C; nasycone tylko kwiaty, owoce i latarenka.

## Pliki
`build.py`, `karta.py`, `v1.glb`, `v2.glb`, `v3.glb`, `v4.glb`, `v1_*.glb` … `v4_*.glb`, `v1_1..3.png`, `v2_1..3.png`,
`v3_1..3.png`, `v4_1..3.png` (1: 3/4 z przodu,
2: z tyłu/boku, 3: siatka zbliżeń sześciu modeli), `v1_karta.jpg`, `v2_karta.jpg`, `v3_karta.jpg`, `v4_karta.jpg`. Kadry `cells/` nie są commitowane.
