# Wpisy do plików wspólnych: swiat.port-mgiel v01

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **24 790 trójkątów** (cel ~20–25k), 26 siatek + znacznik
  `world_fog_harbor_01__ref` (sześcian 1 studa na promenadzie u nasady mola, Blender (0, −36.5, 3.5); do
  `tools/studio/sort_imports.luau` → `Assets.Kit.world`). Proponowana nazwa pliku do importu: `world_fog_harbor_01.glb`.
- Jeden układ: **wszystkie siatki mają wspólny początek** (0, 0, 0) = poziom wody pod osią mola głównego, 40 studów od
  lica nabrzeża. Ląd = −Y Blendera (+Z gry), otwarte morze = +Y Blendera (−Z gry). Blender (x, y, z) → gra (x, z, −y).
- Obrys: x −62.7…69.9, y −44.4…44.7 (ok. 126 × 89 studów), od dna palików z −4 do czubka wiatrowskazu latarni 42.9.
- Poziomy: **woda z = 0**, pomosty i nabrzeże z = 3.0 (= poziom lądu za nabrzeżem), lico nabrzeża y −40, ląd od y −42.
  Pale schodzą do z −4 (dno co najmniej −4 pod pomostami, żeby nie wisiały w przezroczystej wodzie).
  Platforma latarni z = 6.6 (schody z promenady przy x 46.5…50.8).
- Siatki (trójkąty): `port_pomosty` 6 094 (promenada, molo główne i boczne, platformy, pachołki, latarnie na słupach,
  rekwizyty), `port_szkutnik` 3 562 (pochylnia, szkielet statku, wiata, rusztowania, warsztat), `port_latarnia` 2 238
  (cypel, wieża, schody), `port_statek` 1 818, `port_slup` 840, `port_lodzie` 462 (3 łodzie), `port_dom1` 1 374,
  `port_dom2` 1 398, `port_magazyn1` 1 166, `port_magazyn2` 982, `port_rybak` 1 436, `port_kapitan` 1 450,
  `port_wedkarz` 538, `port_nabrzeze` 684; do tego `*_swiatlo` (okna, latarnie, szkło latarni, razem 750).
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`), paleta stylu C (tynk #CFC7B6, belki #3B2A1F, łupek
  #343B47, dach #4B3A35, okiennice #2F4652, drzwi #2E2017). Nowe do `KitColors`: `stare` #7E6A55 / `stare2` #6A5B4B
  (spłowiałe deski), `pal` #5E4A3A, `kadlub` #5A3D28, `kadlub2` #43301F, `pas` #2F4652, `dno` #6E2E24, `poklad` #9A7650,
  `plotno` #DCD0B2, `plotno2` #C2B494, `lina` #A8926A, `siec` #56625A, `korek` #C78E4A, `ryba` #9EAAB0, `morze` #3E6F8A,
  `piasek` #D8C48C, `skala` #5C6168, `skala2` #4E545B, `smola` #1C1A18, `dachowka` #7A3F2E, `braz` #8E6A3A.
- Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862, `latarnia` #FFD58A (szkło latarni morskiej, mocniej).

## Światła (PointLight #FFA857), Blender (x, y, z)
- Latarnia morska (57.5, −29.0, 34.7): ciepła #FFC773, zasięg 60+, mocna (punkt orientacyjny z całego wybrzeża;
  można dodać wolno obracający się SpotLight).
- Słupy z latarniami na promenadzie i molach (zasięg 18): (−36, −35.5, 9.4), (−19.5, −35.4, 9.4), (4, −35.5, 9.4),
  (23.6, −35.5, 9.4), (−14.7, 13.6, 8.4), (4.3, −12, 8.4), (4.3, 21, 8.4), koniec mola (−6.3, 44.2, 8.4) i
  (4.3, 44.2, 8.4), szczyt schodów latarni (53.8, −34.9, 12).
- Przy drzwiach i na statkach (zasięg 14–22): warsztat (−40.3, −32.6, 8), dom 1 (−28.3, −32.7, 8), dom 2 (28.5, −32.6, 8),
  magazyny (18.3, −32.3, 9.5) i (44.3, −33.4, 9.5), rybak (−9.6, −32.6, 8), tablica rejsów (−9.9, −5.9, 9.2),
  budka wędkarza (−5.1, 21.4, 8), rufa statku (8.6, −0.9, 8.8), slup (−25.4, −9, 5.5), drzwi latarni (55.3, −34.6, 9).
  Pełna lista: wydruk `LIGHT` z `build.py --no-render` (lista `LIGHTS`).

## NPC i miejsca (dla programisty / `Data`)
- **Kapitan** (rejsy „Wkrótce”): przy tablicy rejsów, Blender (−6.2, −6.0, 3), twarzą do −Y (w stronę promenady).
  Tablica (−6.2, −4.6): lewa połowa = mapa morza z wyspami i trasą, prawa = dwie trasy zabite deskami z czerwonym
  sznurem i kłódką (przycisk nieaktywny). Chata kapitana (−9, 2.6), drzwi na −Y.
- **Mistrz Wędkarski** (wędki, ulepszenia, przynęty, skup; PLAN §12): budka przy molu głównym, lada do molo,
  NPC za ladą (−7.5, 19, 3), klient stoi na molo (−1.5, 19, 3).
- **Punkty łowienia** (PLAN §12): koniec mola (−6…5, 42.5, 3) z ławką i poręczą; skały pod latarnią od strony morza
  (57.5, −17…−15, 3–4). Trzeci (Wrak Przemytników) poza tym modelem.
- Kupcy portu (pytanie 5 planu): miejsca przed magazynami (13.8, −33.5) i (39.8, −33.5) na promenadzie.
- Wejście z lądu (Nadmorski Trakt): środek drogi x 0, y −42 → promenada; postać odrodzenia / wóz najlepiej na lądzie
  przed nabrzeżem (0, −50).

## Kolizje (programista / teren)
- Pomosty: pudełka górą na z 3.0 (grubość 1.2): promenada x −46…47, y −40…−33; molo boczne x −21…−16, y −33…15;
  molo główne x −3…3, y −33…34 + koniec x −7…5, y 34…43; platformy budynków (−46…−35.5 / −34.5…−22 / −15.5…−4.5 /
  4.5…23 / 23.5…33 / 33.5…46 przy y −33…−13.5…−21.5, patrz `piers()`), platforma kapitana x −14.5…−3, y −6.5…8.5,
  budka x −11…−3, y 14…24. Schody latarni: rampa x 46.5→50.8 (z 3→6.6), y −38.2…−34.4; podest kamienny x 50.6…54.5.
- Budynki = pudełka z obrysów (`stilt_house`/`warehouse` w `build.py`), statki = pudełko kadłuba do pokładu +
  maszty bez kolizji (żagle, liny, sieci, ryby, łańcuchy latarni bez kolizji). Pochylnia: rampa x −58.6…−47.4,
  y −42 (z 3) → −6 (z −2.6); szkielet statku na niej bez kolizji albo jedno pudełko.
- Wnętrz budynków brak (drzwi są zamknięte; magazyn 1 ma uchylone wrota z ciemną szczeliną).

## Uwagi
- Ląd, plaża, droga, woda, wyspy, mgła na horyzoncie i postacie na renderach są tylko do renderów (teren robi
  kompozytor). Plan mówi o 3–4 statkach „na redzie”: w modelu są 2 przy molo; dalsze statki na kotwicy to osobne,
  proste modele (np. kopia `port_slup`/`port_statek` bez rekwizytów).
- Bez krwi, bez prawdziwych symboli religijnych: znaki to złoty statek nad warsztatem, złoty szczupak nad rybakiem,
  koło sterowe nad kapitanem, drewniana ryba nad budką wędkarza, skrzynia na szyldzie magazynu.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R07: Port Mgieł v01 (miasteczko na wodzie: promenada i 2 mola na palach, 2 domy na palach,
  2 magazyny, rybak z sieciami, kapitan z tablicą rejsów „Wkrótce”, budka wędkarza, szkutnik z pochylnią, statek
  dwumasztowy i slup, 3 łodzie, latarnia na cyplu; Blender, 24 790 trójkątów), montaż
  `zespol/swiat/R07/port-mgiel/v01_montaz.png`, czeka na krytyka i kartę.
