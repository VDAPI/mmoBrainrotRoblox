# miasto.ratusz v1: wpisy do plików wspólnych (nie edytowane, do przeniesienia)

Ratusz ze Skarbcem zastępuje generatorowy `ratusz` (townHall) na wschodnim brzegu: działka 36 × 28 w (226, −56),
rot 180. Dwa warianty bryły z jednego skryptu: `python3 build.py A` → `vA.glb`, `python3 build.py B` → `vB.glb`;
`python3 build.py A render N` → `vA_N.png` (1 front 3/4 z rynku, 2 tył/wschód z góry, 3 wnętrze od drzwi).

| Wariant | Pomysł | Trójkąty | Siatki | Wysokość | PointLight |
|---|---|---|---|---|---|
| **A „Ratusz flamandzki”** | ciepły piaskowiec, arkada z ostrołukami, piętro pod stromym łupkowym dachem między dwoma schodkowymi szczytami, dwie schodkowe lukarny od frontu, kwadratowa dzwonnica nad kruchtą: 4 ciepłe tarcze zegara, galeria z 4 wieżyczkami, otwarta ośmioboczna izba z dzwonem (świeci), iglica ze złotym pierścieniem, kulą i chorągiewką; skarbiec jako boniowana przybudówka z tyłu z kratami i złotym kluczem, wschodni bok z kratami i okutymi drzwiami skarbca | 25 312 | 60 | iglica ≈ 74.6 | 8 |
| **B „Twierdza skarbca”** | ciemny boniowany kamień, brama-wieża z głębokim łukiem, podniesioną broną i złotym medalionem z kluczem, krenelaż i machikuły, 4 wieżyczki na wspornikach, loggia z balkonem, niski dach za blankami, z tyłu okrągła wieża skarbca (strzelnice z kratami, 2 zegary, złota opaska, kopuła ze złotymi żebrami, świecąca latarnia, złoty klucz-wiatrowskaz); skarbiec wnętrza = izba w podstawie wieży | 26 826 | 56 | wiatrowskaz ≈ 64 | 8 |

Limit: model ≤ 30 000 (oba OK), wnętrze ≤ 25 000 (zawartość sali: lada, meble, żyrandole, skarbiec ok. 8–9 tys.).
Najwyższy punkt miasta zostaje Katedra (81.25); A ≈ 75, B ≈ 64.

## Osie, skala, wymiary
- 1 jednostka = 1 stud. GLB: Blender (x, y, z) → (x, z, −y). Front (wejście) = Blender −Y, jak w `Data/Town/models.luau`
  (rot 180 → front na świat +Z, w stronę bankiera).
- Początek: środek obrysu, posadzka sali z = 0, rynek (plac) z = −3 (niski taras). Bruk wokół jest tylko w renderze.
- Bryła: sala x ±18, y −8..14 (wnętrze x ±16.8, y −6.8..12.8, strop A 12 / B 13). Arkada/loggia y −14..−8.
  A: dzwonnica x ±4.1, y −15..−6.8; przybudówka skarbca x ±6.6, y 14..19. B: brama x ±7, y −15.5..−8; wieża skarbca
  walec r 6.5 w (0, 14) (y 7.5..20.5, wchodzi do sali na y ≥ 7.5 jako krzywa ściana skarbca).
- Schody: 5 stopni po 0.6 (szer. A 22, B 18), od tarasu (A y −15, B y −16) do rynku (A y −19.5, B y −19.75).
  Razem z wszystkim: A x −18.8..19.4, y −20.9..19.5; B x −20.9..20.9, y −21.1..21.6.
- Proponowany wpis modelu (`Data/Town/models.luau`, robi `miasto.uklad`): `id = "ratusz"`, `x = 226, z = -56`,
  `rot = 180`, `y` = wysokość rynku + 3, `special = { x = 226, z = -56, w = 36, d = 28 }`; modele
  `city_townhall_01` (wybrany wariant).

## NPC
- `banker`: bez zmian (226, −36) = model (0, −20, −3), u stóp schodów, twarzą w −Y Blendera (w GLB +Z, na rynek).
  W środku sala ma ladę z 5 okienkami (y 3.3, x ±11); gdyby bankier miał stać w środku: model (0, 4.6, 0), twarzą
  w −Y (do drzwi).

## Siatki `dach_*` (chowane w środku)
- A: wszystko z piętra: ściany z oknami, gzymsy, chorągwie elewacji, schodkowe szczyty, lukarny, dach, listwy, komin,
  strop sali (`dach_strop__WoodPlanks`).
- B: ściany nad stropem, machikuły, blanki, okna z kratami, chorągwie, dach czterospadowy, strop sali.
- Zostają (`wieza_*`): dzwonnica A, brama B, wieżyczki, wieża skarbca B z kopułą. Belki i kolumny sali zostają.

## Kolizja (klocki gry)
Cokół/taras, posadzka, 4 ściany sali z otwartym portalem 5.6 × 8.6 (skrzydła otwarte do środka przy ościeżach),
filary arkady / kolumny loggii, kolumny w sali (A 4, B 2: walce r 0.62), lada (22 × 1.2 × 1.55 do kratki 3.9),
schody (rampa), przybudówka skarbca (A) / walec wieży (B), portal skarbca z okrągłym otworem r 3 (środek z 3.4),
drzwi skarbca (dysk r 3, grub. 0.9, otwarte A 80°, B 45°: lada B stoi 3 study przed portalem). CanCollide false: chorągwie, żyrandole, latarnie, księgi, worki,
monety, dach, iglica, kopuła.

## Światła (PointLight, 8 = limit; ciepłe 255,186,110, pomarańczowe 255,150,80)
Właściciel: Sukiennice w środku za jasne. Tu wnętrze ma ciemną boazerię, ciemny tynk (#6F675B) i ciemną posadzkę;
proponowane Brightness w grze: żyrandole 1.4 / zasięg 16, lada 0.8 / 8, skarbiec 1.2 / 10 (pomarańczowe),
zewnętrzne 2 / 18–22, dzwon / latarnia kopuły 2.2 / 30.

| # | co | A (x, y, z) | B (x, y, z) |
|---|---|---|---|
| 1 | latarnie u stóp schodów (bankier) | (0, −20.1, 1.6) | (0, −20.4, 1.6) |
| 2 | latarnia przy drzwiach skarbca (wschód) | (18.9, 6.5, 7.0) | (18.9, 6.5, 7.0) |
| 3 | świece na ladzie | (0, 4.1, 3.2) | (0, 4.1, 3.2) |
| 4 | żyrandol przedni | (0, −1.5, 8.5) | (0, −1.5, 9.5) |
| 5 | żyrandol tylny (nad skarbcem) | (0, 8.4, 8.3) | (0, 8.4, 9.3) |
| 6 | kruchta pod dzwonnicą / przejście bramy | (0, −12.0, 9.0) | (0, −11.8, 10.2) |
| 7 | dzwon (A) / latarnia kopuły (B), widać z rynku | (0, −10.9, 47.4) | (0, 14.0, 54.5) |
| 8 | izba skarbca za okrągłymi drzwiami (pomarańczowe) | (0, 15.6, 4.6) | (0, 14.0, 4.8) |
Latarenki w arkadzie / loggii i okna to tylko Neon.

## DECYZJE / SESJE (krótko)
- 2026-12-17 R07 miasto.ratusz: Ratusz ze Skarbcem (ratusz + bank) zastępuje generatorowy `townHall`; dwa warianty
  bryły do wyboru przez właściciela (A flamandzki z dzwonnicą, B twierdza z kopułą skarbca), wspólne wnętrze sali
  bankowej z ladą, żyrandolami i okrągłymi drzwiami skarbca.
