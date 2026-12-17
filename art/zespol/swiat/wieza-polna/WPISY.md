# Wpisy do plików wspólnych: swiat.wieza-polna v01

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit/town_models.py, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 15 370 trójkątów (limit 16k), 14 siatek. Ułożenie jak na renderach:
  początek = środek drogi w bramie, na poziomie gruntu; droga biegnie wzdłuż osi Z gry (Blender Y), pola (strona
  miasta) w −Z gry, Łąki w +Z gry.
- Osobne obiekty do ustawiania w 2–3 miejscach (pivot każdego na gruncie, pod jego środkiem):
  | obiekt | co | trójkąty | pivot Blender (x, y) |
  |---|---|---|---|
  | `polna_wieza` (+ `_swiatlo`) | wieża z zewnętrznymi schodami, taras widokowy, dzwon, róg, latarnia sygnałowa, sztandar | 6 498 + 48 | (−24, 2) |
  | `polna_brama` (+ `_swiatlo`) | dwa kamienne słupy, łuk z latarniami, tablica z herbem, niska brama dwuskrzydłowa | 3 282 + 72 | (0, 0) |
  | `polna_mur_lewy` / `polna_mur_prawy` / `polna_mur_prawy2` | odcinki muru z żywopłotem (8.6 / 14 / 14 dł., ostatni z kamiennym zakończeniem) | 210 / 338 / 404 | (−15.2, 0) / (17.9, 0) / (31.9, 0) |
  | `polna_wartownia` (+ `_swiatlo`) | wiata straży: ławka, stojak z włóczniami, tarcza, beczka, drewno | 1 774 + 12 | (17.2, −13.2) |
  | `polna_kamien` + `polna_kamien_swiatlo` | kamień teleportu na schodkowym cokole, pierścień run (wymyślone znaki) | 360 + 840 | (−38, −12) |
  | `polna_woz` | wózek z sianem | 708 | (25.5, −27) |
  | `polna_rekwizyty` (+ `_swiatlo`) | kostki siana, snopki, dwie latarnie przy drodze | 740 + 24 | (0, −20) |
- Kolory = paleta stylu C i zestawu świata (kamień jak mur miasta `k_mid/k_light/k_dark/k_v/fuga`, drewno/dach jak
  wiatrak i wieża wąwozu). Nowe (do `KitColors`): `braz` #8E6A3A (dzwon), `rog` #D8C8A0 (róg), `siano` #D2B260,
  `siano2` #B39250, `zywoplot` #3A5C34, `zywoplot2` #466B3C, `glaz` #8B8A84, `glaz2` #6C6B66 (kamień teleportu).
- Herb miasta (wymyślony, zgodnie z paletą `sztandar`/`złoto herbu` ze STYL.md): złoty romb na granacie, w środku
  snop z trzech kłosów. Na sztandarze wieży, tablicy bramy, szczycie wiaty i tarczy.
- Neon: `*_swiatlo` = `ogien` #FFB35C (latarnie), `okno` #F4B862, `runa` #A9D2FF (pierścień i znaki kamienia).

## Światła (PointLight), współrzędne Blendera (x, y, z) → gra (x, z, −y)
- Latarnia sygnałowa na szczycie dachu (−22.5, 3.5, 40.9): ciepła #FFA857, zasięg ~50, mocna.
- Latarnie łuku bramy (±3.6, 0, 13.9), latarnie na słupach (±9.2, ±2.8, 7.6), latarnia wiaty (11.6, −9.9, 6.7),
  latarnia pod dachem tarasu (−27.3, −1.3, 30.6), okno wieży (−18.1, 0.4, 8.4); zasięg 16–20.
- Kamień teleportu (−38, −12, 3.2): chłodne #A9D2FF, zasięg ~12, słabe.
- Pełna lista: `LIGHTS` w `build.py`.

## Kolizje / wymiary (dla programisty i kompozytora terenu)
- Brama: przejazd 15 studów (x −7.5…7.5); najniższy element nad drogą = spód latarni na łańcuchach 13.2, zastrzały
  łuku ≥ 13.4 przy słupach, belka 15.6. Skrzydła otwarte w stronę Łąk, przy słupach (x ±7.2, y 0.7…7.5), wys. 5.5.
- Wieża: trzon 9×9 (x −28.5…−19.5, y −2.5…6.5) do 24; taras 12.4×12.4 na wys. 26 (x −28.7…−16.3, y −2.7…9.7),
  balustrady 3.0; dach od 32.5, szczyt 37.9, latarnia sygnałowa do ~42.6, proporczyk do 45.2.
- Schody na zewnątrz (szer. 3.2), raz dookoła wieży: zachód (0→6.5) → północ (→13) → wschód (→19.5) → południe
  (→26), podesty w narożnikach; wejście na taras przez przerwę w południowej balustradzie (x −28.5…−25.3). Stopnie
  co ~0.72; proponuję kolizję biegów jako pochylone pudełko (rampę) zamiast stopni.
- Mur 3.45 + żywopłot do ~6; dobra kolizja: pudełko 2.4 × 6 wzdłuż osi każdego odcinka.
- Bez kolizji: proporczyk, sztandar, łańcuchy latarni, ziarna w snopkach, pierścień run.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R06: Wieża Polna v01 (strażnica na skraju pól: wieża z tarasem widokowym, brama polna z łukiem
  latarni, wiata, wózek, kamień teleportu; Blender, 15 370 trójkątów, 14 osobnych obiektów), montaż
  `zespol/swiat/R06/wieza-polna/v01_montaz.png`, czeka na krytyka i kartę.
