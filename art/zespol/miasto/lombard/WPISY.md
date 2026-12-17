# Lombard Skupca Bertolda (miasto.lombard) v1: wpisy dla integracji

Dwa warianty z jednego skryptu: `python3 art/zespol/miasto/lombard/build.py --variant A|B [--render 1,2,3]`.
Właściciel wybiera jeden; drugi zostaje jako źródło. Rendery: `vX_1` front 3/4 z ulicy (oczy gracza), `vX_2` tył/bok,
`vX_3` wnętrze od drzwi (Cycles, Standard, 1280×800, ekspozycja +0.3; w ujęciu 3 słaba chłodna lampa powierzchniowa
zastępuje `Lighting.Ambient`, tylko w renderze).

**Współrzędne niżej są w osiach GLB/Roblox (Y w górę)**, 1 stud = 1 jednostka, środek modelu (0, 0, 0) = środek domu
na poziomie ulicy. Ulica leży po stronie **+Z** (front/wejście patrzy na +Z). Importer Roblox ustawia pivot w środku
obwiedni: przesuń o różnicę podaną przy każdym wariancie, żeby wrócić do (0, 0, 0).

## Części GLB (obie wersje)
- Jedna siatka = jeden materiał, nazwa `<grupa>_<materiał>__<MateriałRoblox>`.
- `lomb_*`: ściany parteru (z wnętrzem), cokół, ganek/podest, schody, bruk przed domem, szyld, wszystkie rekwizyty
  (także wiszące pod stropem garnki, klatka dla ptaka, dywan: zostają widoczne, gdy gra chowa strop).
- `dach_*`: dach, strop parteru (belki i deski), **wszystkie ściany powyżej stropu parteru** (piętra, szczyty, wieża
  nad parterem, hurdycja, stożek). Gra chowa `dach_*`, gdy gracz jest w środku (jak w Domu Alchemików v4). Ściany
  pięter mają tylko zewnętrzną twarz.
- Neon: `okna` #FFB35C (szyby okien, ok. 60% świeci), `ogien` #FFC070 (płomienie świec i latarń). Szkło: `szyba_ciemna`
  #1E2433 (ciemne okna), w B `szyba` #9DB4BC (okno wykuszowe, Transparency ok. 0.7, żeby było widać skarby).
- Złoto `zloto` #C9A050 i mosiądz `mosiadz` #B08A45 (SmoothPlastic, Reflectance ok. 0.2): kule, waga, monety, kielichy.
- Bez krwi, broni wymierzonej w kogoś i symboli religijnych (hełmy, tarcze na ścianach, zbroja na stojaku).

## Wariant A „Krzywa Kamienica” (`vA.glb`)
- **14 881 trójkątów** (limit 15 000), z tego `dach_*` 5 490; 65 siatek; brak tekstur.
- Obwiednia: x -10.3..10.0, y -1.0..44.4, z -9.6..15.0 (środek ≈ (-0.1, 21.7, 2.7): przesuń o (0.1, -21.7, -2.7)).
- Bryła: parter 13 × 15 (x ±6.5, z -8..7), posadzka parteru y = 2.4, strop y = 12.4; piętro 1 (y 12.4–20) wysunięte do
  14.4 × 16.6, piętro 2 (y 20–27) do 15.2 × 18; górne piętra i dach pochylone ku ulicy (ścinanie: +0.022 x i +0.03 z
  na stud wysokości ponad y = 12.4, na kalenicy ok. 1 stud), kalenica ok. y 41.5 ugięta o 0.55.
- Ganek: drewniany podest y = 2.4, x -6.8..6.8, z 7..10.4; schody 2 stopnie (0.8 / 1.4) w stronę -X (x -9.6..-6.8).
  Drzwi 4.2 × 8 (x -4.4..-0.2), otwarte, skrzydło przy ścianie w środku.
- Okno sklepowe (stragan): otwór x 1.0..5.6, y 4.1..8.7; dolna okiennica opuszczona jako półka (y ≈ 3.96, wysuwa się na
  ganek do z 8.9), górna podparta jako daszek. Szyld: żelazne ramię z lewego narożnika piętra (x ≈ -7.3, y ≈ 16)
  wystaje 5.4 nad ulicę, trzy złote kule r 1.0 (dwie górne, jedna niżej) i tablica z wagą (#1E2A44 + mosiądz).
- **NPC Bertold**: stopy (-2.1, 2.4, 8.6), patrzy na +Z (ulica); stoi na ganku przed drzwiami, latarnia przy drzwiach
  po jego prawej.
- Światła (3 PointLight, ciepłe 255,186,110):
  1. latarnia nad straganem (5.0, 9.1, 8.2), Brightness ok. 1.6, Range 16;
  2. latarnia przy drzwiach (0.8, 8.8, 8.1), Brightness ok. 1.6, Range 16;
  3. lampa nad ladą, wnętrze (1.6, 8.5, -2.7), kolor 255,174,97, Brightness ok. 1.8, Range 18.
- Wnętrze: lada w kształcie L (z -2.2..-1.0, x -1.6..5.7, wys. 3.6) z wagą, księgą i monetami; trzy półki z drobiazgami
  przy tylnej ścianie (za ladą) i dwie przy prawej; klatka z kosztownościami w lewym tylnym rogu (x -5.7..-2.1,
  z -7.2..-3.6, wys. 6.6, kłódka) ze skrzynią złota, koroną na poduszce, kielichami; zrolowane dywany i stojak ze zbroją
  przy lewej ścianie, tarcze na ścianie; pod stropem garnki, klatka dla ptaka, dywan.

## Wariant A2 „Krzywa Kamienica” po krytyce (`vA2.glb`, zalecany)
A + poprawki krytyka; A i B zostają jako źródła. Budowa: `build.py --variant A2`.
- **14 870 trójkątów** (limit 15 000), z tego `dach_*` 4 522; 65 siatek; brak tekstur.
- Obwiednia: x -10.25..10.0, y -1.0..36.4, z -9.8..15.0 (środek ≈ (-0.1, 17.7, 2.6): przesuń o (0.1, -17.7, -2.6)).
- Niższy dom: strop parteru y = 11.9, piętro 1 do 18.9, nad nim tylko ścianka kolankowa (do 21.1, bez okien), dach
  55°, **kalenica ok. y 33.4** (było 41.5; komin i iglica do 36.4).
- **Schody od frontu**, prosto pod Bertoldem: x -4.6..0.0 (4.6 szer.), 3 stopnie + krawędź ganku, **stopień 0.6**,
  głębokość 0.95, z ulicy (z 10.4..13.3) na ganek y = 2.4; kamienne policzki z poręczami i mosiężnymi gałkami.
  Ganek ogrodzony z lewej i z prawej, front straganu otwarty. Stare schody boczne usunięte.
- Drzwi 3.7 × 7.4 (x -4.15..-0.45).
- **NPC Bertold**: stopy (-2.3, 2.4, 9.1), patrzy na +Z, na szczycie schodów przed drzwiami.
- Stragan: + 10 złotych rekwizytów (3 kupki monet, kielich, stos sztab, talerz, korona, urna, świecznik, monety).
- Wnętrze: dwie półki na lewej ścianie (z 1.9..5.85, y 7.4 i 9.2) z drobiazgami, listwa z hakami (garnki, latarenka
  bez światła); tylne półki po 7 rzeczy na 3 poziomach; w klatce rozsypane monety i sztaby.
- Światła (4 PointLight):
  1. latarnia nad straganem (5.0, 9.1, 8.2), **Brightness 2.2**, Range 16;
  2. latarnia przy drzwiach (0.5, 8.8, 8.1), Brightness ok. 1.6, Range 16;
  3. blask złota w klatce (-4.1, 5.2, -5.0), kolor 255,204,115, Brightness ok. 1.2, Range 8, Shadows off;
  4. lampa nad ladą (1.6, 8.0, -2.7), kolor 255,174,97, Brightness ok. 1.8, Range 18.
- Kolizja: rampa-klin pod schodami (z ulicy y 0 → 2.4 na długości 2.85, szer. 4.6, z 10.4..13.3) zostaje jako
  zabezpieczenie, choć stopnie 0.6 są do wejścia; reszta jak niżej.

## Wariant B „Stara Strażnica” (`vB.glb`)
- **14 969 trójkątów** (limit 15 000), z tego `dach_*` 5 677; 64 siatki; brak tekstur.
- Obwiednia: x -11.0..10.1, y -1.0..57.4, z -12.3..13.3 (środek ≈ (-0.45, 28.2, 0.5): przesuń o (0.45, -28.2, -0.5)).
- Wieża: środek (0, -2.2) (x, z), promień zewn. 7.2 (cokół z pochyleniem do 7.7 przy ziemi), mur 1.0, 20 segmentów;
  posadzka y = 3.2, strop parteru y = 13.2, kamienny trzon do y = 30, wsporniki i drewniana hurdycja r 8.5 (y 31–37),
  stożkowy dach do y ≈ 53.8, iglica z kulą i wiatrowskazem-kluczem do y ≈ 57.4; komin z tyłu do y = 43.5.
- Podest y = 3.2 (x -3..3, z 3.7..7.8) z niskim kamiennym murkiem (1.55), schody 3 stopnie (0.8 / 1.3) w stronę -X
  (x -6.9..-3.0). Drzwi łukowe 4.4 × 8 (front, kąt -90°), skrzydło otwarte do środka.
- Okno wykuszowe (półkoliste, 5 ścian, r 3.1) na froncie-prawo (kąt -45°), parapet-ławka y = 4.8, górą y = 10.8,
  daszek stożkowy; w środku hełm na stojaku, sowa, świecznik, otwarta skrzynia złota, tarcza, dywan, kielichy.
- Balkon nad drzwiami (y = 13.4, x -5.2..2.6, wysunięty do z 8.4) z dywanami na balustradzie, drążek z garnkami,
  klatką dla ptaka i latarnią pod daszkiem; z lewego końca drążka belka nad ulicę z **wielką mosiężną wagą** (szyld,
  ramię 5.6, szalki r 0.9 z monetami i kielichem) na wysokości y ≈ 16–19.6; z lukarny w stożku lina z bloczkiem
  i skrzynią w siatce.
- **NPC Bertold**: stopy (0.4, 3.2, 6.2), patrzy na +Z; stoi na podeście przed drzwiami pod balkonem.
- Światła (4 PointLight):
  1. lampka w oknie wykuszowym (5.4, 9.8, 3.2), Brightness ok. 1.2, Range 12;
  2. latarnia na balkonie przy szyldzie (-4.3, 18.6, 7.8), Brightness ok. 1.4, Range 16;
  3. latarnia przy drzwiach (3.5, 9.2, 5.4), Brightness ok. 1.6, Range 16;
  4. lampa nad ladą, wnętrze (1.4, 9.5, -4.2), kolor 255,174,97, Brightness ok. 1.8, Range 18.
- Wnętrze (okrągłe, r 6.2): lada z wagą i księgą (x -2.2..4.4, z -4.0..-2.8), półki po łuku tylnej ściany (3 poziomy),
  klatka z kosztownościami po lewej (x -5.6..-2.6, z -5.4..-2.4), kręte schody wzdłuż lewej ściany do stropu (dekor,
  kończą się pod stropem), stojak ze zbroją, tarcza, dywany przy drzwiach, skrzynia i worek, wiszące garnki i klatka.

## Kolizja (obie wersje)
- Kolizja z prostych klocków gry, nie z siatek: posadzka parteru, ganek/podest, ściany parteru z otworem drzwi
  (A: x -4.4..-0.2; B: łuk 4.4 szer.), lada, klatka (jeden klocek), półki przy ścianach, mury dachu nieistotne.
- Schody: niewidzialna rampa (klin) na każde schody (A: z ulicy y 0 → 2.4 na długości 2.8; B: 0 → 3.2 na 3.9),
  stopnie 0.8 są za wysokie na samo wchodzenie Humanoida.
- Rekwizyty (skrzynie, worki, dywany, sowa, garnki, szyld, kule, waga) `CanCollide = false`, `CanQuery = false`.
  Okno sklepowe A (półka-okiennica) i wykusz B: kolizja jako jeden klocek, żeby gracz nie wchodził na skarby.
- Dach i piętra (`dach_*`): `CanCollide = false` poza zewnętrznym klockiem bryły (gracz nie wejdzie na dach).

## Do decyzji właściciela / integracji
- Wybór A albo B; po wyborze miejsce: obecny warsztat generatora z NPC `Skupiec Bertold` (dzisiejszy budynek
  bez schodów do usunięcia).
- Okluzja dachu: `dach_*` chowa się w środku jak w Domu Alchemików.
