# Meble ulic (miasto.meble-ulic, R13) v1 i v2: wpisy dla integracji

Brief R13 punkt 2: zestaw osobnych modeli do ulic i placów miasta. Każda wersja to cały zestaw 7 modeli, każdy
w osobnym GLB. Źródło: `python3 art/zespol/miasto/meble-ulic/build.py --variant 1|2 [--render 1,2,3,cells]`,
karta `python3 art/zespol/miasto/meble-ulic/karta.py 1|2` (1280 × 1080: duży render uliczki + dwa mniejsze).

- **v1 „rzemieślniczy”**: ciemne stare drewno, czerwona dachówka, łamany kamień (zwykłe ulice).
- **v2 „patrycjuszowski”**: ciosany kamień, kute żelazo, łupek, granatowa farba (rynek i dzielnica bogatych).

## Układ GLB
- Plik `vN_<mebel>.glb`, w nim jeden pusty węzeł-rodzic `city_street_<en>_0N` (np. `city_street_signpost_01`)
  i siatki-dzieci `mbl_<mebel>_<materiał>__<MateriałRoblox>` (jedna siatka = jeden materiał, kolor w materiale,
  0 tekstur).
- Pivot = środek podstawy na poziomie gruntu (0, 0, 0), front na −Z w Roblox (−Y w Blenderze), Y w górę, 1 j. = 1 stud.
  Importer ustawia pivot w środku obwiedni: ustaw `Model.WorldPivot` na pozycję rodzica.
- Nazwy do folderu importu (propozycja, jak R11): `city_street_<en>_0N.glb` (zmiana nazwy pliku przy kopiowaniu do
  `do_importu`).

## Budżet (zmierzone; limit 1500 trójkątów, drogowskaz 800)
Wymiary: szerokość X × głębokość (Roblox Z, front −) × wysokość, w studach.

| v | mebel (`city_street_…`) | trójkąty | siatki | X | Z (głęb.) | wys. |
|---|---|---|---|---|---|---|
| 1 | drogowskaz (`signpost_01`): słup na kamieniu, 4 deski-strzałki, latarnia z daszkiem | 404 | 12 | −2.4..2.8 | −1.6..2.5 | 9.5 |
| 1 | studnia (`well_01`): 3 warstwy łamanego kamienia, 2 słupy z zastrzałami, dach z dachówki, kołowrót, 2 wiadra | 1098 | 14 | −3.0..3.1 | −2.9..2.9 | 7.4 |
| 1 | koryto (`trough_01`): koryto z desek na kamieniach, pompa, żerdź do wiązania koni z kółkami | 348 | 13 | −3.6..3.6 | −2.1..1.9 | 4.2 |
| 1 | lawka (`bench_01`): kamienna ławka przy murku ze stopniowanymi końcami, donica z kwiatami | 397 | 10 | −3.3..3.4 | −1.6..1.0 | 3.7 |
| 1 | slup (`postercolumn_01`): tynkowany okrągły słup z afiszami, stożkowy dach z dachówki | 495 | 15 | −2.0..2.0 | −2.0..2.0 | 9.0 |
| 1 | beczki (`rainbarrels_01`): podest, 2 beczki (otwarta z kranem), balia, daszek z rynną z kłody | 858 | 11 | −2.7..3.5 | −1.6..1.8 | 5.4 |
| 1 | wozek (`peddlercart_01`): dwukółka z jabłkami, kapustą, workami, dzbanami, płócienny daszek w pasy, latarenka | 1169 | 15 | −2.0..2.0 | −1.5..3.1 | 6.3 |
| 2 | drogowskaz (`signpost_02`): ośmioboczny kamienny trzon na cokole, maszt, 3 granatowe deski z „rybim ogonem”, latarnia z łupkiem | 506 | 12 | −2.2..1.6 | −2.1..1.8 | 9.0 |
| 2 | studnia (`well_02`): ośmioboczna cembrowina, 4 kute słupki, dzwonowy dach z łupku, bloczek z łańcuchem, stopień | 770 | 12 | −2.8..2.8 | −2.8..3.6 | 8.8 |
| 2 | koryto (`trough_02`): kamienne koryto z płycinami, stela ze stopniowanym szczytem, żelazna rura ze strugą, kółka | 342 | 10 | −3.4..3.2 | −1.8..1.8 | 3.5 |
| 2 | lawka (`bench_02`): ciosana ławka z oparciem i wolutami, 2 kamienne donice z bukszpanem | 407 | 10 | −4.1..4.1 | −1.0..0.9 | 3.0 |
| 2 | slup (`postercolumn_02`): ośmioboczny słup z desek, żelazne obręcze, afisze, szeroki dach z łupku, latarenka na szczycie | 421 | 15 | −2.1..2.1 | −2.1..2.1 | 9.5 |
| 2 | beczki (`rainbarrels_02`): 3 beczki na dwustopniowym cokole, filar z rurą spustową i lejem, mosiężne kraniki | 855 | 11 | −2.6..2.3 | −1.8..2.0 | 7.5 |
| 2 | wozek (`peddlercart_02`): budka na kołach, dach z łupku, opuszczona lada na łańcuchach, podparta okiennica, półki | 1483 | 14 | −2.4..2.6 | −1.4..3.0 | 5.2 |

## Światła (PointLight dodaje gra, GLB ich nie niesie)
Kolor 255,186,110, Brightness 2.2, Range 16–18, Shadows wył. Pozycje lokalne (Roblox, Y w górę):
- v1 drogowskaz: (0.06, 7.85, −0.04); v1 wozek: (1.45, 5.55, 1.05) (mniejsza, Range 12).
- v2 drogowskaz: (0, 7.85, 0); v2 slup: (0, 8.5, 0); v2 wozek: (−1.72, 4.15, 0.93) (Range 12).
- Pozostałe: 0 PointLight (Neon tylko w latarniach).

## Ustawianie
- Drogowskaz: na rogu skrzyżowania (deski celują w różne strony; obrót dowolny). Deski są na 4 (v1) / 3 (v2)
  wysokościach, kąty sąsiednich desek różnią się o ≥ 100°, żadne dwie nie leżą na jednej wysokości naprzeciw siebie.
- Beczki v1 i v2 tyłem (+Z w Roblox) do ściany domu: v2 ma filar z rurą spustową, który powinien dotykać okapu
  (rura kończy się lejem na 7.5).
- Ławka v1 (murek) i v2 (oparcie) tyłem do ściany albo krawędzi placu.
- Studnia i słup ogłoszeniowy na środku placu / poszerzenia ulicy; koryto przy bramie, stajni albo karczmie.

## Kolizje (propozycja)
- `CanCollide = false`: trawa (`lisc`), siano, kwiaty, płótno daszka wózka v1, struga wody, plamy (`blotko`),
  afisze i litery, łańcuch / lina.
- Kolizja `Box`/`Hull`: cembrowiny, koryta, ławki, słupy, beczki, wózki (koła + skrzynia).

## Treść
- Bez krzyży: deski drogowskazów nigdy naprzeciw na jednej wysokości; skrzynki bez listew X/+; koła mają 10 szprych
  (bez wzoru „+”); zwieńczenia to kule i stożki. Bez szubienic: latarnie stoją na słupach, wiadro w studni v1 stoi na
  cembrowinie (lina skośnie), w v2 na cembrowinie pod dachem na 4 słupkach. Bez krwi.

## v3 = v1 + poprawki krytyka (zastępuje v1 w grze)
Źródło: `build.py --variant 3` (flaga `FIX`), karta `karta.py 3`. Ten sam pomysł i te same nazwy węzłów co v1
(`city_street_<en>_01`, siatki `mbl_<mebel>_<materiał>__<Materiał>`), więc pliki v3 podmieniają v1 1:1.
Pivot bez zmian: środek podstawy na gruncie (0, 0, 0).

- **beczki**: daszek dwuspadowy z dachówki na 4 słupach, z oczepami, ściągami, słupkami pod kalenicą i krokwiami
  wystającymi spod okapu (jak w studni). Rynna z kłody leży tuż pod przednim okapem na dwóch ramionach z zastrzałami
  wyprowadzonych z przednich słupów (nie wisi w powietrzu), krótki spust do otwartej beczki.
- **wozek**: daszek z czerwonego płótna w jasne pasy (zamiast jasnego płótna); latarnia zdjęta z kalenicy i postawiona
  na krótkim słupku przykręconym do tylnego prawego narożnika skrzyni (pod okapem).
- **kamień** (studnia, ławka, murek, stopy drogowskazu, koryta, słupa): 3 przybrudzone odcienie (szary, brązowoszary,
  zielonkawoszary), cokół / dolna warstwa = odcień główny × 0.7, 12 zacieków pod cembrowiną studni (z rdzeniem w kamieniu),
  dodatkowe zacieki pod koroną murka, pod krawędzią siedziska i na nogach ławki.
- **drogowskaz**: prawa górna deska podniesiona z 6.1 na 7.15 (odstęp do lewej górnej 1.34 = 2 wysokości deski 0.66),
  słup dłuższy o 1 stud, zastrzały pod latarnią obrócone, żeby nie trafiały w deskę.

| mebel | trójkąty | siatki | X | Z (głęb., front −) | wys. |
|---|---|---|---|---|---|
| drogowskaz | 404 / 800 | 12 | −2.3..2.8 | −1.6..2.5 | 10.5 |
| studnia | 1218 / 1500 | 14 | −3.0..3.1 | −2.8..2.9 | 7.4 |
| koryto | 348 / 1500 | 13 | −3.6..3.6 | −2.1..1.9 | 4.2 |
| lawka | 405 / 1500 | 10 | −3.3..3.4 | −1.6..1.0 | 3.7 |
| slup | 495 / 1500 | 15 | −2.0..2.0 | −2.0..2.0 | 9.0 |
| beczki | 1048 / 1500 | 11 | −2.7..3.5 | −1.2..1.8 | 5.7 |
| wozek | 1215 / 1500 | 15 | −2.0..2.0 | −1.6..3.1 | 5.3 |

Światła v3 (lokalnie, Roblox Y w górę): drogowskaz (0.07, 8.85, −0.05), Range 16–18; wozek (1.20, 3.02, −1.27),
Range 12. Reszta jak v1.
