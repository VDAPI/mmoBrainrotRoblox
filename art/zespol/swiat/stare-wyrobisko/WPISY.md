# v03 (2026-12-26): czynna kopalnia koboldów

W grze stoi **v03** (`build_v03.py`, `v03.glb`); wpisy w plikach wspólnych są zrobione. v02 i v01 niżej to historia.
Obrys, dno i wysokość krawędzi jak w v02, bo teren jest pod nie wycięty.

- Podkowa jest cięta w sektorach, każdy z własnymi półkami: zarośnięty wschód, wodospad z półką i basenem, wielkie lico nad
  sztolnią (ślady wierteł, piły, niedocięty monolit, rusztowanie), kołowrót deptakowy w szopie z rampą i saniami, nory koboldów,
  osuwisko (można po nim wejść).
- Sztolnia w środku kadru: trzy ramy z bali, daszek z płomieniem, światło w głębi za deskami, tor do hałdy.
- Dwór sztygara (Elita): tron z wózka na stopniach (1,3×), wachlarz narzędzi, sztandary, krąg kamieni, świece; za nim wyłamana
  skała z pięcioma na wpół wyciętymi blokami (11–20 wys.), boki zamykają hałdy (deski zdjęte).
- Kałuże są wpuszczone w dno (woda na 0, brzeg ze spadkiem), koleiny leżą ciągiem 0,03–0,05 nad żwirem.
- Drabiny stoją z dala od daszków nor; tyczki daszków sięgają półki, która naprawdę jest pod nimi.
- Szew ochry w ścianach to cienkie warstwy, nie jednolite bloki. Przy kołowrocie stanowisko łupania bloku (kliny, młot).
- Znaki mają tylko obrazki (płomień nad ogarkiem, kilof, oczy i zęby).
- Kolizję spisuje sam `build_v03.py` (`SOLIDS`), 7 drabin i 3 biegi rusztowania to `TrussPart`.
- `QuarryTunnel_2` i `_3` zastąpiły drzwi nor po bokach sztolni; kotwice `tunnel_1..3` bez zmian.
- Ozdoby `dressing_old_quarry_*` zostają na swoich miejscach.
- Obrazy: `widoki_v03.py` (v03_1 wejście, v03_2 plac, v03_3 Elita, v03_4 z góry).

# Wpisy do plików wspólnych: swiat.stare-wyrobisko v02 (i v01 poniżej)

Nie edytowałem plików wspólnych. Do gry wstawiamy **v02**. Sekcja v01 niżej zostaje jako historia i dla tego, co się
nie zmieniło: `replacesBuilds`, `Zostają`, kolory v01, lista kolizji.

# v02

Ocena v01: 68, uwaga właściciela: „moze byc to troche wyzsze, wiecej klifow, ale takto zayebiste”. W v02 zostało
wszystko, co się podobało: podkowa otwarta na południe, rusztowania, sztolnia, wózki i tor, stół kamieniarski,
chata, latarnie, kwiaty i pusty plac na dnie. Zmieniło się to:
- **Wyżej.** Krawędź jest na ~44–49 zamiast 22–26, czyli 1.8× wyżej.
- **Cztery tarasy z ciętego kamienia zamiast trzech.** Lica mają po 8 studów i są pionowe, ze ściętych bloków w
  trzech warstwach skały (tarasy na 8 / 16 / 24 / 32). Półki mają 6 studów szerokości.
- **Naturalne urwisko nad tarasami.** Nad czwartym tarasem stoi ~12 studów dzikiej skały (32 → 44, poszarpana
  górna linia do ~46). W każdej kolumnie są trzy ławice skały: dolna często podcięta, górna często wysunięta jako
  mały okap. Kolumny mają różną szerokość, a skała jest w trzech szarych tonach (`skala`, `skala2`, `skala3`),
  ciemniejszych od jasnego, ciętego wapienia.
- **Nawisy.** Cztery skalne półki wysuwają się z urwiska nad górny taras (kąty 140°, 98°, 57° i 18°, wysięg 4.4–8
  studów, spód 6.5–7 nad półką, więc da się pod nimi przejść). Na wierzchu mają murawę, a z krawędzi zwisa mech.
- **Ostroga.** Skalny cypel z pięciu pochylonych słupów skalnych (do ~19.5) wysuwa się z zachodniej ściany na dno
  (kąt 167°). U stóp leżą odłamki.
- **Skałki na krawędzi.** Dziewięć grup zwietrzałych głazów.
- **Strumyk.** Źródło wypływa spod nawisu na 57° i spada na górny taras (32) do sadzawki w kamiennym kręgu. Stamtąd
  strużka spływa kaskadą po czterech licach (z pianą u stóp każdego) i rynienkami przez półki do kałuży na dnie.
- **Trzecie rusztowanie.** Rusztowania schodzą schodkowo na kątach 128° (dno → 8), 112° (8 → 16) i 142° (16 → 24),
  każde z dwoma pomostami i drabinami. Siedem drabin prowadzi na kolejne tarasy, w tym jedna na urwisko (122°).
  Drewniana rampa nadal prowadzi z dna na pierwszy taras.
- Na tarasach jest więcej stosów bloków (6) i piargu (38 kup).

## Kit / import (v02)
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), **29 700 trójkątów** (limit ~30 000, każdy obiekt < 5 000), 15
  obiektów `wyrob_<element>` + sześcian 1 stud `world_old_quarry_01__ref` w początku sceny. Każdy obiekt ma własne
  sloty materiałów, a początek obiektu to środek dołu.
  - `sciany` 2484 (lica i półki tarasów 1–2);
  - `sciany2` 3456 (lica i półki tarasów 3–4);
  - `urwisko` 2306 (**nowe**: naturalne urwisko, 4 nawisy, ostroga, skałki na krawędzi, kamienie wokół sadzawki);
  - `skarpa` 876 (trawiasta krawędź zbocza i skalna warga);
  - `woda` 380 (**nowe**: spadek, sadzawka, kaskady, rynienki, kałuża);
  - `dno` 370;
  - `bloki` 2448;
  - `sztolnia` 1906;
  - `rusztowanie` 3738 (3 rusztowania, rampa, 7 drabin);
  - `chata` 1674;
  - `latarnie` 600;
  - `trawa` 3644 (225 kęp);
  - `kwiaty` 3216 (135 kęp);
  - `drzewa` 1864 (krzaki i 12 drzew);
  - `zielen` 738 (mech na licach, nawisach i ostrodze).
- Obrys jak w v01: x −70…70, y −68…72 = **140 × 140 studów**. Wysokości:
  - dno 0, tarasy 8 / 16 / 24 / 32;
  - urwisko do 44 (poszarpane, miejscami ~46–48);
  - krawędź zbocza 44.6 → 49 (na końcach podkowy schodzi do ~5);
  - drzewa na krawędzi do **61**;
  - ściany sięgają do −1.
- Elipsy o środku (0, 8):
  - lica tarasów: (35, 29), (41, 35), (47, 41), (53, 47);
  - podnóże urwiska: (58, 52);
  - początek trawy na krawędzi: (60.5, 54.5);
  - zewnętrzny obrys: (69, 63).
  Łuk podkowy biegnie od −28° do 208°. Dno jest trochę mniejsze niż w v01 (35 × 29 zamiast 38 × 32).
- Punkty (Blender):
  - sztolnia: lico (4.9, 36.7), przed nią (4.3, 32.8);
  - rusztowania: (−20, 29) dno → 8, (−14, 38) 8 → 16, (−35, 32) 16 → 24;
  - rampa: (31, 12.5) → (24, 27) na +8;
  - ostroga: ok. (−29, 13);
  - sadzawka na górnym tarasie: (30, 49) na +32;
  - kałuża na dnie: (17, 29.5);
  - nawisy: (−41, 39), (−7.5, 55.5), (29, 48), (51, 23), wszystkie na ~38.5–39 (spód);
  - chata (41, −27), stół kamieniarski (−24, −2) i droga bez zmian.
- **Otwarte pole pod spawn**: dno x −20…22, y −40…22 (poza torem i kałużą) oraz półki tarasów (6 studów).
- Nowe kolory (do `KitColors`):
  - skała: `skala` #A39D90, `skala2` #8E887C, `skala3` #B5AE9F;
  - woda: `woda` #8EC3DA (strumień), `woda2` #DCEFF6 (piana), `woda3` #5E92AE (sadzawka, kałuża, rynienki).
  Wodę warto dać jako `Glass` albo `SmoothPlastic` z Transparency ~0.2. Bez kolizji, ewentualnie z `CanCollide =
  false` i dźwiękiem strumyka w sadzawce.
  Reszta kolorów jak w v01.
- Światła: PointLight #FFA857, Brightness ~1.5, zasięg ~14, w 12 punktach (Blender):
  - sztolnia (−0.7, 32.5, 3.9) i (9.3, 31.4, 3.9);
  - rusztowania (−19.3, 27.3, 9.9), (−12, 37.2, 18) i (−32.5, 32, 26);
  - rampa (28.9, 9.7, 3.7);
  - chata (33.7, −25.3, 4);
  - słupy (−8.5, −47, 4.2), (6.5, −36, 4.2), (−32, −14, 4.2), (31, 6, 4.2) i (−12, 26, 4.2).

## Ustawienie w grze (v02)
- Ustawienie jak w v01: **at = { x = 552, z = −120 }**, **rot = 90** (wylot na zachód), te same `replacesBuilds`,
  tak samo zostają `MinerShed`, `QuarryTunnel_2` i `QuarryTunnel_3`. Kotwica `tunnel_1` idzie przed sztolnię: Blender
  (4.3, 32.8) → mapa ok. **(584.8, −124.3)**, y = dno + 1.
- `avoid`: koło { x = 560, z = −120, r = 72 } jak w v01.

## Teren (v02: krawędź wyżej, zmiana względem v01)
- Model nadal nie schodzi niżej niż −1. Pod elipsą ((bx)/70)² + ((by − 8)/64)² < 1 (Blender) teren musi być
  **płaski na wysokości dna modelu**.
- Proponuję postawić początek modelu **na −12.5** (najgłębszy poziom dawnego dołu), a nie na −7 jak w v01. Wtedy
  wysokości nad łąką są takie:
  - plac −12.5;
  - tarasy −4.5 / +3.5 / +11.5 / +19.5;
  - urwisko do +31.5;
  - krawędź +32 → **+36.5**.
  `Shape.quarry.levels` spłaszczyć do jednego dna, np. `{ e = 1.07, y = nil }, { e = 0.98, y = −12.5 }, { e = 0, y =
  −12.5 }`. Gdyby model stanął na −7 jak w v01, krawędź wyszłaby na +42 nad łąkę.
- Za tyłem podkowy (wschód) teren musi wznieść się do krawędzi modelu, wyżej niż w v01. Proponuję nowy pagór w
  `hills`: `{ x = 645, z = −120, rx = 85, rz = 105, rot = 0, h = 36, flat = 0.35 }` (do strojenia w Studio). Ma
  sięgać ~+36 przy zewnętrznym obrysie modelu (elipsa 69 × 63) i łagodnie opadać na wschód i na boki. Model ma
  własną murawę na krawędzi, którą teren może przykryć od zewnątrz.
- Końce podkowy (północ i południe przy wylocie) schodzą do ~5 nad dnem, czyli ~−7.5 pod łąką. Teren łąki musi tam
  zejść do krawędzi modelu łagodnym stokiem. Najprościej zrobić to szerszym przejściem `e = 1.07 → 0.98` w
  `levels`.
- Rampy `BASE_RAMPS` nr 3 i 4 trzeba usunąć tak jak w v01. Rampę nr 2 trzeba wydłużyć do −12.5, tak żeby kończyła
  się na dnie przed wylotem (ok. 480, −122). Spadek 12.5 na ~50 studiach to ~14°.
- Obiekt `dno` można usunąć tak jak w v01, jeśli teren ma żwir.

## Kolizje / rozgrywka (v02, zmiany)
- Kolizja dla `urwisko` (urwisko, nawisy, ostroga, skałki) i `sciany2` jak dla ścian.
- Bez kolizji: `woda` (strumień, sadzawka, kałuża są tylko na wierzchu podłogi) i mech na nawisach.
- Lico tarasu ma 8 studów, więc nie da się go przeskoczyć. Na tarasy wchodzi się:
  - rampą (dno → 8);
  - trzema rusztowaniami (dno → 8 → 16 → 24);
  - drabinami: 68° (8 → 16), 30° i 78° (16 → 24), 14°, 104° i 160° (24 → 32), 122° (32 → 44);
  - końcami podkowy, gdzie wszystkie półki schodzą do dna.
  Pod 7 drabin i 3 rusztowania trzeba dodać niewidoczne `TrussPart` (punkty w `ladders()` i `scaffold()` w
  `build.py`, `--ver v02`).
- Pod nawisami jest ≥6.5 studa prześwitu nad górnym tarasem, więc da się tam przejść, a potwory mogą się tam
  schować.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Stare Wyrobisko v02 (wyżej i więcej klifów: 4 tarasy po 8 st. + urwisko do 44, nawisy, ostroga,
  strumyk; 29 700 trójkątów, 15 obiektów, 140 × 140 st.), montaż `art/zespol/swiat/stare-wyrobisko/v02_montaz.png`.

# v01 (poprzednia wersja)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Stare Wyrobisko: opuszczony kamieniołom odkrywkowy z wejściem do kopalni, wgryziony w zielone zbocze Szepczących Łąk
(expowisko `meadows_diggings`, kobold-górnicy i goblińscy zwiadowcy, poziom 11–15). Podkowa ścian z jasnego wapienia
otwiera się na południe, w stronę drogi. Ściany tną **trzy tarasy po 7 studów** (7 / 14 / 21). Każde lico jest
z ciętych bloków w dwóch warstwach skały, lekko cofniętych i w kilku tonach, z kilkoma wystającymi, niedociętymi
blokami. Półki tarasów mają 8 studów szerokości, da się po nich chodzić, a na obu końcach podkowy łagodnie schodzą do
dna. Z tyłu każdej półki rośnie pas trawy, z krawędzi zwisa mech, a na górze jest trawiasta krawędź, która wznosi się
dalej w zbocze (do 26).

Pod północno-zachodnią ścianą stoi drewniane rusztowanie: 4 przęsła, dwa pomosty, drabiny. Górny pomost jest na
poziomie pierwszego tarasu. Na pierwszym tarasie stoi drugie rusztowanie (3 przęsła), które sięga drugiego tarasu.
Wzdłuż północno-wschodniej ściany biegnie drewniana rampa z poręczą z dna na pierwszy taras. Drabiny prowadzą na
górny taras oraz z dna na pierwszy taras na zachodzie. W północnej ścianie jest zabita deskami sztolnia: skalny
okap, drewniany portal, deski przybite w poprzek, dziura u dołu i dwie latarnie. Ze sztolni wychodzi tor dla wózków
z podkładami. W wylocie sztolni stoi wózek z rudą, a na końcu toru leży wywrócony wózek z rozsypaną rudą, zgiętą
szyną i luźnym kołem. Do tego dochodzą:
- stosy ciętych bloków (na dnie i na tarasach) i pojedyncze bloki;
- rozbity stół kamieniarski: złamana noga, przechylony blat, na nim do połowy przecięty blok, a obok połamana piła
  ramowa, kliny i pobijak;
- dwa stojaki z kilofami, młotami i łopatami;
- chata robotnika przy wylocie: deski, gont, kamienny komin, ciepłe okno, uchylone drzwi, drwalnia, beczki,
  skrzynie, osełka;
- 5 latarń na słupach, głazy i piarg u stóp ścian;
- trawa, kwiaty polne, krzaki i młode drzewa (brzozy).
Środek dna to **szeroki, pusty plac** pod potwory. Bez żurawi, kołowrotów, szubienicowych ram, haków i krzyży
(stężenia rusztowań idą tylko w jedną stronę, okna bez szczebli, skrzynie bez ukośnych listew).

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **23 468 trójkątów** (limit ~30 000, każdy obiekt < 5 000), 12 obiektów
  `wyrob_<element>` + sześcian 1 stud `world_old_quarry_01__ref` w początku sceny (znacznik do ustawienia, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur). Początek obiektu
  to środek dołu.
  - `sciany` 2198 (tarasy 1 i 2: bloki lica, pasy trawy);
  - `skarpa` 2294 (taras 3 i trawiasta krawędź zbocza);
  - `dno` 370 (murawa, żwirowe dno, łaty, droga; patrz Teren);
  - `bloki` 2028 (stosy bloków, stół kamieniarski, piarg i głazy);
  - `sztolnia` 1906 (portal, tor, 2 wózki, ruda);
  - `rusztowanie` 2694 (2 rusztowania, rampa, drabiny);
  - `chata` 1674 (chata i 2 stojaki z narzędziami);
  - `latarnie` 600;
  - `trawa` 4380 (270 kęp);
  - `kwiaty` 3572 (150 kęp);
  - `drzewa` 1344 (krzaki i 8 drzew);
  - `zielen` 408 (mech na licach).
- Proponowana nazwa: `world_old_quarry_01` (Data/WorldModels, rola `"landmark"`, mapa `meadows`), site `quarry`.
- Układ w Blenderze (x, y, z) → gra (x, z, −y). Początek to dno w środku wylotu podkowy; środek podkowy leży w
  (0, 8). Obrys x −70…70, y −68…72 = **140 × 140 studów**. Wysokości: dno 0, tarasy 7 / 14 / 21, krawędź zbocza
  21.8 → 26 (na końcach podkowy schodzi do ~2.5), drzewa na krawędzi do 38. Ściany sięgają do −1.
  Lica tarasów to elipsy o środku (0, 8) i półosiach (38, 32), (46, 40) i (54, 48). Krawędź zaczyna się na (62, 56),
  a zewnętrzny obrys to (69, 63). Łuk podkowy biegnie od −25° do 205° (otwarte jest południe).
- Punkty (Blender):
  - sztolnia: lico (5.3, 39.7), przed nią (5, 35.5);
  - rusztowanie 1 (kąt 128°): ok. (−23, 33);
  - rusztowanie 2 na tarasie 1: ok. (−17, 45);
  - rampa: (34, 15) → (27, 30) na +7;
  - chata: (41, −27);
  - stół kamieniarski: (−24, −2);
  - koniec toru i wywrócony wózek: ok. (−9, 0) i (−5, −3);
  - droga wchodzi od −Y w (−1, −68) i kończy się na dnie w (2, −26).
- **Otwarte pole pod spawn** (celowo puste): dno x −20…22, y −40…25 (poza torem), do tego półki tarasów.
- Nowe kolory (do `KitColors`):
  - kamień: `kamien` #CFC8B8, `kamien2` #BDB5A4, `kamien3` #DDD7CA, `kamien_c` #A39B8B;
  - dno i droga: `zwir` #B3AC9C, `zwir2` #9E9788, `ziemia` #8C7A5E;
  - zieleń: `trawa` #6E9A48, `trawa2` #5D8C3E, `trawa3` #7DA64B, `mech` #55803E, `lisc` #4F7A3A, `brzoza` #D8D4CA;
  - kwiaty: `kwiat_z` #EAC94A, `kwiat_b` #F2EFE6, `kwiat_f` #9A78C0, `kwiat_o` #E08A3C, `kwiat_n` #6F8FD0;
  - drewno jak w Latarni na Cyplu i Porcie Mgieł: `drewno` #6E4A2E, `deski` #8A6240, `belki` #3B2A1F, `stare`
    #7E6A55, `stare2` #6A5B4B, `drzwi` #2E2017;
  - dach: `dach` #4B3A35, `dach2` #3A2D29;
  - metal i ruda: `rdza` #6E4A36, `ruda` #8A6A4A, `ruda2` #4A8A6A, `metal` #2A2A2E;
  - otwór sztolni: `czern` #0E0C0A.
- Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862 (okno chaty). Światła: PointLight #FFA857, Brightness ~1.5,
  zasięg ~14, w 11 punktach (Blender):
  - sztolnia (−0.2, 35.5, 3.9) i (9.7, 34.3, 3.9);
  - rusztowania (−21.1, 29.7, 8.9) i (−13.9, 41.8, 15.9);
  - rampa (31.8, 10.2, 3.7);
  - chata (33.7, −25.3, 4.0);
  - słupy (−8.5, −47, 4.2), (6.5, −36, 4.2), (−32, −14, 4.2), (31, 6, 4.2) i (−12, 26, 4.2).
  Do wyboru: zielone światło koboldów #8CFF7A z `Logic/MeadowsGen/Quarry.luau` (`KOBOLD_LIGHT`) w latarniach przy
  sztolni.

## Ustawienie w grze (do sprawdzenia w Studio)
- Dziś Stare Wyrobisko składa się z dwóch rzeczy:
  - teren: eliptyczny dół `Shape.quarry` w `src/shared/Data/Terrain/meadows.luau` (środek (560, −120), rx 122, rz 96,
    tarasy −1.5 / −7 / −12.5) z rampami `BASE_RAMPS` nr 2–4;
  - wystrój proceduralny z `src/shared/Logic/MeadowsGen/Quarry.luau` (`Quarry.all`).
- Expowisko to `meadows_diggings` w `src/shared/Data/Areas/meadows.luau` (`decor = "quarry"`, landmark = site
  `quarry`).
- Proponuję **at = { x = 552, z = −120 }** (wylot podkowy, czyli środek podkowy w środku dołu) i **rot = 90**. Według
  konwencji ModelFrame (Blender (0, 1) → mapa (sin rot, cos rot)) tył podkowy patrzy wtedy na wschód, a wylot z drogą
  na zachód, w stronę zjazdu od (428, −126). Model zajmie mniej więcej x 484…622, z −190…−50 i zmieści się w dawnym
  dole (x 438…682, z −216…−24).
- `replacesBuilds`:
  - `"QuarryTunnel_1"` (kotwica `tunnel_1` (620, −176) wypada na krawędzi modelu);
  - `"QuarryScaffold_1"` … `"QuarryScaffold_4"`;
  - `"QuarryRails_1"`, `"QuarryRails_2"`;
  - `"OreHeap_1"` … `"OreHeap_5"`;
  - `"KoboldLamp_1"` … `"KoboldLamp_5"`;
  - `"QuarryWinch"`.
- Zostają: `MinerShed` (site `minerShed` (462, −206) z NPC Dobromirem, poza modelem) oraz `QuarryTunnel_2` i
  `QuarryTunnel_3` (kotwice (647, −95) i (480, −84) są poza obrysem i zostają na ścianach dawnego dołu).
- Kotwicę `tunnel_1` przenieść przed sztolnię modelu: Blender (5, 35.5) → mapa ok. **(587.5, −125)**, y = dno + 1.
  Model ma jedną sztolnię; jeśli zadanie ma zostać w środku, w v02 mogę dodać dwie mniejsze, zabite deskami.
- `avoid` w `Data/Areas/meadows.luau`: dodać koło { x = 560, z = −120, r = 72 } na strefę modelu (dno zostaje pod
  spawn `meadows_diggings`: plac to pole grup, nie przeszkoda).

## Teren
- Model nie schodzi niżej niż −1 (spody ścian). Pod nim teren musi być **płaski na wysokości dna modelu** w elipsie
  ((bx)/70)² + ((by − 8)/64)² < 1 (Blender). Najprościej spłaszczyć poziomy `Shape.quarry.levels` do jednego dna, np.
  `{ e = 1.07, y = nil }, { e = 0.98, y = −7 }, { e = 0, y = −7 }`, i postawić początek modelu na −7. Wtedy:
  - plac leży 7 pod łąką;
  - tarasy wychodzą na 0 / +7 / +14 nad łąkę;
  - krawędź sięga +19 nad łąkę, czyli tworzy zbocze, w które wcięto kamieniołom.
- Za tyłem podkowy (wschód) teren powinien wznieść się do krawędzi modelu: nowy pagór w `hills`, ok.
  `{ x = 640, z = −120, rx = 70, rz = 95, rot = 0, h = 18, flat = 0.3 }` (do strojenia). Model ma własną murawę na
  krawędzi do elipsy (69, 63); teren może ją przykryć od zewnątrz.
- Rampy `BASE_RAMPS` nr 3 i 4 (do −7 i −12.5) przecinają model, więc trzeba je usunąć. Rampę nr 2 skrócić tak, żeby
  kończyła się na dnie przed wylotem (ok. 480, −122, y −7); droga modelu zaczyna się tam, w Blenderze (−1, −68).
- Obiekt `dno` (murawa, żwir, droga) można usunąć, jeśli teren pod modelem ma już żwir (temat `quarry`, kamień
  `#9E9788`). Jeśli zostaje, jego żwir leży 0.03 nad 0, a droga 0.045 nad 0.

## Kolizje / rozgrywka
- Kolizja: bloki ścian i tarasów (są podłogą półek), krawędź, portal sztolni (otwór `czern` bez kolizji, wejście
  zamknięte deskami), pomosty i deski rampy, słupy rusztowań, stosy bloków, stół, wózki, chata (ściany, dach),
  stojaki, słupy latarń, większe głazy, pnie drzew.
- Bez kolizji: trawa, kwiaty, mech, korony drzew, krzaki, łaty na dnie, podkłady i szyny, ruda, drobny piarg.
- Drabiny w siatce nie dają się wspinać. Żeby gracz mógł po nich wejść, trzeba dodać niewidoczne `TrussPart` w 5
  miejscach (z `ladders()` i `scaffold()` w `build.py`). Na tarasy da się też wejść bez drabin: rampą na pierwszy
  taras i końcami podkowy, gdzie półki schodzą do dna.
- Wysokość tarasu (7) jest za duża do skoku, więc pomiędzy tarasami chodzi się rampą, drabinami albo końcami
  podkowy.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Stare Wyrobisko v01 (Blender, 23 468 trójkątów, 12 obiektów, obrys 140 × 140 st.), montaż
  `art/zespol/swiat/stare-wyrobisko/v01_montaz.png`.
