# miasto.gildia v04b (v03a do porównania): wpisy dla integracji (dyrektor-tech, teren-kompozytor, programista)

Dwa warianty bryły z tego samego skryptu (`VARIANT=A|B VNUM=03 python3 build.py`):
- **A „Dom z wieżą”** `v03a.glb`: hala 36 × 24 (kalenica wzdłuż ulicy), loggia na piętrze nad portalem, 3 lukarny
  od frontu + 1 z tyłu, kwadratowa wieża strażnicza 9 × 9 na lewym przednim narożniku z otwartą latarnią i łupkowym
  hełmem (szczyt chorągiewki z ≈ 59.5), komin na prawym szczycie.
- **B „Hala pod chorągwiami”** `v03b.glb`: hala 28 × 34 szczytem do ulicy, okap-kaptur nad wspornikowym balkonem,
  okrągłe okno-słońce w szczycie, dwie okrągłe wieże schodowe ze stożkowymi dachami po bokach frontu (z ≈ 52),
  przypory po bokach, komin na tylnym szczycie.
- Starsze: `v01*` (pierwsza bryła), `v02*` (słupy na ścianach sali, jaśniejsza ściana chorągwi; ogień w kominku
  zasłonięty pełnym blokiem, poprawione w v03). Do gry idzie jeden wariant (wybór właściciela).
- **v04b** (ostatnia wersja B, `VARIANT=B VNUM=04`, 24 955 trójkątów, 7 PointLight): wieże z prawdziwych bloków
  (wiązanie co pół bloku, wysunięcie ≤ 0.15, pas sadzy i mchu u podstawy), nowa czaszka smoka z zębami, oczodołami
  i żebrowanymi rogami (kość #A89A80, siatki `kosc_trofeum*`, `zeby__SmoothPlastic`) na ciemnym cokole, mur oporowy
  przy schodach z fazowanych bloków 1.5 × 0.8, kominek 8.2 × 9.6 z kamiennym okapem i sadzą, mapy i statut cechu
  w ramach, tarcze ze skrzyżowanymi mieczami / toporami, brud elewacji (pas `kamien_brudny__Slate`, zacieki, sadza na
  kominie), okna: 1 przygaszone (`okna_przygaszone__Neon`), 2 z zamkniętymi okiennicami.

## Osie, skala, wymiary
- 1 jednostka = 1 stud. Eksport glTF zamienia Blender (x, y, z) na (x, z, −y). Wejście (Blender −Y) leży w GLB po
  stronie **+Z**. Pozycje niżej w układzie Blendera (z w górę); w GLB: (x, z, −y).
- Początek: środek hali, podłoga sali z = 0, dziedziniec (taras) z = −0.3, ulica przed schodami z = −8.5.
- Model z terenem: A x −36..37, y −45..30, z −10..59.5; B x −36..34, y −50..35, z −10..52.
- Hala: A x ±18, y ±12; B x ±14, y ±17. Parter kamienny do z 12.5, piętro szachulcowe do z 20.5 (A) / 19.5 (B).
- Dziedziniec przed halą: A x ±27.5, y −26..−12; B x ±20.5, y −31..−17. Schody 12 stopni (szer. 10) w dół do ulicy
  (A do y ≈ −37.4, B do y ≈ −42.4). Wąskie przejścia po bokach hali i podwórze z murem oporowym z tyłu (y = HY + 5).
- **Działka w `Data/Town/city.luau`**: dziś `gildia` 30 × 24 w (−172, −122), rot 270 (wejście na wschód, w stronę
  Placu Czterech Ścieżek). Nowy model potrzebuje ok. **56 × 60** (A) albo **42 × 66** (B) razem z dziedzińcem
  i schodami; front (schody) zostaje od strony placu. Przesunięcie działki robi wątek układu miasta (`miasto.uklad`).

## Siatki `dach_*` (chowane, gdy gracz jest w środku)
Wszystko powyżej stropu parteru (z > 12.5): strop sali, ściany piętra z oknami i okiennicami, szkielet piętra,
loggia (A) / balkon (B), dach, gont, listwy, okap, szczyty, lukarny, okno-słońce (B). Gra chowa prefiks `dach_`
(nie listę nazw). **Nie są `dach_`** (zostają widoczne): wieże i ich dachy (`wieza_*`), komin, belki wiązarów
i podciągi w sali (z 10.4–12.1), żyrandole, chorągwie przy wejściu i na belce, latarnie.

## Kolizja (klocki gry, nie siatka)
Podłoga sali, 4 ściany parteru (grub. 1.2, wys. 12.5, otwory okien zamknięte, portal otwarty 6 × 11 z łukiem; drzwi
otwarte do środka), słupy w sali (4 × 1.1 × 1.1), stół (A 18 × 2.8, B 2.8 × 15, wys. 3.25), krzesło szczytowe, kominek (v04b: dwa policzki 1.3 × 1.5 i nadproże z okapem, wysunięcie 2.2; palenisko 5.6 × 4.8 otwarte, za nim komin
6.6 × 3.6), skarbiec (podest 6.6 × 4.5 × 0.7), pulpit urzędnika, taras, schody (rampa) i mury oporowe, wieża (A: blok
9 × 9 do z 30.6; B: dwa walce r 4.8 do z 31), cokół czaszki smoka (6 × 4.8 × 1.2), tablica rekrutacyjna (2 słupy),
rama z rogami, 2 kosze ognia. Meble drobne: CanCollide = false.

## NPC
- `guildmaster` (Mistrz Gildii Varek): propozycja **w środku, za pulpitem urzędnika**: A (12.3, −5.0, 0), B (8.3, −10.0, 0),
  patrzy w −Y Blendera (w stronę pulpitu i drzwi; w GLB +Z). Alternatywa z NPC-MIEJSCA (Dziedziniec Chorągwi): na
  dziedzińcu obok tablicy rekrutacyjnej, A (−5.5, −19.5, −0.3), B (−5.5, −24.5, −0.3), twarzą do schodów.
- Tablica rekrutacyjna może później dostać ProximityPrompt (otwiera okno gildii), środek tablicy (−9.5, CY0 + 4.5, z 3.4),
  gdzie CY0 = −26 (A) / −31 (B).

## Światła (PointLight 255,186,110, ≤ 8; A używa 8, B 7)
| # | co | A (x, y, z) | B (x, y, z) | kolor / zasięg |
|---|---|---|---|---|
| 1 | latarnie u stóp schodów | (0, −36.8, −2.0) | (0, −41.8, −2.0) | ciepły, 18 |
| 2 | kominek | (13.8, 0, 2.8) | (0, 12.8, 2.8) | 255,150,80, 20, Brightness 2.5 |
| 3 | pulpit urzędnika (świeca) | (13.3, −6.0, 6.0) | (9.3, −11.0, 6.0) | ciepły, 10 |
| 4 | żyrandol 1 | (−4.5, 1.4, 7.2) | (0, −4.2, 7.2) | ciepły, 18 |
| 5 | żyrandol 2 | (4.5, 1.4, 7.2) | (0, 3.6, 7.2) | ciepły, 18 |
| 6 | latarnia na wieży (A) | (−22.5, −13.0, 34.0) | – | ciepły, 22 |
| 7 | portal i ściana chorągwi | (0, −16.5, 8.5) | (0, −21.5, 8.5) | ciepły, 20 |
| 8 | kosze ognia przy schodach | (0, −24.0, 4.7) | (0, −29.0, 4.7) | 255,150,80, 16 |
Wszystkie okna, świece, latarnie i ogień poza tym świecą tylko jako Neon.

## Teksty (do `Localization`, gdy hala wejdzie do gry)
- `place.guildHall.name`: pl „Dom Kompanii”, en „House of Companies”.
- `place.guildHall.board`: pl „Tablica rekrutacyjna”, en „Recruitment Board”.
