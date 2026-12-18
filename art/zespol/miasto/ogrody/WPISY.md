# Ogrody (miasto.ogrody, R11) v1 i v2: wpisy dla integracji

Zieleń podwórek pod murem (brief R11 pkt 2): sześć osobnych modeli, każdy na własnej płycie darni / ściółki grubości
0.2, która zakrywa gołą ziemię. Źródło: `python3 art/zespol/miasto/ogrody/build.py --variant 1|2 [--render 1,2,cells]`,
montaż `python3 art/zespol/miasto/ogrody/karta.py 1|2` (robi `vN_3.png` = siatka 6 zbliżeń z nazwami i `vN_karta.jpg`).
Rendery: Cycles CPU, 32 próbki + odszumianie (Eevee w kontenerze nie startuje: brak EGL/GPU), wieczór stylu C.

- **v1 „ogród przydomowy”**: plecionka z wikliny, drewniana pergola z winoroślą i winogronami, jabłoń, okrągły klomb
  w polnych kamieniach, skrzyniowy kompostownik z deszczułek.
- **v2 „ogród ziołowy w murkach”**: suche murki z kamienia zamiast płotków, żywopłot cisowy na kamiennej podmurówce,
  kwadratowy klomb z lawendą i zegarem słonecznym, pergola na kamiennych filarach z różami pnącymi i latarenką, grusza
  w kamiennym kręgu do siedzenia, ogród ziołowy ze ślimakiem ziołowym, kompost w trzech murkach + kosz na liście.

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

Liście korony, róże i pnącza wystają do ok. 0.5 poza nominalną podstawę (8 × 6, 6 × 6, 10 × 8); płyty darni trzymają
wymiar z briefu.

## Światło
- 0 PointLight. Latarenki pergoli (`ogr_pergola_okna__Neon`) świecą tylko Neonem; jeśli gra chce plamę światła:
  PointLight ok. (0, 4.7, 2.35) lokalnie v1 / (−1.75, 3.3, 2.35) v2 (Roblox), 255,186,110, Range 14, Brightness 1.6.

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
`build.py`, `karta.py`, `v1.glb`, `v2.glb`, `v1_*.glb`, `v2_*.glb`, `v1_1..3.png`, `v2_1..3.png` (1: 3/4 z przodu,
2: z tyłu/boku, 3: siatka zbliżeń sześciu modeli), `v1_karta.jpg`, `v2_karta.jpg`. Kadry `cells/` nie są commitowane.
