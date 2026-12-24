# Wpisy do plików wspólnych: swiat.cmentarzysko-mamutow v01

## v02 (2026-12-24, po przeglądzie „z oczu gracza”: 64/100)
Ten sam środek, obrót, skala w grze (2,0), brama, przerwy w wale (S, NE, W), miejsca NPC i kręgi obozów.
- **Wielka czaszka wyrzeźbiona** (pole SDF z `../rzezba.py`, jedna bryła zamiast sklejonych klocków): łuki brwiowe, głębokie
  oczodoły, jama nosowa, pęknięcia, kły z jednej krzywej, prążkowane i zwężane; na sklepieniu śnieg, pod łukami sople.
  Czaszki szkieletów, miednice i małe czaszki z tej samej rzeźby.
- **Śnieg i lód na kościach**: czapy na kręgach, żebrach, kłach i miednicach, sople pod nimi (obiekt `mamuty_snieg`).
- **Miejsce pracy łowców**: palące się ognisko z kręgiem kamieni, siedziska z kości, kieł na koźle do piłowania (38, −15), rama ze
  skórą, ława z narzędziami i latarnią, stos pociętych kłów, sanie.
- Zniknęła czarna plama w przerwie wału (dwie płaszczyzny w jednym miejscu).
- Przesunięte: mała czaszka z (−4, −42) na (−14, −38), żeby nie leżała na drodze; usunięty trójnóg z dzwonkami z (14, 6)
  i (35, −25) (środek placu wolny);
  odłamki lodu przy (13.5, 19) usunięte, żeby krąg elity (25, 17) został wolny.
- Nowe materiały: `rysa` #6F6350 (SmoothPlastic, pęknięcia, bez cienia), `zar` #FF7A30 (Neon). Nowe światła: ognisko
  (19.5, −26.2, 2.6) zasięg 20, latarnia ławy (37, −24.3, 2.8) zasięg 12.
- Kolizje: bez trójnogów; ława, kozioł i rama z grup `mamuty_oboz`. `mamuty_snieg` bez kolizji.
- 30 511 trójkąty, 13 obiektów, największy `mamuty_czaszka` 4 256. `v02.glb`, `v02_1..4.png`, `v02_montaz.png`.

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: v1 22–32 „bardzo małe”, duże = 100). Plik **nie** jest jeszcze w `do_importu/` (czeka na ocenę).

## Co to jest
Punkt orientacyjny i expowisko tundry Lodowych Szczytów (`frostpeak_tundra`, 82–89): rozległa śnieżna niecka, do
której dawne olbrzymie mamuty przychodziły umierać. Czysta, stara, wybielona kość: bez krwi, bez mięsa.
- **Kolosalna czaszka** pośrodku (kopuła ok. 20 st., czubki kłów 24 st.): wysoka kopuła, ciemny otwór nosowy, oczodoły pod ciężkim łukiem
  brwiowym, łuk jarzmowy, pęknięcie na kopule, z tyłu grzebień potyliczny i otwór; zasypana śniegiem i lodem do linii
  szczęki. Dwa wielkie kły zakręcają do przodu i w górę w **łuk, pod którym się przechodzi** (ok. 36 st. rozpiętości,
  w świetle ok. 20 st. wysokości; czubki kłów się nie stykają ani nie krzyżują). Obok leży żuchwa w kształcie U.
- **Trzy szkielety**: A (zachód) leży na brzuchu, klatka żeber to **tunel 11 × 8 st.**, w który wchodzi się przez
  wyrwy po brakujących żebrach (po 2 z każdej strony); B (wschód) zawalony, połamane żebra sterczą ze śniegu, czaszka
  odtoczona na bok z jednym złamanym kłem; C (północny wschód) zapadnięty w polu lodu. Wszystkie z kręgami, wyrostkami,
  miednicą, łopatkami, rozrzuconymi nogami i śniegiem na grzbiecie.
- **Brama z kłów** na wjeździe drogi (południe): dwa ogromne kły wbite w śnieg (wys. 18 st.), oplot liny i pas ochry,
  kopce kamieni, kościane dzwonki na sznurach; u stóp dwie latarnie na kościanych słupkach (ciepłe światło).
- **Ślady łowców kłów** (płd.-wsch.): szałas z żeber pod zamarzniętymi skórami (w nim futra, tobół i wciąż płonąca
  latarnia), porzucone sanie z ładunkiem kłów, złamane włócznie (wbite i leżące, żadne się nie krzyżują), zimne
  palenisko w kręgu kamieni, kozioł z trzech kości nóg z **kościanym dzwonkiem wietrznym** (obręcz z kości, sznury
  z zębami i krążkami kręgów), stos pociętych kłów.
- **Totemy wymyślonego wzoru** (5 szt.): kopiec kamieni, słup z kręgów przedzielonych pasami ochry i liny, na szczycie
  mała czaszka cielęcia z zakręconymi kłami, pod żuchwą sznury z zębami. Jeden słup, bez poprzeczek.
- Odłamki lodu (12 skupisk, część z delikatnym błękitnym blaskiem), wysoka lodowa iglica na północnym brzegu (sylwetka),
  zamarznięte oczko wody z pęknięciami (NW), zaspy, zamarznięte głazy ze śniegowymi czapami, 22 ośnieżone sosny na
  obrzeżu, luźne kości (samotne kły, kości nóg, kręgi, 3 małe czaszki).
- **Wał niecki**: pierścień nawianego śniegu (wys. 1.5–8 st.) z trzema przerwami: S (droga, ok. 30 st. szer.),
  NE (wyjście w stronę Zamarzniętej Twierdzy), W (wąska).

## Kit / import
- Plik `art/zespol/swiat/cmentarzysko-mamutow/v01.glb` (Y w górę, 1 j. = 1 stud), **29 724 trójkąty** (limit ~30 000),
  12 obiektów `mamuty_<element>` + sześcian 1 stud `world_mammoth_graveyard_01__ref` w początku sceny (znacznik, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu =
  środek dołu, każdy < 5 000 trójkątów:
  `totemy` 4410, `szkielet_c` 3352, `zaspy` 3120 (wał niecki, zaspy, oczko lodu), `szkielet_a` 3064, `kosci` 2482,
  `sosny` 2464, `oboz` 2366, `szkielet_b` 2316, `czaszka` 1886 (+ żuchwa, zaspy i lód u podstawy), `lod` 1832,
  `brama` 1550, `skaly` 882.
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py --ver v01` → GLB + 4 rendery, `--no-render` tylko GLB,
  `--pct 50 --samples 12` szybki podgląd; Cycles, 1 wątek, 24 próbki). Montaż `python3 montage.py v01` →
  `v01_montaz.png` (1280 × 1080: 3/4 z góry, od zachodu, z oczu gracza). `v01_4.png` = widok z góry (obrys).
- Proponowana nazwa: `world_mammoth_graveyard_01` (Data/WorldModels).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek niecki na poziomie terenu. Obrys x −67.5…72.8,
  y −61.5…61.6 (gra: z −61.6…61.5) = **140 × 123 studów**, wys. 24.2 (czubki kłów czaszki), nic nie schodzi niżej niż −2
  (wkopane końce kości i kłów).
- Strefy: czaszka (0, 22), łuk kłów y −8…−18; szkielet A (−33, −6), oś N–S, tunel x −39…−27; szkielet B (38, 6);
  szkielet C w lodzie (24, 36); oczko lodu (−28, 32); brama z kłów (0, −50), latarnie (±14, −52); obóz łowców
  (24, −27): szałas (28, −30), ognisko (19.5, −25), sanie (12, −33), dzwonek (35, −25); totemy (−20, −48), (21, −46),
  (−50, 30), (52, 32), (−16, 6); drugi dzwonek (14, 6); lodowa iglica (0, 55).
- **Otwarte pola pod spawn** (celowo puste, płaski śnieg): wjazd i środek-południe x −15…12, y −42…−20; zachód
  x −52…−42, y −30…20 (poza szkieletem A); północ x −20…15, y 36…46; wschód x 44…52, y −30…−10; centrum przy żuchwie
  i oczku x −20…−5, y 12…26 — paczki potworów krążą między kośćmi.

## Co zastępuje w grze
- `src/shared/Logic/FrostpeakGen/Tundra.luau` → `graveyard()`: `Kit.build(ctx, "mammothGraveyard", ...)`
  (5× `Props.mammothSkeleton`) **i** `Kit.build(ctx, "TuskArch", ...)` (łuk z kłów nad drogą w (285, −470)) — model ma
  własną bramę z kłów, więc łuk proceduralny trzeba usunąć albo zostawić tylko jako drogowskaz.
- Miejsce: `SITES.mammothGraveyard = { x = 236, z = -500, rot = 90 }` w `src/shared/Data/Areas/frostpeak.luau`
  (landmark obszaru `frostpeak_tundra`), wypłaszczenie `site("mammothGraveyard", 30, 20)` w
  `src/shared/Data/Terrain/frostpeak.luau` — **trzeba powiększyć do ok. r 70 / blend 20**, bo model ma 140 × 123
  (stare 30 × 20), oraz `Env.clear(env, s.x, s.z, 34)` → ok. 72; `Kit.rect(ctx, "building", ..., 30, 20, 0)` w
  `FrostpeakGen/init.luau` analogicznie.
- `src/server/World/Layouts/frostpeak.luau` nie buduje cmentarzyska sam (tylko strefy i respawny przez RegionLayout);
  strefa `zone.frostpeak.slopes` (−480…0, −330…) nie obejmuje tego miejsca, nic do zmiany.
- Sąsiedzi: Gunnar (`bonecarver`, (262, −488), patrzy na drogę) stoi przy wschodnim brzegu — po obrocie modelu
  wypada przy wale/bramie, sprawdzić, czy nie stoi w zaspie; legowisko `frostpeak_tuskcamp` (242, −598, r 22) leży
  ok. 100 st. na południe, poza obrysem (pasuje fabularnie: łowcy kłów).
- **Obrót**: wjazd modelu jest od −Y Blendera (= +Z gry). Droga tundry (`{ 260, -40, 300, -720 }`) biegnie z północy
  na południe ok. 45–60 st. na wschód od miejsca. Żeby brama patrzyła na drogę, obrócić model tak, by jego +Z
  (wjazd) wskazywał na wschód (rot ok. 90° jak w `SITES`, sprawdzić znak w Studio), albo przesunąć środek o ok.
  20 st. na zachód, żeby wał nie wchodził na drogę.

## Materiały → Roblox
- Śnieg/lód: `snieg` #E4EAF2, `snieg2` #D2DCE8, `snieg3` #BCC8D8 (Snow lub SmoothPlastic), `lod` #A8D2E6,
  `lod2` #6EA4C6, `lod3` #4A7EA6 (Ice / Glass, chrop. 0.18), `lod_tafla` #8EB8D0 (Ice, chrop. 0.06),
  `lod_blask` #9FE4FF (Neon słaby albo Ice + słaby PointLight #9FE4FF, zasięg 8).
- Kość: `kosc` #D8C8A4, `kosc2` #BEAC88, `kosc3` #A89878 (SmoothPlastic / Limestone), kły `kiel` #E6D4AC,
  `kiel2` #B89C70 (SmoothPlastic, chrop. 0.55), `oczodol` #262A33 (otwory).
- Skała i drzewa (styl C): `skala` #5C6168, `skala2` #4E545B, `skala3` #6E737A (Slate), `sosna` #24442F,
  `sosna2` #203C2A, `sosna3` #2B4C35, `kora` #4A3A2E (Wood).
- Łowcy: `skora` #8A6A4C, `skora2` #6E5440, `futro` #9A8A74, `futro2` #5E4E40 (Fabric), `drewno` #5E4A38,
  `belki` #3B2A1F (Wood), `lina` #A8946C, `ochra` #9A5A36, `krzemien` #3E4048, `wegiel` #221F1E, `popiol` #8A8784,
  `metal` #3A3836 (Metal).
- Neon: `ogien` #FFB35C (szybki latarni). **Światła** (PointLight #FFB35C, zasięg ~12, jasność jak latarnie stylu C
  x1.4): brama (−14, −52, 4.1) i (14, −52, 4.1), szałas (25.9, −33.7, 1.4) — współrzędne Blendera.

## Kolizje / rozgrywka
- Proste pudełka/walce kolizji: kopuła czaszki (walec r ≈ 10, wys. 18), kły czaszki i bramy (po 3–4 skośne
  pudełka wzdłuż łuku; pod łukiem musi zostać przejście), kręgosłupy i żebra szkieletów (żebra jako cienkie skośne
  pudełka; **wnętrze klatki A ma zostać puste**, wejścia przez wyrwy po żebrach), miednice, szałas (słupy + dach),
  sanie, totemy (walec r 1.6), kozły z dzwonkami (3 nogi), latarnie, głazy, pnie sosen (walec r ≈ 0.6).
- Bez kolizji (CanCollide false): sznury, dzwonki, zęby, odłamki kości, drobne kręgi, śnieg na kościach, skóry
  dachu od spodu, odłamki lodu poniżej 3 st., oczko lodu (to płaszczyzna na 0.08).
- **Wał niecki** (`mamuty_zaspy`) to powierzchnia jak teren: kolizja z siatki (PreciseConvexDecomposition) albo lepiej
  odtworzyć wał terenem Snow według obrysu i zostawić siatkę bez kolizji. Wysokości: korona 1.5–8 st., przerwy S/NE/W.
- Teren pod modelem płaski na 0 (nic nie wymaga otworu w terenie).
- Bez krwi i mięsa (czysta stara kość). Brak krzyży: kły bramy i czaszki się nie stykają ani nie krzyżują, włócznie
  stoją osobno, totemy i dzwonki bez poprzeczek (kozioł na trzech nogach, obręcz), sanie i szałas mają tylko ramy
  „Π”; żadnych pentagramów ani szubienic.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Cmentarzysko Mamutów v01 (Blender, 29 724 trójkąty, 12 obiektów, obrys 140 × 123 st.), montaż
  `art/zespol/swiat/cmentarzysko-mamutow/v01_montaz.png`.
