# Wpisy do plików wspólnych: swiat.nawiedzone-ruiny v02 (2026-12-25)

Nowy projekt dworu rodu Vael w tym samym obrysie co v01 (ten sam początek układu, zwrot, wysokość gruntu, brama,
wielka sala, wieża, krużganek, cmentarz, krypta, kuchnia, mur). Stare pliki `v01*` zostają obok. Opis v01 jest w historii gita.

## Co opowiada miejsce
W danych: `duskwood_ruins`, poziom 24–31, widma lasu i ghule, Elita „Mglista Zjawa”. Zadanie z żetonami służby mówi, kim są
widma: to dawna służba domu w fartuchach, z numerowanymi mosiężnymi żetonami. Dlatego:
- **Brama:** dwoje kamiennych służących w czepkach i fartuchach, z latarniami w rękach, jedno bez głowy (głowa w czepku leży obok).
- **Dziedziniec:** fontanna z Panią domu w sukni balowej, z upiętymi włosami; w wyciągniętej dłoni trzyma zimny płomień; plac widm ze spiralą w bruku.
- **Wielka sala** (niski, ułamany skosem szczyt z szerokim prostokątnym oknem, wysoki komin nad kominkiem, żyrandol z zimnym światłem): stół nakryty dla nieobecnych, zimny kominek, meble
  pod prześcieradłami, obrazy, zegar, zawalony dach.
- **Miejsce Elity:** sala taneczna pod gołym niebem: marmurowa szachownica w kręgu, pęknięte lustro, kolumny, harfa; naprzeciw lustra
  wysoka kolumna i jej złamana para z podartą kotarą.
- **Kuchnia:** tablica z żetonami (cztery haki puste), trzy fartuchy, dzwonki pokojowe, kocioł na zimnym ogniu.
- **Wieża:** wysoka, rozdarta od południa, z zimnym ogniem straży w szkielecie dachu (hełm ułamany nierówno, bez sterczyny, z wiszącym płatem łupku) i biblioteką na dole.
- **Cmentarz:** nagrobki z kręgami i spiralami, dwa grobowce, jeden otwarty. **Krypta:** schody, uchylone drzwi, światło.

## Pliki
- `build.py` (`--shots 1234 --samples 24 --threads 1`, `--no-render`), `v02.glb`, `v02_1..4.png`, `montage.py`, `v02_montaz.png`.
- 31 957 trójkątów (GLB do gry: 31 961, liczba waha się o kilka między przebiegami), 48 siatek `ruiny_<element>` (każda poniżej 5 tys.), znacznik `world_haunted_ruins_01__ref`.
- Z ziemią: x −62,3…61,7; y −61,7…57,3; wys. 42,8 (komin sali; przed poprawką iglica 54,8; v01: 29,6); dno krypty −4,5.
  Przedni brzeg ziemi jest o ok. 4 dłuższy niż w v01.

## Miary (świat, `tools/world_room.py`)
| | v01 | v02 |
| --- | --- | --- |
| plac widm, wolny promień | 31,8 | 31,4 |
| miejsce Elity, wolny promień | 23,1 | 22,6 |
| wejście, szerokość | 12 | 12 |
| od placu do Elity | 36 | 28 |

Położenie w `Data/WorldModels/init.luau` bez zmian (plac, Elita, brama, drzwi, dziura krypty x 42, y 34,825).

## Do gry
- Kolizje, światła (16), dwa efekty zimnego ognia, przezroczystość i cienie: `tools/kit/world_models.py`, wpis `world_haunted_ruins_01`.
- Teren idzie za ziemią modelu (`relief`). Zestaw ozdób (`Dressing.luau`) dla tego miejsca usunięty: drzewo, dwa głazy i krąg
  zastępują własne elementy modelu.
- Bez krzyży, run, kresek, szubienic, krwi i czaszek. Czerwona postać jest tylko na renderach.

## Poprawki po niezależnej krytyce (2026-12-25)
Front sali z iglicą czytał się jak ruina gotyckiego kościoła. Teraz ma być domem: okno bez łuku i maswerku, niższy dach, komin
wyższy od wieży, ułamany hełm wieży, bez schodkowych przypór na froncie. Ściany zakryte w całości przez inne bryły są usuwane
przed eksportem (`drop_buried`).

## Druga runda krytyki (2026-12-25)
- **Dziury w murach:** przyczyną był `masonry`, nie `drop_buried`. Kamienie przy łukach pochylały się wszystkie, a ich wierzch był
  ucinany do oparcia warstwy niżej, stąd czarne kliny; spoiny 0,06 przepuszczały światło na wylot. Teraz spoiny są pionowe, pochyla się tylko krawędź
  przy łuku, sąsiednie kamienie zachodzą na siebie, a stopa warstwy wchodzi w tę niżej. Tak samo poprawiona wieża i trzon komina.
- **Szczyt sali:** kamienie nakrywy bez przerw, ostatni leży na murze.
- **Okno:** dwa słupki zamiast krat (jeden ułamany), otwarta okiennica z desek i druga, wisząca na jednym zawiasie.
- **Pani:** tępa broda, dłoń pod misą z płomieniem.
- `drop_buried` usuwa też spody leżące tuż nad czymś pełnym (budżet trójkątów).

## Trzecia runda krytyki (2026-12-25)
- **Sztandary:** fioletowy wisiał obok ułamanego muru; teraz cały drążek i płótno są na murze między drzwiami a urwaną krawędzią
  (x 5,2…8,3, drążek 10,4 nad posadzką). Granatowy zszedł o 1,4, żeby drążek nie wystawał nad skos szczytu.
- **Okno:** usunięte odłamki szkła w rogach (siatka `ruiny_szyba2`), bo wyglądały jak okrągły otwór za prostokątną ramą.
