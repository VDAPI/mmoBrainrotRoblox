# Wpisy do plików wspólnych: swiat.turnie-wywern v02

**v02 (2026-12-24, po ocenie krytyka 73).** Pliki v01 zostają. Obowiązuje ta część; opis v01 niżej jest historią
(układ, gniazda na turniach i zachowanie wywern bez zmian).

- Plik `v02.glb`, znacznik i nazwa modelu te same (`world_wyvern_crags_01`), **31 203 trójkąty**, 37 obiektów (każdy < 5 tys.).
- **Rampa:** zamiast gładkiej deski z grzybkami na brzegach: grobla z popękanych sześciokątnych kolumn bazaltu, stopnie po
  ok. 0,6 studa, każda kolumna stoi w gruncie. Punkty i szerokość drogi jak w v01, wejście na płaskowyż otwarte.
- **Jaja:** gładkie, zielonoszare, w ciemne cętki (dawne płytki wyglądały jak czaszki), w gniazdach plecionych z gałęzi,
  z wyściółką i skorupami.
- **Miejsce Elity** (−4, −40.8), r 18.4 wolne: na skraju dwa osmalone szkielety z rogatymi czaszkami, spalony popiół,
  bruzdy po szponach, pęknięcia z żarem, niskie pieńki bazaltu.
- **Poprawki po drugiej ocenie (80):** okrągła tarcza na rampie leży oparta o kolumnę, zielona tarcza leży płasko, niebieska
  stoi na czubku oparta o kamień; za kręgiem Elity grupa 4 połamanych kolumn (10.9, −59.6) wys. 5–9 z wielkim zrzuconym
  rogiem; zachodni szkielet i czaszka przesunięte do (−15, −63.6) i (−2.9, −64); szczeliny lawy kończą się ostrzem.
- **Płaskowyż i turnie:** ściany z ciasno stojących kolumn różnej wysokości, z tyłu też.
- Przesunięte: komin_1 (12.5, −26.6), komin_2 (47.5, −45.4), kufer, latarnia i szkielety zeszły z placów; miecz w obozie
  leży (stojący czytał się jak krzyż).
- Kolory nowe: spalone #594F48, spalone2 #443C38 (spalony popiół), rysa #1B1819 (pęknięcia), slomka2 #8C7550;
  zmienione: jajo #8F8F72, jajo_l #3B2C24, jajo_w #1C2422.
- Kolizja liczona z siatki (`tools/kit/world_models.py`): kliny na rampie, zagłębienia przy rampie wypełnione, szkielety bez
  kolizji poza dwiema czaszkami, gładki plac bez podkładek z v01 (`pads = {}`).
- Wspólne narzędzia kształtów obu modeli (jaja, gniazda, żebra, czaszki, szpony, pęknięcia): `swiat/skalnik.py`.
- Zdanie na kartę: „Rampa to teraz schody z popękanych bazaltowych kolumn, w plecionych gniazdach leżą cętkowane jaja,
  a miejsce Elity otaczają osmalone szkielety i ślady szponów.”
- docs: 2026-12-24 swiat: Turnie Wywern v02 (31 203 trójkąty), montaż `turnie-wywern/v02_montaz.png`.

---

## Historia: wpisy do plików wspólnych: swiat.turnie-wywern v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, tools/kit, Data/KitColors.luau)
- Model `world_wyvern_crags_01` (propozycja), plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 794 trójkątów**, 37 obiektów
  `wywerny_<element>` (każdy z własnymi slotami materiałów, początek obiektu = środek podstawy) + znacznik
  `world_wyvern_crags_01__ref` (sześcian 1 stud w początku sceny, dla Import 3D / sort_imports).
- Elementy: `plaskowyz`, `rampa`, `oboz` (spalony obóz poszukiwaczy), `turnia_1`…`turnia_13`, `polka_1`…`polka_3`,
  11 gniazd (`gniazdo_legowe`, `gniazdo_turnia_1/2/3/4/5/6/7/10`, `gniazdo_polka_1/3`), `komin_1`…`komin_5` (kominy
  dymne), `kosci` (szkielet ofiary, stosy kości), `rekwizyty` (łuski, zaspy popiołu, długie szczeliny lawy na placu).
- Początek = środek placu u podnóża na poziomie gruntu. Stopa ścieżki i droga dojścia od −Y Blendera = **−Z gry**.
- Obrys całości: x −69.6…70.3, y(Blender) −56.2…71.7 (ok. **140×128 studów** razem z pęknięciami lawy wybiegającymi
  w popiół; same turnie i płaskowyż ok. 130×120), wys. 53.9 (gniazdo na najwyższej turni; sama turnia 50).
- Kolory (nowe do `KitColors`): bazalt #3A373F, bazalt2 #49454F, bazalt3 #2D2B32, bazalt_r #553A32 (rdzawy bazalt przy
  lawie), zuzel #1A1716 (żużel wokół szczelin) — Basalt/Slate; popiol #8E8780, popiol2 #6E6862, sciezka #7C736A
  (popiół, szczyt płaskowyżu, ścieżka), siarka #A89448; galaz #3A2E26, galaz2 #56443A, galaz3 #1E1916 (zwęglone
  gałęzie), slomka #6E5A40; kosc #D6C8AA, kosc2 #B0A184, rog #4A3E34, oczodol #16110E; jajo #BCA27A + jajo_l #6E4C36
  (łuski na jajach), jajo_w #2A1A16 (wnętrze rozbitego jaja), luska #4C4A3E (zrzucone łuski); obóz: plotno #A8987A,
  plotno_s #3C3430 (spalone płótno), drewno #5A4030, wegiel #1A1614, metal #3A3A40, stal #A0A4AC, skora #7A5636,
  koc #5A6A4A, tarcze tarcza_n #2E4A7A / tarcza_z #3E6A3A / tarcza_b #D6CDB6 / tarcza_r #8A3A28, zloto #C09040.
- Neon (osobne materiały): `lawa` #FF5A14 (szczeliny u stóp turni, pęknięcia w popiele, gardła kominów), `zar`
  #FF8A2A (żar na końcach patyków w gniazdach, żarzące się pęknięcia na 2 jajach).
- Bez krwi: łuski są szarobrązowe, tarcze porzucone/osmalone, kości czyste.

## Układ (Blender x, y, z; gra = (x, z, −y)) dla teren-kompozytora i spawnów
- **Plac u podnóża (A):** otwarty popiół x −20…36, y −56…−22 (tylko łuski, 2 kominy na skraju i 3 szczeliny lawy
  płasko w gruncie) — główny plac walki z wywernami nurkującymi z turni 6, 7, 11, 12 i z płaskowyżu.
- **Ścieżka (B), punkty rampy:** stopa (40, −25, 0) → (18, −18.5, 3.8) → (−6, −16, 7.4) → (−25, −12, 10.4) →
  (−33, −2, 12.8) → (−33, 9, 15.2) → wejście na płaskowyż (−23, 14, 16); szer. 6.6, spadek max ok. 1:4.5, okrągłe
  podesty na zakrętach; od zewnątrz kolumny bazaltu, krawężnik z niskich słupków, 3 wypalone pochodnie.
- **Płaskowyż (C):** środek (0, 16), góra superelipsa 44×34 na z = 16 (popiół), wolny środek ok. x −14…10, y 0…14.
  Gniazdo lęgowe (D) (−4, 22) r 8 (5 jaj: 3 całe, 1 pęka z żarem, 1 wyklute); turnia 10 z gniazdem (15, 27),
  szczyt 33.6; komin dymny (−13, 28).
- **Obóz (E):** (−30, −33): zawalony namiot (−32, −29), spalony szkielet namiotu (−23.5, −26.5), ognisko (−26.5, −34.5),
  kufer z monetami (−19.5, −37), miecz w popiele (−23, −36.5), 5 tarcz, 2 posłania, plecak, hełm, latarnia na krzywym
  słupie, ślady pazurów. Miejsce na zadanie (zaginieni poszukiwacze).
- **Punkty startu nurkowania (gniazda, środek dna gniazda):**
  turnia 1 (2, 49.5, 49.4) r 6 — najwyższa; turnia 3 (39, 41.5, 43.4) r 5.4; turnia 2 (−36, 42, 39.4) r 5.2;
  turnia 5 (52.5, 8, 35.4) r 4.8; turnia 10 (15, 27, 33) r 4; turnia 4 (−52.5, 2, 31.4) r 4.4;
  turnia 7 (52, −37, 29.4) r 4.4; turnia 6 (−50, −37, 25.4) r 3.6; półka 1 (33, 36.5, 24.3) r 3.2;
  półka 3 (48.1, 3.9, 19.3) r 3; gniazdo lęgowe na płaskowyżu (−4, 22, 16) r 8 (matka / elita).
  Turnie bez gniazd (tło, przysiady): 8 (−19, 55.5) 30, 9 (23, 58) 34, 11 (−61, −18) 14, 12 (63, −18) 16, 13 (−46, 22) 20.

## Światła (Blender (x, y, z), PointLight pomarańczowy #FF6A1A)
- U stóp turni, przy szczelinach (zasięg 10–12, jasność ~1): 24 punkty — pełna lista w `stats.txt` (wiersze `light`).
  W grze wystarczy po 1 na turnię (13) przy jej największej szczelinie.
- Kominy dymne (zasięg 8, + `Smoke`/ParticleEmitter szary, unosi się 8–12 st.): (−8, −32, 2.2), (26, −38, 1.8),
  (−44, −4, 2.4), (−13, 28, 17.8), (46, 24, 2.0).
- Jaja z żarzącym się pęknięciem (słabe, zasięg 5): (−4.4, 26.2, 19.4), (40.5, 42.5, 45.9).
- Plac: (−6, −38, 1) zasięg 14 (szczeliny na placu).

## Kolizje
- Płaskowyż: wypukła bryła (superelipsa 54×44 u dołu → 44×34 u góry, wys. 16) — Hull albo kilka pudełek; kolumny
  wokół krawędzi pudełka/Hull (pierwszy rząd sięga do z 16–17, przy wejściu ścieżki ≤ 15.8).
- Ścieżka: ciąg pochylonych pudełek 6.6 szer. po punktach wyżej + podesty walce r 3.5.
- Turnie: Hull wg obiektu `wywerny_turnia_*` (albo walec r jak w układzie); półki pudełka; gniazda: walec r jak wyżej,
  wys. ok. r × 0.35 (gracz może wejść do gniazda lęgowego). Łuski, szczeliny lawy, żar, płótno, monety — bez kolizji.
- Szczeliny lawy i plamy żaru są płaskie (≤ 0.2 st.) — bez obrażeń w v01 (do decyzji balansisty).

## Zachowanie (programista / balansista)
- Wywerny 4–8 w grupie siedzą na gniazdach turni, krążą nad płaskowyżem, nurkują na gracza na placu A i płaskowyżu C,
  wracają na najbliższe gniazdo; matka/elita przy gnieździe lęgowym D. Bazyliszki (`kinds` w ashen.luau) na placu A.

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R10: Turnie Wywern v01 (Blender, 29 794 trójkątów, ok. 140×128 studów, turnie do 50),
  montaż `zespol/swiat/R10/turnie-wywern/v01_montaz.png`.
