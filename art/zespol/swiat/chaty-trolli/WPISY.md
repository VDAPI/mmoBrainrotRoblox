# swiat.chaty-trolli v3: Wioska Trolli na Bagnie

## Co się zmieniło (v02 → v03)
- **Sześć chat, sześć rodzajów** (zamiast sześciu kopii okrągłej chatki): B wysoka z krzywym stożkiem jak kapelusz, C wokół
  martwego drzewa, D namiot ze skór na żerdziach, E pod skorupą olbrzymiego żółwia, F krzywa buda ze złomu i łat,
  G na wpół zatopiona w bagnie. Dom wodza (A) z rogatą czaszką, kocioł i układ kładek zostają.
- **Totem**: wielki, krzywy, z kamieni bez szpar, z porożem na szczycie; punkt orientacyjny widoczny od wejścia.
- **Miejsce Elity na brzegu**: tron wodza w czaszce bestii, krąg kłów, pień z trofeum, tarcze, bęben, dwie misy ognia.
- Brama z dwóch kłów, cięższe i nierówne kładki, suszarnie ryb, dzwonki z kości, więcierze i klatki, korzenie, błoto, dłubanka.
- Dawne dodatki `dressing_troll_village_*` są wbudowane w model (wpis w `Dressing.luau` usunięty).
- **Poprawka po krytyce 85 (2026-12-26)**: szeroki tron z oparciem, poręczami i skórą, czaszka nad nim o ok. 6 wyżej w grze i cofnięta;
  kły drzwi domu wodza kończą się pod okapem, jego czaszka leży na dwóch belkach; czaszki mają nos z dwóch zagłębień; chata G bez bali
  w strzesze, grzyby na progu; tarcze i kły kręgu odsunięte od mis ognia; brzeg kręgu Elity: deski, ślady pazurów, połamana broń, kości
  (bez kolizji); ściany chat w dwóch nowych brązach; dachy bez czarnych szpar; lilie tylko na wodzie.
- Bez krwi, szubienic, wiszących postaci, prawdziwych run i symboli religijnych.

## Liczby
- 31 495 trójkątów (v02: 30 763), 47 siatek, największa 3 797; 28 świateł, 161 brył kolizji.
- Zasięg X −58…54, Y −67…45, wysokość −4…46 (Blender); w grze × 1.45. Woda = 0, błoto placu ok. 1.4.
- Wolne koła w grze: plac 23.6 (v02: 23.1), Elita 20.2 (20.1); wejście 24, przejście plac–Elita 28.

## Pliki
- `build.py` (źródło; `--fast` bez usuwania niewidocznych ścian), `v03.glb`, `../do_importu/world_troll_village_01.glb`.
- `pokaz.py <zrzut z world_audit> v03.glb <prefiks> [ujęcia]`: rendery w skali gry na prawdziwym terenie; `montage.py v03`.
- Kolizje, światła i efekty idą z `build.py` przez `troll_solids` w `tools/kit/world_models.py`.
- Teren: cztery `pads` (błoto 0.45 pod modelem) i `holes` z płytką wodą pod chatami w `WorldModels/init.luau`.
