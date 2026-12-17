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
