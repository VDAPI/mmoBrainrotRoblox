# swiat.krag-kamieni v03 (2026-12-26): Krąg Szeptów od nowa

Po ocenie 70 (mały ołtarz i głóg, pusta tarcza, brak podejścia, mech jak deski). `build_v03.py` (samodzielny), zdjęcia `widoki_v03.py`,
`v03_*.png`. **30 128 trójkątów** (v02: 25 240), 35 siatek `krag_<materiał>` (największa poniżej 6 000), obrys w grze 161 x 239.
Kto tu mieszka: Strażniczka Kręgu, stara rysica z zadania `side_stoneCircle` brata Anzelma („starsza niż kapliczka”).

- **Krąg olbrzymów** wyrzeźbionych przez wiatr, każdy inny (świat, nad szczytem wzgórza): Wielka Brama (nadproże 46 długie, prześwit 25),
  Mała Brama z drewnianymi piszczałkami, Harfa ze szczelinami, Grzywacz pochylony nad placem, Przysadzisty, Bliźniaki (40 i 48, największy kamień
  rozdarty przez głóg), Flet, Pochylone Nadproże nad legowiskiem, Leżący w trzech kawałkach na zboczu. Otwory są na wylot, w ślepych
  jamach nikłe zimne światło (`krag_runa`). Zamiast świecących znaków stare rowki: spirale i linie wiatru.
- **Głóg** w kwiatach wyrasta między Bliźniakami, obejmuje je konarami, a jeden przechodzi przez oko kamienia; szczyt 78 nad podstawą modelu.
- **Zagłębiony plac** (3,5 poniżej kręgu): bruk z wielką spiralą, dwa kamienne progi, pod korzeniami kamień ofiarny 20 x 9.
- **Podejście**: trzy biegi wydeptanych stopni szerokości ok. 14 między mniejszymi kamieniami, na dole Kamienna Rysica i jej rozbita siostra.
- **Legowisko**: posłanie z trawy pod nadprożem, ślady pazurów na słupie, tropy od wejścia. Na zboczach siedem skał z półkami i wnękami.
- **Teren**: wzgórze, plac i grzbiet alei to siatka modelu (`krag_trawa*`, `krag_ziemia*`), teren gry idzie za nią (`relief`), więc `pads` są puste.
  Brzeg siatki dochodzi do gołego wzgórza z `teren_v03.json`; po zmianie `Lands/millvale`:
  `lune run art/zespol/swiat/krag-kamieni/teren_v03.luau > art/zespol/swiat/krag-kamieni/teren_v03.json`, potem `build_v03.py`.
- **Kolizje**: `SOLIDS` z `build_v03.py`, pudełka warstwami wysokości z tej samej bryły co siatka. Rysica z zadania (`foe`) stoi teraz na placu, nie przed bramą.
- Koła (świat): plac w kręgu 26,4 (wcześniej 14), największe obok alei 38,5 (27,3), dalej 30,0 (25,9) i 23,0.

---

# Wpisy do plików wspólnych: swiat.krag-kamieni v02 (Krąg Szeptów)

v02 (2026-12-24, po ocenie krytyka 70: za mały ołtarz i głóg, pusta płaska tarcza, brak podejścia, mech jak deski).
Plik `v02.glb`, **25 240 trójkątów**, 29 siatek `krag_<materiał>` (największa 2 392), obrys x −38,7…34,5, y −107,2…34,5,
szczyt 43,0 (w grze skala 1,5: 110 × 213 st., głóg ok. 49 st. nad podestem). Montaż: `v02_montaz.png`.

## Co jest nowe
- Środek: okrągły dwustopniowy podest, kamienny ołtarz 11 × 5,6 i **pradawny głóg** (33 nad podestem) zrośnięty wokół kamienia
  z runami; korona w kwiatach stoi na tle nieba nad bramą i widać ją z drogi.
- **Aleja** od drogi kupieckiej grzbietem wzgórza do bramy: płyty, potem szerokie stopnie z kamienia, wzdłuż niej kamienie z runami
  i latarnie stojące na kamiennych słupkach (bez ramion). Od bramy dwa łuki płyt idą dookoła ołtarza.
- Rzeźba: wzgórze ma stary wał ziemny (ok. 1,5, przerwany przy bramie i leżącym kamieniu) i lekką kopułę. Plac przed ołtarzem
  i pola przy kręgu zostają puste.
- Znaki (`krag_runa`) są wycięte na ścianach kamieni: spirala, pierścień, jedna długa fala, wzgórza, nasiono, potok, kropla. Bez krzyży,
  liter, cyfr i symboli religijnych. Mech jest ułożony po kamieniu (rzut na ścianę), porost tylko na jednej ścianie.

## Import i gra
- Nazwa bez zmian: `world_whisper_circle_01`, plik w `do_importu`. `relief`: teren gry idzie za `krag_trawa*` i `krag_ziemia`
  (wał i łoże alei), siatka trawy leży 0,2–1,2 st. nad terenem, więc nic nie leży w jednej płaszczyźnie.
- `teren.json` to teren gry na południe od kręgu, według niego aleja schodzi po grzbiecie. Po zmianie terenu Szepczących Łąk:
  `lune run art/zespol/swiat/krag-kamieni/teren.luau > art/zespol/swiat/krag-kamieni/teren.json`, potem `build.py`.
- `Data/WorldModels`: bez `fill` (kolizje ołtarza, podestu i pnia są w modelu), `clears` wzdłuż alei (bez drzew na drodze).
- Kolizje: `circle_collision` w `tools/kit/world_models.py`: pudełko na każdy kamień i lista `SOLIDS` z `build.py` (podest,
  ołtarz, pień, słupki latarń). Korona, wstążki, kwiaty, świece i znaki bez kolizji. Światła: 14 ciepłych (latarnie, świece),
  3 zimne (Kamień Szeptów, brama, kamień w głogu).
- Kolory jak w v01; dochodzą `krag_plyta*` (bruk) i `krag_kora`.
- Render: `python build.py --samples 20`, montaż `python3 montage.py v02 "25 240"`.

---
# v01 (historia, już nie w grze)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, do_importu)
- Nazwa modelu: `world_whisper_circle_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud).
  Szczyt (zwornik bramy) ok. 27.4 nad terenem wokół; wzgórze: plateau r ≈ 31 na wys. 8–8.9 (lekka kopuła), stok do
  r ≈ 57–67 (nieregularny). Krąg: kamienie na r 23 (średnica ok. 50 studów), wys. kamieni 5.5–19 (brama 15 + zwornik).
- Początek układu = środek wzgórza na poziomie terenu wokół. Brama (trylit) i ścieżka patrzą w glTF +Z (Blender −Y),
  czyli w stronę drogi; Kamień Szeptów (najwyższy, podwójna spirala) naprzeciw bramy.
- Siatki statyczne, jedna na materiał: `krag_<materiał>` (26 szt.). Pagórek to `krag_trawa`, `krag_trawa2`, `krag_trawa3`,
  `krag_ziemia` (ścieżka, wydeptany pierścień) – teren-kompozytor może pominąć `krag_trawa*` i zrobić wzgórze z Terrain.
- Neon: `krag_ogien` (latarnie, świece), `krag_runa` (znaki i spirale, #A9D2FF, ma lekko świecić – Neon z
  Transparency 0.2 albo SurfaceAppearance emissive; nie biały).
- Nowe kolory (reszta = paleta styl C): kamień `#7D8283` / `#949998` / `#61666A`, mech `#4F6B36` / `#6B7F3A`,
  porost `#A49C6C`, źdźbła `#7C9A52` / `#5E8240`, głóg `#3E5E36`, kwiaty `#EDE6D6` `#E8C95A` `#9A7BC4` `#D98AA0`,
  wstążki `#A8362E` `#3D5C9A` `#D9B240`, wosk `#E9DFC6`, runa `#A9D2FF`.
- Światła (Blender x, y, z → gra x, z, −y), ciepłe #FFA857: latarnia na płycie (1.6, 0.7, 11.7) zasięg 18; latarnia przy
  płycie (2.6, −3.3, 9.6) 14; latarnia na słupie przy bramie (4.1, −25.6, 12.7) 18; latarnia u stóp ścieżki
  (−5.1, −65.4, 3.6) 18; świece przy kamieniach (12.6, −16.3, 9.5), (−0.5, 20.6, 9.5), (−13.2, 15.8, 9.5),
  (2.7, −20.4, 9.5) zasięg 7, mała jasność. Zimne #99CCFF, słabe: przed Kamieniem Szeptów (0, 19.7, 19.6) zasięg 14,
  pod zwornikiem bramy (0, −26.1, 21.4) zasięg 12. Pełna lista: `LIGHTS`/`BLUE` drukowane na końcu `build.py`.
- Pomysł na zachowanie (dla programisty, opcjonalnie): o zmroku `krag_runa` pulsuje powoli (0.6→1.0, okres ~4 s).

## Kolizje (dla programisty / teren-kompozytora)
- Kamienie: pudełka ok. 4–6 × 3 × wysokość, obrócone wzdłuż okręgu; dwa pochylone (13° na zewnątrz, 11° w bok) –
  pudełko obrócone tak samo albo cylinder. Brama: dwa pudełka 4.2 × 3 × 15 i zwornik ok. 14 × 3.1 × 2.7 na górze,
  prześwit 5 studów (przejście gracza).
- Płyta środkowa 6.8 × 4.6 × 2.2; głóg: jeden cylinder pnia (r 0.6), korona bez kolizji. Trawy, kwiaty, wstążki,
  świece, porost, znaki: bez kolizji. Leżący kamień: dwa pudełka przy ziemi.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R05: Krąg Szeptów (Szepczące Łąki, przy Wilczych Wzgórzach) v01 (Blender, 13 274 trójkąty,
  krąg ok. 50 studów na wzgórzu r ≈ 60, kamienie 5.5–19), czeka na krytyka i kartę; montaż
  `zespol/swiat/R05/krag-kamieni/v01_montaz.png`.
