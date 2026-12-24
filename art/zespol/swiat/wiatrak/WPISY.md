# swiat.wiatrak v02 (2026-12-24, po ocenie krytyka 71)

- `v02.glb` zastępuje `v01.glb` pod tą samą nazwą `world_windmill_01`: 31 907 trójkątów, 54 siatki (największa ok. 3,7 tys.),
  wys. 45,4. Początek układu, obrót i skala (1) bez zmian. Skala postaci na renderach: 5 studów.
- **Poprawki krytyka:** latarnie ścieżki stoją na terenie, na szczytach słupów (bez ramion); ścieżka ma stopnie z bali na całym
  stoku, od bramy podwórza po łąkę; jest podwórze młynarza (wóz, worki, kamienie młyńskie, spichlerz pod strzechą na kamiennych
  grzybkach, kopce ziarna, snopy, kury, jabłonie, płot z bramą) i dwa pasy pszenicy. Sześć skrzydeł z kraty i płótna:
  w bezruchu nie układają się w krzyż.
- **Poprawki krytyka (84):** latarnie i worki leżą na podporach, jabłka w liściach, pełna krata w oknie spichlerza, węższe i dłuższe
  kłosy z niższym rzędem między nimi; galeria i szczyt kalenicy cofnięte, skrzydła mijają je o ok. 0,17 studa w całym obrocie.
- **Skrzydła:** przedrostek `wiatrak_skrzydla`, piasta (0, −7,6, 30,1) i prześwit jak w v01.
- **Teren:** `pads` są puste, `clear = 54`; teren idzie za gruntem modelu (`relief`: trawa, ścieżka, rżysko).
- **Kolizje:** lista `SOLIDS` w `build.py` (55 brył), czyta ją `tools/kit/world_models.py`. Stopnie ścieżki to teren, więc
  wejście jest bez skoku.
- **Do sprawdzenia w Studio:** kierunek i tempo obrotu sześciu skrzydeł, łączenie trawy modelu z terenem.

---

# Wpisy do plików wspólnych: swiat.wiatrak v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit/town_models.py, Data/KitColors.luau)
- Nazwa modelu: `meadow_windmill_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud), wys. 43.5
  (szczyt skrzydła w pozycji „X”; przy skrzydle pionowo ok. 45.3), pagórek o promieniu 27, plateau 11 na wys. 5.
- Początek układu = środek pagórka na poziomie otaczającego terenu. Drzwi, skrzydła i ścieżka patrzą w glTF +Z
  (Blender −Y) = w stronę drogi; ogon (dyszel z kołem) w −Z.
- Siatki statyczne: jedna na materiał, `wiatrak_<materiał>` (15 szt.). Pagórek to osobne siatki `wiatrak_trawa`,
  `wiatrak_trawa2`, `wiatrak_sciezka`, `wiatrak_kwiat` – teren-kompozytor może je pominąć i zrobić wzgórze z Terrain
  (plateau 5 studów, promień 11, stok do promienia 27).
- **Skrzydła**: osobne siatki `wiatrak_skrzydla_drewno`, `wiatrak_skrzydla_plotno`, `wiatrak_skrzydla_metal`, każda
  z punktem obrotu NA PIAŚCIE: glTF (0, 30.1, 7.6). Oś wału = lokalna oś Z części (glTF Z). W grze: zespawać trzy
  części, obracać pivot wokół lokalnego Z, ok. 0.25–0.4 rad/s (spokojnie, klientowo, TweenService/RenderStepped).
  Najniższy koniec skrzydła przy pionie: wys. ok. 14.7, 0.7 przed balustradą galerii – bez kolizji (CanCollide off).
- Nowe kolory (reszta = paleta miasta, styl C): `jasne` #D8CFBC (deski korpusu), `dach` #6E3B2E / `listwy` #4C2820
  (czapa), `plotno` #E3D8BE (płótno skrzydeł), `worek` #B59A6E, `sciezka` #6B5A45, `kwiat` #E8D27A.
- Neon: `wiatrak_ogien` (latarnie i 4 okna korpusu).
- Światła (PointLight, ciepłe #FFA857), współrzędne Blendera (x, y, z) → w grze (x, z, −y):
  latarnia przy drzwiach (−2.7, −6.4, 9.9) zasięg 16; latarnia na słupie u stóp ścieżki (1.2, −24.8, 3.5) zasięg 18;
  okna (0, −5.3, 17.1), (5.1, 0, 19.7), (−5.3, 0, 17.5), (−3.4, 3.4, 24.1) zasięg 8, jasność mała.
  Pełna lista: `LIGHTS` w `build.py` (drukowana na końcu).

## Kolizje (dla programisty / teren-kompozytora)
- Proste pudełka: podstawa kamienna ośmiokąt r 6 (pudełko 12×12, wys. 0…12.4), korpus 10×10 do wys. 27.9,
  galeria to tylko ozdoba (bez wejścia), drzwi zamknięte (dekoracja).
- Ścieżka z drzwi w +Z do stóp pagórka (z ≈ 27), szer. 3.4, schodki z belek co 1.9; brama w płocie 5 studów.
- Wóz, worki, beczki, kamień młyński: kolizja prostymi pudełkami albo wyłączona; płot i dyszel bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R03: wiatrak na wzgórzu (Szepczące Łąki) v01 (Blender, 9 626 trójkątów, wys. 43.5, skrzydła
  osobno do obracania), czeka na krytyka i kartę; montaż `zespol/swiat/R03/wiatrak/v01_montaz.png`,
  GLB `zespol/swiat/R03/do_wgrania/wiatrak_v01.glb`.
