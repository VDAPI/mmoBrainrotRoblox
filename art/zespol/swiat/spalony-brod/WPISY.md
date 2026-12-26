# Wpisy do plików wspólnych: swiat.spalony-brod v03 (2026-12-26)

Uwaga testera: nieczytelne, gęsta pomarańczowa mgła, mały model zgubiony w dolinie. Teraz kilka wielkich, ciemnych brył.
Budowa: `v03.py --ver v03`; obrazy w skali świata i w powietrzu przełęczy: `widok_v03.py` (mgła to przybliżenie, nie Studio).

- **Wieża od Boru** 61 st. sztuki (ok. 77 nad doliną w grze): dwie nogi, ostry łuk nad dawną drogą, spalona galeria, szkielet dachu.
- **Wielki łuk z belek**: połowa mostu wisi urwana nad rzeką, końce się żarzą; po pokładzie da się dojść do urwiska i zejść
  skokiem do płytkiej rzeki (bez niewidzialnej bariery z v02).
- **Bliźniacza wieża** rozłupana przez ogień, z połową łuku i trzema słupami; zwalony kawałek łuku leży na brzegu.
- **Bród**: zatopiony próg i sześć szerokich półek skalnych (stopnie w grze do 1,5 st., nie trzeba skakać), cztery pylony z lampami.
- Zniknęły wóz, skrzynie, szlaban, słup milowy, lina i drobny gruz.

## Kit / import
- `v03.glb`: **7 992 trójkąty** (v02: 9 980), 8 obiektów `brod_<element>`, największa siatka 1 802. Obrys x −12…55,1, y ±56,2,
  z −3…61,2. Wszystkie bryły zamknięte, bez jednostronnych płacht: nic do `BOTH_SIDES`.
- Kolizję pisze sama budowa (`COLL` w `v03.py`), czyta ją `burnt_ford_collision`. Poza podłogą brodu (`deck` 1,9) wszystko stoi
  co najmniej 16 od osi drogi (20,8 w grze), jak w v02.
- Teren, pady, skala i kotwica bez zmian: suma `pass spalony_brod 1` ta sama.
- `Data/WorldWays` spalony_brod: `air.from` 0,34 → 0,30, jedna liczba tylko tej przełęczy: szczyt mgły przejścia sięgał miejsca, z którego
  widać most (gęstość 0,49 na 125 st. przed brodem, teraz 0,39).

---

# Wpisy do plików wspólnych: swiat.spalony-brod v02 (2026-12-24)

Zaprojektowany na **prawdziwy teren gry** (`teren_gry.json`, zrzut `world_audit`): rzeka to koryto y −10…3 z wodą na
z 1, dolina obok mostu ma z 1,7–2,8, ściana kanionu zaczyna się na zachód od x −8. Budowa: `v02.py --ver v02`.

## Brzegi: czego potrzebuje v02
- **Zostają tylko dwa obecne pady:** (0, −52) i (0, 52), `rIn` 6, `rOut` 12, `h` 7. Na nich kończą się rampy (z 7).
- **Podniesione brzegi zrobione dla v01 trzeba usunąć razem z wejściem v02** (pady przy latarniach (27, −45)
  i (21,7, 45,5), przy schodkach x ok. 24, |y| 34–42, i przy drogowskazie). Latarnie, wóz, rogatka, słup milowy, bazalty
  i drzewo stoją na z 1,6–2,6; wyższy grunt by je zasypał.
- Zachodni bok wieży i ramp (x < −4, |y| > 42) celowo wchodzi w ścianę kanionu.
- Reszta ustawienia (`way.anchor` (28, 0), `sink` 1, `walk` 16) bez zmian; dochodzi `deck = 1.9` (płaskie kamienie brodu to podłoga;
  dopisane w commicie „wiring”). Wszystko z kolizją ma co najmniej 16 od osi drogi.

- **2026-12-25:** w grze `scale = 1.3`; dolina (`hollows` 59 na 152), rzeka (`half` 9) i jej grunt (`zones`) w `Data/Terrain/Passes` są pod
  tę wielkość, chłodne powietrze doliny to `air` w `Data/WorldWays`. GLB bez zmian.

## Co nowego
- **Wieża rogatki** na przyczółku od Boru: 39,6 st. (ok. 37 nad doliną), dawna droga przechodzi przez jej łuk, nad nim
  spalone szachulcowe piętro pochylone ku rzece i szkielet dachu z resztą gontu. Po drugiej stronie narożnik bliźniaczej
  wieży.
- Przęsło od Boru całe do połowy, potem zwęglone; środkowe leży w rzece, oparte o filary; od Pustkowi trzy czarne belki.
  Żar w pęknięciach filarów.
- Bród: 4 płaskie kamienie w korycie, lina na słupkach, dwie kamienne latarnie (bez ramion, nic nie wisi).
- Zniknęły wiszące schodki i latarnie, posterunek zasypany w ścianie kanionu i drogowskaz.

## Kit / import
- `v02.glb`: **9 980 trójkątów**, 6 obiektów `brod_<element>`, znacznik `world_burnt_ford_01__ref`.
  Obrys x −11…38,7, y ±56,3, z −2,6…39,6.
- Światła, dym i kolizja: `world_burnt_ford_01` w `tools/kit/world_models.py` (commit „wiring”; wycinka `cut` z v01 już
  niepotrzebna). Na przęsło od Boru da się wejść przez łuk wieży aż do spalonego końca.
- Po wejściu v02 w `tools/swiat/podglad_gracza.py` wpis `EARLY` tego modelu trzeba usunąć (GLB jest w `do_importu`).

---

# Wpisy do plików wspólnych: swiat.spalony-brod v01

Nie edytowałem plików wspólnych. Poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit/town_models.py, Data/KitColors.luau)
- Nazwa modelu: `pass_burnt_ford_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud), 11 074 trójkątów,
  17 siatek (jedna na materiał, `brod_<materiał>`).
- Początek układu = środek rzeki na osi mostu, **na poziomie wody** (woda = Terrain Water, nie ma jej w modelu).
  Rzeka płynie wzdłuż osi X (pod prąd −X). Droga biegnie wzdłuż osi Z gry (Blender Y): Mroczny Bór po −Z
  (Blender −Y), Spalone Pustkowia po +Z. Współrzędne Blendera (x, y, z) → w grze (x, z, −y).
- Kolory: kamień i drewno z palety stylu C (`kamien` #8E8C88, `kamien_j` #A7A49D, `kamien_c` #5E5C59, `drewno`
  #3B2A1F, `dach` #343B47, `ogien` #FFB35C). Nowe: `wegiel` #1B1613 (zwęglone belki), `sadza` #2B2826, `popiol`
  #77726C (popiół na belkach), `deski` #4A3526, `brod`/`brod2` #6A6E6C/#585D5D (kamienie brodu), `lina` #8A7254,
  `zar` #FF5A14.
- Neon: `brod_zar` (żar w szczelinach filarów, końce belek, węgle na filarach), `brod_ogien` (3 latarnie).
- Światła (PointLight), współrzędne Blendera:
  - latarnie, ciepłe #FFA857, zasięg ~18: przy brodzie od Boru (27.0, −45.0, 12.7), przy brodzie od Pustkowi
    (21.7, 45.5, 12.7), przy posterunku (−10.0, −53.4, 13.1);
  - żar, pomarańczowe #FF6020, słabe, zasięg 6–8: filary (±3, ±8.2, 8.8–9.3), przyczółek Pustkowi (0, 32.8, 9.3),
    spalony słup posterunku (−12.5, −46.8, 14.0). Lista: `LIGHTS` w `build.py` (wypisuje ją przy budowie).
  - Opcjonalnie: ParticleEmitter iskier/dymu nad filarami (y ±12, z 11) – lekki, mało cząstek.

## Teren (dla teren-kompozytora)
- Brzegi: ziemia na z = 7.5 od |y| ≥ 42, skarpa do z ≈ −1 przy |y| = 32; dno rzeki ok. −3…−4. Filary i przyczółki
  sięgają do z −3.5, schodki z bali na skarpach (x ≈ 24, |y| 34…42) mają leżeć na terenie.
- Rampy przyczółków kończą się na drodze przy |y| = 50 (z 7.5); droga 14 szerokości (x −7…7).
- Ścieżka do brodu odchodzi od drogi przy (7, ∓64) do schodków przy (≈26, ∓44); przewrócony drogowskaz leży przy
  rozwidleniu (10.6, −60.5).

## Kolizje (dla programisty)
- Bród: 8 płaskich kamieni, środki (x, y) i wierzch z: (24.2, −32.9, 0.77), (25.3, −23.3, 1.04), (25.8, −13.9, 0.73),
  (25.0, −4.7, 0.52), (23.4, 4.4, 0.85), (21.9, 13.9, 0.91), (22.1, 23.3, 0.61), (24.3, 32.8, 0.64); wierzch
  co najmniej 6.3 szerokości, przerwy 1–2.5 studa (do przeskoczenia). Proste kolizje: walce r 3.6 do wierzchu.
- Lina na słupkach po stronie pod prąd: bez kolizji (żeby nie blokowała), słupki mogą mieć kolizję.
- Most nieprzejezdny: środkowe przęsło (y −9…9) zawalone; przęsło od Boru (y −36…−11) da się wejść do końca
  (deski z 12.45), przęsło od Pustkowi tylko belki. Proponuję kolizję przęsła Boru jako jeden blok i niewidzialną
  barierę na jego końcu (y −11), żeby gracz nie skakał po zwęglonych belkach; reszta bez kolizji poza filarami.
- Posterunek: blok 8×7×7 przy (−15, −50), szlaban (pień) przy (−8.6, −57).

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R03: Spalony Bród v01 (Blender, 11 074 trójkątów, most 68 studów między przyczółkami, 8 kamieni
  brodu), czeka na krytyka i kartę; montaż `zespol/swiat/R03/spalony-brod/v01_montaz.png`, GLB
  `zespol/swiat/R03/do_wgrania/spalony-brod_v01.glb`.
