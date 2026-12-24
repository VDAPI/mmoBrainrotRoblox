# miasto.ratusz v1: wpisy do plików wspólnych (nie edytowane, do przeniesienia)

Ratusz ze Skarbcem zastępuje generatorowy `ratusz` (townHall) na wschodnim brzegu: działka 36 × 28 w (226, −56),
rot 180. Dwa warianty bryły z jednego skryptu: `python3 build.py A` → `vA.glb`, `python3 build.py B` → `vB.glb`;
`python3 build.py A render N` → `vA_N.png` (1 front 3/4 z rynku, 2 tył/wschód z góry, 3 wnętrze od drzwi).

| Wariant | Pomysł | Trójkąty | Siatki | Wysokość | PointLight |
|---|---|---|---|---|---|
| **A „Ratusz flamandzki”** | ciepły piaskowiec, arkada z ostrołukami, piętro pod stromym łupkowym dachem między dwoma schodkowymi szczytami, dwie schodkowe lukarny od frontu, kwadratowa dzwonnica nad kruchtą: 4 ciepłe tarcze zegara, galeria z 4 wieżyczkami, otwarta ośmioboczna izba z dzwonem (świeci), iglica ze złotym pierścieniem, kulą i chorągiewką; skarbiec jako boniowana przybudówka z tyłu z kratami i złotym kluczem, wschodni bok z kratami i okutymi drzwiami skarbca | 25 312 | 60 | iglica ≈ 74.6 | 8 |
| **A2 = A + poprawki** | jak A; medalion Ø 3.8 z kluczem, szyld z kluczem przy arkadzie, okna z ramą i krzyżem, bonie i pas ciosów na parterze, piętro tynkowane, wnętrze: równe kliny portalu, ciemniejsze kolumny, granatowe chorągwie | 29 614 | 63 | iglica ≈ 74.6 | 8 |
| **B „Twierdza skarbca”** | ciemny boniowany kamień, brama-wieża z głębokim łukiem, podniesioną broną i złotym medalionem z kluczem, krenelaż i machikuły, 4 wieżyczki na wspornikach, loggia z balkonem, niski dach za blankami, z tyłu okrągła wieża skarbca (strzelnice z kratami, 2 zegary, złota opaska, kopuła ze złotymi żebrami, świecąca latarnia, złoty klucz-wiatrowskaz); skarbiec wnętrza = izba w podstawie wieży | 26 826 | 56 | wiatrowskaz ≈ 64 | 8 |

Limit: model ≤ 30 000 (oba OK), wnętrze ≤ 25 000 (zawartość sali: lada, meble, żyrandole, skarbiec ok. 8–9 tys.).
Najwyższy punkt miasta zostaje Katedra (81.25); A ≈ 75, B ≈ 64.

## vA2 (R07: wariant A + poprawki krytyka) — proponowany do gry
`python3 build.py A2` → `vA2.glb` (29 614 trójkątów, 63 siatki, 8 PointLight, iglica ≈ 74.6; pliki A i B bez zmian).
- Bank czytelny z rynku: medalion nad kruchtą Ø 3.8 (złoty pierścień, granatowe pole, złoty klucz w reliefie, z 16.7),
  chorągwie wieży skrócone nad nim; szyld na kutym wysięgniku przy wschodnim łuku arkady (filar x 10.35, wystaje 3.3
  w stronę rynku, tablica 2.2 × 3 granatowa ze złotą ramką i kluczem po obu stronach, spód z 7.1 = przejście wolne).
- Okna: każdy ostrołuk (parter, piętro, wieża, lukarny) ma ramę #3B2A1F, krzyż (słupek + ślemię na 60 %) i parapet;
  świeci 8/14 okien piętra (+ 2 na wieży, 1 z 2 lukarn) ≈ 55–60 %.
- Parter: narożne bonie (Slate #A7A49D, co 1.4, do gzymsu; nad stropem w `dach_`), pas 3 warstw ciosów do 2.55
  z listwą pod parapetami. Piętro: tynk `tynk__Plaster` #CFC7B6 (nowa siatka), szczyty zostają kamienne.
- Wnętrze: bez figury urzędnika (to był tylko statysta renderu, nie część modelu), portal skarbca z 14 równych klińców
  `portal_skarbca__Slate` #8E8C88 i dużym zwornikiem (głębszy 0.55), klucz nad portalem wyżej; kolumny o 2 tony
  ciemniejsze (trzon #7E7B76, baza/głowica #5E5C59); dwie chorągwie na tylnej ścianie granatowe #1E2A44.
- Nie zrobione: kopuła ze złotymi żebrami z B nad przybudówką skarbca (≈ 700–900 trójkątów, przekroczyłaby 30 000).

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
- 2026-12-17 R07 miasto.ratusz vA2: do gry idzie wariant A2 (A + poprawki krytyka): czytelny bank z rynku
  (medalion z kluczem Ø 3.8, szyld na wysięgniku), okna z ramą i krzyżem, piętro tynkowane, parter z boniami.
- 2026-12-17 R07 miasto.ratusz: Ratusz ze Skarbcem (ratusz + bank) zastępuje generatorowy `townHall`; dwa warianty
  bryły do wyboru przez właściciela (A flamandzki z dzwonnicą, B twierdza z kopułą skarbca), wspólne wnętrze sali
  bankowej z ladą, żyrandolami i okrągłymi drzwiami skarbca.

## v3 (R25: A2 + skrzydło rady od strony +X)
`python3 build.py A3` → `v3.glb`; `python3 build.py A3 render 1|2|3` → `v3_1..3.png`. Korpus, wieża, wnętrze, schody,
drzwi i 8 świateł bez zmian (te same części i kolory).
- Skrzydło: x 18.02..37, ściana frontowa y −9, tył parteru y 0.9, tył piętra (na wspornikach) y 1.5. Taras z balustradą
  i balkon sięgają do y −12.5 / −11.95, czyli 1.5–2 za licem arkady korpusu (y −14). Ściana jest cofnięta o 5, a nie
  2–3, bo wschodni łuk arkady korpusu (y −12.6..−9.4) inaczej trafiałby w filar; teraz wychodzi się nim na taras.
- Głębokość 10.5, nie 24: dalej są drzwi skarbca (y 1.7..5.3) z latarnią i światłem nr 2, które miały zostać.
- Parter: 4 ostrołuki (światło 3.4 × 8.9), podcień 5.2 głęb., łuk na wschód z murkiem, 2 drzwi atrapy, tablica z
  edyktami, ławki. Własne schody 5 × 0.6 (x 24.3..31.2, y −17..−12.5).
- Piętro (z 12..20): wysokie okna z jednym słupkiem rozwidlonym w łuku (bez ślemienia = bez krzyża), balkon ogłoszeń na
  3 wspornikach z pulpitem, 3 chorągwie (klucz, wieża, klucz), 2 maszty z flagami.
- Dach: kalenica z 27.5 (wysokość 7.5 = połowa korpusu), schodkowy szczyt, 3 lukarny, sygnaturka z dzwonkiem (z 37).
- Trójkąty 29 614 → 39 278 (+32.6%), siatki 63 → 65.
- Nowe części: `skrzydlo_pokrycie__Slate` #343B47, `skrzydlo_listwy__Slate` #252A33 (bez `dach_`, zostają w środku).
- Pudło: przed min (−18.8, −20.85, −3.3) max (19.42, 19.46, 74.62); po min (−18.8, −20.85, −3.3) max (37.9, 19.46, 74.62).

### `tools/kit/town_models.py`, wpis `city_townhall_01` (sprawdzone na kopii: 302 klocki kolizji)
- `'label': 'miasto.ratusz v3', 'glb': 'v3.glb'`, `'ground': (-26, -28, 44, 26)`; `interior` i `hide` bez zmian.
- `'add'`: dołożyć `lambda deep: ramp((24.3, 31.2), (-17.0, -12.5), (-3.0, 0), deep)`.
- `'lights'`: dołożyć `point((23.4, -5.0, 8.2), 16, 1.6), point((32.1, -5.0, 8.2), 16, 1.6)`.
- `'core'`: dołożyć `(19.6, -12.8, 38.0, 1.8), (22.6, -18.1, 32.9, -12.8)`.
- Bryły skrzydła (gdyby robić ręcznie; x, y, z): taras 18.8..37.9 / −12.7..1.7 / −3.3..0; zamknięte pokoje 18..37 /
  −2.6..0.9 / 0..12; ściana przy korpusie 18..18.6 / −9..−2.6 / 0..12; filary y −9..−7.8, z 0..12: x 18..19.54,
  22.94..23.88, 27.28..28.22, 31.62..32.56, 35.96..37; ściana wschodnia x 35.8..37: y −7.8..−6.8 i −3.6..−2.6 (z 0..12),
  murek −6.8..−3.6 (z 0..2.6); balustrady wys. 2.5: x 20.4..23.75 i 31.75..37.35 przy y −12.15, x 37.35 dla y −12..−9.4.
- Plan miasta (`Logic/ModelFrame`, rot 180): model +X = świat +X, więc skrzydło stoi na x 244..264, z −59.8..−45.3, a
  jego schody na x 248.5..259, z −46..−40. `special` 36 × 28 go nie obejmuje: zostawić to miejsce wolne (latarnia l021
  (260, −37.8) stoi tuż przed schodami, nie koliduje).

## v4 (R25, poprawki po krytyku 7b)
`python3 build.py A4` → `v4.glb`; `python3 build.py A4 render 1|2|3|4` → `v4_1..4.png` (rynek, z góry, okna korpusu, ściana
wschodnia). Bryła, wnętrze, schody, drzwi i 10 świateł jak w v3; skrypt nadal buduje A, A2, A3 i B bez zmian.
- Okna korpusu, wieży i lukarn: bez ślemienia, słupek rozwidlony w łuku. Krata okna parteru od wschodu: same pręty pionowe.
- Okrągłe okno w szczycie: zachodnie z 3 ramionami co 120°, wschodniego nie ma. Wschodnia ściana piętra: okna y −8 i y 0
  zamurowane, zostaje y 8.
- Czarne szczeliny: ściany boczne i czołowe obie szły do samego narożnika, więc na pasie 1.2 studa ich lica leżały na sobie w
  jednej płaszczyźnie; bonie zakrywały tylko część pasa. Ściany boczne (sala, piętro, dzwonnica) kończą się teraz na
  wewnętrznym licu ściany czołowej. Tak samo cofnięte: krawędź stropu sali i tył kamiennych łuków. Czarny pasek przy
  piętrze skrzydła to był kawałek ciemnego okna y −8. Ciemna belka na wieży między chorągwiami to okap dachu, który
  przebijał jej lico: połać od frontu omija teraz wieżę.
- Chorągwie (elewacja, wieża, sala): godła i obszycia przed tkaniną, obszycie jaskółczego ogona, większe godła na długich.
- Skrzydło: bez 2 masztów z flagami, ściany piętra tynkowane.
- Trójkąty 39 278 → 38 624, siatki 65 → 66. Nowa siatka: `tynk__Plaster` #CFC7B6 (bez `dach_`, zostaje, gdy gracz jest w
  środku; ten sam kolor co `dach_tynk__Plaster`).
- Pudło bez zmian: min (−18.8, −20.85, −3.3) max (37.9, 19.46, 74.62).
- `tools/kit/town_models.py`: wpis z v3 bez zmian, tylko `'label': 'miasto.ratusz v4', 'glb': 'v4.glb'`.
