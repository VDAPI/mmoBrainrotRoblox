# swiat.przystan-rybaka v02 (2026-12-25, po ocenie krytyka 73)

- `v02.glb` zastępuje `v01.glb` pod tą samą nazwą `world_fisher_haven_01`: 31 822 trójkąty, 66 siatek po złączeniu (największa
  4 808), obrys 112 × 108, wys. 32. Początek układu, obrót, skala (1), poziom wody (0) i lądu (3) bez zmian.
- **Nowe:** chata rybaka pod kadłubem starego statku (dziób nad drzwiami od drogi, rufa z trzema oknami nad gankiem od stawu),
  przy niej kwadratowa latarnia przystani (z daleka widać jej światło), wędzarnia otwarta na podwórze, nabrzeże z sieciami,
  żaglówka przy pomoście, pochylnia z łodzią, podwórze z ubitej ziemi i desek, otwarta wiata wozu, wózek z połowem.
- **Poprawione błędy v01:** okna miały krzyże (teraz dwa pionowe pręty), latarnie wisiały na ramionach (stoją na słupach),
  pale głowicy pomostu i jazu nie sięgały dna, wiata wozu stała w zboczu, pochylnia była pod ziemią, wnętrza łodzi zakrywała
  niebieska płyta, stojaki sieci wisiały nad skarpą.
- **Druga runda (krytyk 86):** ryby na suszarniach, pod dziobem i w wędzarni mają dłuższe ciało i rozwidlony ogon; na grzbiecie
  trawiastego wału przy drodze stoi niski płot z wikliny (y -63…-65) z siecią i wiosłami, a w jego przerwie łódź stępką do góry
  (4.5, -64.9), wszystko z kolizją i poza ścieżkami; kwiaty w skrzynkach to pochylone kielichy z liśćmi; w szopie na łodzie
  druga lampa na półce wschodniej ściany (35.25, 1.25). Ściany i spody schowane w gruncie usunięte z siatki. `teren.json` sięga teraz
  do y -80 (tam grunt jest na ok. 7).
- **Teren:** `teren.json` to grunt gry pod modelem (zrzut `tools/world_audit.luau`, co 2 study). Każdy pal, słup, kamień i trzcina bierze
  z niego swoją stopę (`gz`). Po zmianie `pads` albo jeziora trzeba go zrobić od nowa.
- **Bez zmian w danych miejsc:** rybak (-13.5, -16) na ganku od stawu, wędkarz (-3, -12), sieć zadania (-24, -30), 4 łowiska, 3 drabinki, wóz.
- **Przestawione:** chata sąsiada z (-6, -50) na (-27.5, -50), wiata z (40, -50) na (35.2, -49), drogowskaz (20.6, -36.4), tablica
  (10.4, -21), wędzarnia (-33, -20.5). `pads` dostają cztery łaty `Ground` pod ścieżkami (bez zmiany wysokości).
- **Kolizje i światła:** `tools/kit/world_models.py`; do wiaty i na pochylnię da się wejść.
- **Do sprawdzenia w Studio:** trawa terenu przy deskach ścieżki, blask latarni nocą, dym z komina.

---

# Wpisy do plików wspólnych: swiat.przystan-rybaka v01

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Co to jest
Przystań Rybaka (PLAN.md §2 posterunki Łąk, §9 „chata rybaka i pomost”, §12): bezpieczna osada rybacka z wozem nad
Młyńskim Stawem. Obrys **ok. 113 × 101 studów z wodą** (x −58.4…55.0, y −59.9…40.8, z −4…19.1), **22 842 trójkątów**
(limit ~28k). Elementy: chata rybaka (strzecha, ganek, sieci i pływaki na ścianie, złota rybka nad drzwiami, ogródek
za płotem z wikliny), wędzarnia (kamień + osmalone deski, wywietrznik na kalenicy, otwarte drzwi, rzędy wędzonych ryb,
żar), 3 chaty sąsiadów (2 strzechy, 1 czerwony gont; skrzynki z kwiatami, ławki), sznur z praniem, pomost 43 st.
z głowicą T i bocznym pomościkiem, 4 miejsca łowienia, szopa na łodzie na palach z łodzią w środku i pochylnią,
6 łodzi (2 przy pomoście, w szopie, na pochylni, przy jazie, odwrócona na kozłach), 2 stojaki z sieciami,
2 suszarnie ryb, stół do patroszenia, jaz (dwa ramiona palików z wikliną w kształcie V) z więcierzem i tyczkami
z czerwonymi szmatkami, kosze na węgorze, 22 kępy trzcin z pałkami, ~50 liści grzybieni z kwiatami, przystanek wozu
(wiata z ławkami i godłem koła, notatki), poidło i żerdź do uwiązania koni, wózek ręczny z rybami, drogowskaz,
tablica ogłoszeń przy pomoście, 3 latarnie przy ścieżce, beczki, skrzynie, worki.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 21 siatek + znacznik `world_fisher_haven_01__ref` (sześcian 1 studa na
  lądzie u nasady pomostu, Blender (0, −9, 3.5); do `tools/studio/sort_imports.luau` → `Assets.Kit.world`).
  Proponowana nazwa: `world_fisher_haven_01.glb`.
- **Wszystkie siatki mają wspólny początek** (0, 0, 0) = poziom wody na osi pomostu, na linii brzegu. Ląd = −Y Blendera
  (+Z gry), staw = +Y Blendera (−Z gry). Blender (x, y, z) → gra (x, z, −y).
- Poziomy: **woda z = 0**, ląd i pomost **z = 3**, brzeg (skarpa) między y −7 a y −2, pale do z −4.
- Siatki (trójkąty): `przystan_brzeg` 4 734 (trzciny, grzybienie, sieci, suszarnie, stół), `przystan_pomost` 3 712
  (pomost, miejsca łowienia, umocnienie brzegu), `przystan_rybak` 3 102, `przystan_przystanek` 1 788 (wiata wozu,
  poidło, wózek, drogowskaz, tablica), `przystan_szopa` 1 664, `przystan_dom1` 1 574, `przystan_jaz` 1 348,
  `przystan_wedzarnia` 1 294, `przystan_dom3` 1 066, `przystan_dom2` 798, `przystan_rekwizyty` 762, `przystan_lodzie`
  730; do tego `*_swiatlo` (okna, latarnie, żar) razem ~270.
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`). Nowe względem Portu Mgieł do `KitColors`:
  `strzecha` #A68C55, `strzecha_l` #7D6738, `strzecha2` #8C7444, `sadza` #2E2621, `okiennice2` #4F6B4A,
  `ryba2` #A8743A, `wiklina` #8A7048, `trzcina` #7A8A4A, `trzcina2` #8E9A58, `palka` #5A3A24, `lisc` #4E7A3A,
  `lisc2` #5E8A44, `kwiat` #E8D27A, `kwiat2` #E6C8D2, `kapusta` #7FA05A, `woda` #3E6F7A, `tynk` #D8CFBC.
  Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862, `zar` #FF6A1A (żar w wędzarni).
- Pojedyncze płaszczyzny: liście grzybieni (jednostronne, normalna w górę), pranie i oczka sieci (dwustronne parami).

## Światła (PointLight #FFA857, żar #FF7A30), Blender (x, y, z), moc / zasięg
- Pomost: latarnie na słupach (2.2, −4.1, 8.9), (−4.1, 10.0, 8.9), (4.1, 26.0, 8.9), zasięg 18.
- Miejsca łowienia: latarenki (−13.2, 35.2, 6.4), (−0.7, 35.2, 6.4), (9.3, 35.2, 6.4), (8.6, 19.0, 6.4), zasięg 14.
- Ścieżka: (21.3, −40.0, 9.0), (6.8, −26.0, 9.0), (−32.0, −10.3, 8.5), zasięg 18. Wiata wozu (42.0, −45.8, 8.1).
- Drzwi chat (zasięg 14): rybak (−13.1, −16.8, 7.8) + ganek (−18.8, −14.9, 7.6), dom1 (−45.2, −32.5, 7.8),
  dom2 (−0.5, −49.6, 7.8), dom3 (40.3, −26.5, 7.8), szopa: tył (34.4, −13.4, 7.8), brama wodna (34.8, 11.1, 8.3).
- Wędzarnia: żar (−31.8, −17.2, 3.8), ciepły pomarańczowy, zasięg 10; **dym z wywietrznika** = ParticleEmitter
  (szary, wolny) na kalenicy ok. (−31.5, −21.0, 13.5) – w modelu nie ma geometrii dymu.

## NPC i miejsca (dla programisty / `Data`)
- **Rybak (podstawowa wędka, PLAN §12)**: na ganku chaty, przed drzwiami (−13.5, −16.0, 3), twarzą do stawu (+Y).
  Tu sprzedaż/naprawa podstawowej wędki i skup ryb; lepsze wędki tylko w Porcie Mgieł.
- **Punkty łowienia** (`GatherNodes` `fishing_meadows`, poziom 1, woda `fresh` w `Data/Fish`): gracz stoi przy ławce,
  spławik/punkt wody 7–8 st. dalej:
  A gracz (−11.0, 32.0, 3) → woda (−9.0, 40.6, 0); B (1.5, 32.0, 3) → (3.5, 40.6, 0); C (11.5, 32.0, 3) → (13.5, 40.6, 0);
  D boczny pomościk (5.4, 16.8, 3) → (14.0, 14.8, 0). Opcjonalny 5. punkt przy jazie z łodzi – nie stawiałem.
- **Wóz / odrodzenie**: zatoczka przed wiatą (x 14…36, y −64…−46, z 3), wóz z zestawu `posterunek_woz` najlepiej
  w (28, −55) obrócony wzdłuż drogi (droga przychodzi z −Y przez x ≈ 26). Odrodzenie przy wiacie (36, −50, 3).
- **Tablica ogłoszeń** (zadania) u nasady pomostu (9.0, −14.0), lico na −Y/+X (obrót −0.55 rad).
- Drogowskaz (16, −42): 3 ramiona – Wieś Młyńska / pomost / Posterunek Wąwozu (napisy dodaje gra, deski są gładkie).

## Kolizje (programista / teren)
- Pomost: pudełka górą na z 3 (grub. 1.2): trzon x −2.6…2.6, y −8…28; głowica x −15…15, y 28…35; boczny x 2.6…8.6,
  y 13…18.5; przystań łodzi x −7…−2.6, y 4…8. Drabinki bez kolizji.
- Szopa: ściany boczne x 23.8…24.3 i 35.8…36.3, y −12…10; tylna y −12; pomosty wewnątrz z 3 (x 24…26.6 i 33.4…36);
  środek otwarty (woda, łódź bez kolizji). Pochylnia od (21, −15, 3) do (21, 7, −1.6).
- Chaty, wędzarnia, wiata = pudełka z obrysów (`cottage(c, rz, W, D)` w `build.py`), jaz bez kolizji (gracz brodzi
  w płyciźnie albo nie), trzciny/grzybienie/sieci/pranie bez kolizji, płoty z wikliny kolizja cienkim pudełkiem.
- Wnętrz brak (drzwi zamknięte; wędzarnia ma płytką ciemną wnękę z rybami i żarem).

## Uwagi
- Teren (łąka, skarpa, piasek, dno), droga, woda, drzewa, góry, młyn po drugiej stronie stawu i postacie są tylko do
  renderów. Kompozytor stawia osadę na brzegu Młyńskiego Stawu (woda z 0 jak w mieście, PLAN §13), ląd na z 3.
- Bez krwi (ryby całe, bez noży), bez symboli religijnych: godła to koło wozu (sieć posterunków) i drewniana/złota
  rybka (rybak i miejsca łowienia).

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R09: Przystań Rybaka v01 (osada rybacka z wozem nad Młyńskim Stawem ok. 113 × 101 st.: chata
  rybaka z wędzarnią, 3 chaty, pomost z głowicą T i 4 miejscami łowienia, szopa na łodzie, jaz, przystanek wozu;
  Blender, 22 842 trójkątów), montaż `zespol/swiat/R09/przystan-rybaka/v01_montaz.png`, czeka na krytyka i kartę.
