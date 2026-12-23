# Wpisy do plików wspólnych: swiat.stara-sztolnia v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. **v02 wymaga powiększonej hali**
(promień 24 → 42, wysokość 24 → 42). v01 (`build.py`, `v01*`) pasuje tylko do dzisiejszej, małej hali i zostaje w folderze
do porównania.

## Co to jest
Hala kołowrotu w połowie Starej Sztolni, skrótu z Szepczących Łąk na Spalone Pustkowia (od poziomu 45). To **wnętrze**:
zestaw, który ubiera halę wykutą w skale przez generator. Nie ma własnej skały ani dachu. Na renderach skałę udaje prosta
skorupa, której **nie ma w GLB** (tak samo tunele, ludzie i snop światła).

Hala jest rozłożona od nowa, a nie przeskalowana: ławka, chata, wózki, kruszarka i latarnie mają ludzki rozmiar jak w v01,
a całe dodatkowe miejsce dostały rzeczy wielkie.

- **Zachód: koło wyciągowe o średnicy 50 studów** (było 30), 17 studów poniżej podłogi, w szybie 20 × 58 z żarem na dnie i
  w szczelinach ścian. Wokół szybu płot z latarniami, jedno przęsło wyrwane. Przez koło idzie wielki łańcuch i schodzi w żar.
- **Wieża windy** na północnym końcu szybu: cztery słupy z daszkiem i dwoma kołami linowymi, od żaru aż ponad pomost.
  Klatka windy utknęła w połowie, przekrzywiona, z zapaloną latarnią. Łańcuchy idą do niej z bębna na osi koła.
- **Tory na trzech poziomach:**
  1. *Pochylnia* zaczyna się na podłodze przy wejściu z Łąk, okrąża halę wzdłuż wschodniej ściany, przechodzi nad wyjściem na
     Pustkowia i kończy się na **wysokim pomoście (+28) nad szybem**. Da się po niej przejść całą drogę na piechotę. Po
     drodze, na +11.3, odchodzi krótka bocznica nad kruszarkę.
  2. *Galeria i most (+22)*: z galerii na wschodniej ścianie most biegnie przez halę i urywa się nad drogą. Przerwa ma
     12.6 studa (w v01: 7). Skład z rudą wisi z jego końca: jeden wózek stoi, drugi przechyla się przez krawędź, trzeci
     wisi pod nim na łańcuchu.
  3. *Pomost (+28)*: litera U wokół wieży windy, z widokiem na całe koło, z torem i wózkiem.
- **Kryształowa ściana** na północnym wschodzie, drugi punkt przyciągający wzrok: od podłogi pod strop, odłamki do 15.5 studa,
  niebieskie z miedzianymi. Oprócz niej dziesięć większych skupisk wokół hali, też za kołem.
- **Zawał** w południowo-zachodnim rogu: głazy zablokowały koło od południa, z komina w stropie pada cienki, słaby snop
  światła na ławkę z hełmami i płytę z kreskami. Snop stoi za kołem i go nie zasłania ani nie rozjaśnia.
- **Dwie strony:** od Łąk wilgoć (woda ciekąca po ścianie do kałuży, korzenie, mech, paprocie, grzyby), od Pustkowi sucho i
  gorąco (ruda skała z żarem w pęknięciach, popękane płyty, popiół).
- Z v01 zostały: chata sztygara na palach nad pochylnią, kruszarka, wykolejony skład, sześć hełmów i siedem kilofów,
  zabity deskami chodnik z tablicą w wymyślonych znakach. Bez ciał i bez kości.

Rendery: `v02_1` cała hala od strony Łąk, `v02_2` przekrój (zdjęty strop i bliższe ściany), `v02_3` od strony Pustkowi,
`v02_4` z oczu gracza w tunelu od Łąk, `v02_5` kryształowa ściana i wiszący skład. W montażu są 1, 5 i 3.

## Zmiana hali: src/shared/Data/Terrain/Tunnels.luau (tunel `stara_sztolnia`)
```lua
halls = { { at = 9, r = 42, h = 42 } },           -- było r = 24, h = 24
floor = { 16, 15, 13, 13, 13, 12, 12 },           -- było { 16, 15, 14, 13, 13, 12, 12 }
traps = {
	{ s = 88, side = 0, r = 7, kind = "rockfall" },  -- było s = 100
	{ s = 202, side = 0, r = 7, kind = "rockfall" }, -- było s = 190
	{ s = 280, side = 0, r = 7, kind = "rockfall" },
},
```
- **Konieczna jest tylko linia `halls`.** Pozostałe dwie poprawiają skutki: większa hala leży na s 103.8–187.8 (było
  121.5–169.8), więc
  - pułapki na s 100 i 190 weszłyby kołem rażenia 3–5 studów do hali; po przesunięciu są 7–9 studów przed jej ścianą;
  - podłoga tunelu na nowej krawędzi hali ma 13.8, a hala 13.0, czyli próg 0.8 studa. Z `floor` = 13 w punkcie 8 progu nie
    ma, a spadek od wejścia zostaje łagodny (2 studa na 51).
- Podłoga hali (y 13), oba wyloty tuneli i linia drogi są bez zmian.
- **Skały wystarcza** (zmierzone kodem gry: `MeadowsTerrain.height` i `RegionTerrain` w Lune):

| Co | Wartość |
|---|---|
| strop hali | y = 55 |
| wykładzina skalna nad stropem (`ROOF` 9) | do y = 64 |
| najniższy teren góry w promieniu 49 (hala + 7 wykładziny) | y = 71.7, czyli 16.7 studa skały nad stropem |
| najbliższe miejsce, gdzie teren schodzi poniżej y = 64 | 80 studów od środka (ściana hali: 42) |
| najbliższy boczny chodnik (s 205) | 55.6 studa od środka, czyli 13.6 studa skały między nim a halą |

- 42 / 42 to największy rozmiar z zamówienia i mieści się z zapasem.
- Sprawdzone na roboczej kopii, z trzema zmianami naraz i z samą linią `halls`: testy `tunnelway`, `passterrain` i
  `lakidookola` **45 / 45**. Na kopii z trzema zmianami także `areaspawns`, `questspawns`,
  `cavelight` i `worldmodels`: 78 / 78. Pełnego
  zestawu testów nie dokończyłem (przekroczył limit czasu). Zmian nie ma w tej gałęzi. Nie widziałem hali w Studio.

## Hala w układzie modelu
| Co | Wartość |
|---|---|
| środek | świat (2478, −1010) = Łąki lokalnie (870, −1010) = Pustkowia lokalnie (778, 1090) |
| podłoga / promień / wysokość | y = 13 / 42 / 42, walec |
| tunel | szer. 20, wys. 18 |
| wejście od Łąk | Blender (−5.0, −41.7) |
| wyjście na Pustkowia | Blender (−2.8, 41.9) |

## Kit / import
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), **29 756 trójkątów** (limit ~30 000, każdy obiekt < 5 000), 20 obiektów
  `sztolnia_<element>` + sześcian 1 stud `world_old_adit_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt
  ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `kolo` 3196 (koło, oś, bęben, łożysko, wielki łańcuch);
  - `szyb` 1972 (obudowa szybu, żar, płot);
  - `winda` 1576 (wieża, klatka, koła linowe, łańcuchy);
  - `pochylnia` 2484, `bocznica` 200, `most` 1304, `galeria` 826, `pomost` 1424, `tory` 564 (tory na podłodze, zwrotnica);
  - `wozki` 2220 (skład na moście, wykolejone wózki, ruda);
  - `kruszarka` 1224, `chata` 1332;
  - `stemple` 2370 (portale, wielkie słupy, belki stropu, latarnie);
  - `krysztaly` 1474 (kryształowa ściana), `zyly` 1438 (skupiska wokół hali);
  - `slady` 2228 (ławka, kreski, zabity chodnik, zapasy), `zawal` 472 (głazy, komin);
  - `laki` 2266, `popioly` 864, `glazy` 322 (kamienie u stóp ścian).
- Generator: `build_v02.py`, montaż: `montage_v02.py`.
- Proponowana nazwa: `world_old_adit_01` (Data/WorldModels, rola `"landmark"`, mapa `meadows`).
- Obrys: x −45.0…43.8, y −44.2…44.7, z −22.6…42.8. Wszystko, co wychodzi poza r 42, to skały, kryształy, mech i końce belek
  celowo wpuszczone w ścianę.
- Punkty (Blender):
  - oś koła (−27, 0, 8), promień 25, wierzch 33;
  - szyb, wielokąt: (−37, −17), (−31, −28), (−20, −28), (−16.5, −22), (−16.5, 30), (−26, 30), (−31, 27), (−37, 17), dno −22;
  - wieża windy (−20, 25), 5.8 × 7, wierzch 39; klatka stoi na +13;
  - pochylnia: promień 34, od −66° (13.8, −31.1) do 112° (−12.7, 31.5); +14.5 przy 36°, dalej do +28; szerokość 5.6;
  - most: y = 20, +22, od x 33.2 do 5.2, przerwa do x −7.4, kikut do x −15.9;
  - pomost +28: x −31…−9.6, y 20…33.6 (bez otworu na wieżę);
  - chata: kąt −32°, promień 33.8, podłoga +14; kruszarka: kąt 38°, promień 28.6;
  - kryształowa ściana: kąty 45–78°, przednie kryształy przy (15.6, 26.0); zabity chodnik (−19.7, 35.5);
  - ławka z hełmami (−15.2, −35.8…−26.3); płyta z kreskami (−19, −34.8); komin zawału (−21.5, −33).
- **Otwarta podłoga pod walkę:** koło o środku (4, −1) i promieniu 16.8, płaskie. Leżą na nim tylko szyny i podkłady. Do tego wolny pas drogi od wejścia do wyjścia.

## Kolory i światła
- Paleta jak w v01. Nowe są `krysztal_m` i `potok`, a `krysztal` i `krysztal2` są głębsze (do `KitColors`):
  - drewno: `belki` #4E3727, `drewno` #6E4A2E, `deski` #8A6240, `stare` #75604A, `lata` #A98052, `drzazga` #C09A68;
  - żelazo: `metal` #33343A, `rdza` #74452F, `szyna` #5C5E66, `lancuch` #43444C, `lina` #86704E;
  - skała: `skala` #565C68, `skala2` #474C58, `skala_c` #6A4C40, `skala_c2` #553B33, `szyb` #2C2A30, `kamien` #8E8C88,
    `kamien2` #74726F, `czern` #0C0B0E;
  - ruda: `miedz` #D27A3E, `miedz2` #4E9C84, `ruda` #4A4240;
  - wilgoć: `mech` #55803E, `mech2` #416A34, `paproc` #5F9A48, `paproc2` #477C3C, `korzen` #5A4636, `woda` #1E3440, `potok`
    #4F8494 (ciek na ścianie, najlepiej `Glass`), `grzyb` #C8D8C0;
  - reszta: `kreda` #D8D4C8, `znak` #B8482E, `helm` #8C7A5A, `helm2` #6C7078, `skora` #5E4230, `dach` #4B3A35, `dach2`
    #3A2D29, `worek` #A8966E, `beczka` #6E5A44, `obrecz` #3A3634, `popiol` #7C7470.
- Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862, `zar` #FF6A1E i `zar2` #B43C12 (żar), `swit` #BFD6F2 (otwór w stropie).
  Kryształy: `krysztal` #1F78E8 jako słaby Neon, `krysztal2` #1E44A8 i `krysztal_m` #D8662A (miedziany) lepiej jako `Glass`:
  przy pełnym Neonie ścianki zlewają się w plamę.
- Światła (Blender). Roblox nie potrzebuje wszystkich naraz, najważniejsze są pogrubione:
  - **żar w szybie** #FF5C1A: (−21, ±17 i 0, −3) zasięg 24 i (−26.5, ±17 i 0, −14) zasięg 28. Podświetla koło od dołu;
  - **portale** #FFA857, zasięg 20: (5.2, −38.7, 9.1), (−14.2, −36.4, 9.1), (−12.2, 37.1, 9.1), (7.2, 38.4, 9.1);
  - **kryształowa ściana** #4D8CFF, zasięg 24, Brightness 1: (19.3, 17.4, 9), (6.3, 25.2, 8), (13, 22.5, 20);
  - latarnie na płocie szybu, zasięg 14: (−16, −22, 4.8), (−16, −6.8, 4.8), (−16, 17.6, 4.8); klatka windy (−19.7, 23.9, 17.5);
  - pomost, zasięg 18: (−30.7, 20.3, 32.4), (−9.9, 21.9, 32.4); most: (11.5, 17.1, 26.1), (26.5, 17.1, 26.1), (−13, 17.1, 26.1);
  - pochylnia: (28.8, −11.7, 10.6), (30.5, 5.9, 15.1), (22.4, 21.6, 20), (7, 30.3, 25.9); chata (28.8, −12.8, 17.4);
    kruszarka (18, 17.8, 6.9); ławka (−15.2, −27, 3.2); zabity chodnik (−16.5, 36.1, 6.1);
  - ściany: (36.7, −11.2, 14.4), (−37.4, 7.9, 21.4), (−37.4, −7.9, 15.4), (−31.3, −21.9, 21.4), (30.9, 22.8, 32.3), (−18, 33.9,
    37.3);
  - gorąca strona #FF7330: (5, 35, 7) i (−8, 34, 7), zasięg 18; wilgotna strona, słaba zieleń #73FFB8: (11, −34, 9), zasięg 16.
- Snop światła dziennego: `Beam` od (−21.5, −33, 41) do (−18.4, −32, 0), szerokość 4.4 → 8.4, przezroczystość ~0.93, plus drobny
  pył. Trzymać go słabym: nie może zasłonić koła.

## Ustawienie w grze
- **at = { x = 870, z = −1010 }** (lokalnie Łąki; świat 2478, −1010), **rot = 180**: Blender +Y patrzy na Pustkowia, a
  Blender +X na wschód.
- **ground = { y = 13 }** na sztywno. Próbkowanie terenu promieniem z góry trafiłoby w szczyt góry (~77), a nie w podłogę
  hali.
- Odległości zmierzone dla v01, środek ten sam: najbliższe koło `avoid` Łąk 322 studia, najbliższa kotwica zadania 577,
  najbliższy inny model (`goblin_camp`) 634. W hali nie ma NPC ani punktów odrodzenia. `clear` = 42 i dotyczy wnętrza.
- **Co model zastępuje** (wszystko w `src/shared/Logic/TunnelWay.luau`, części w `Workspace.World.Tunnel_stara_sztolnia`; to
  nie są `Build`, więc `replacesBuilds` ich nie ukryje). Proponuję pole `model = "old_adit"` w wpisie hali i pomijanie, gdy
  model jest zaimportowany:
  - `hallProps` tej hali: `winchTrestle`, `winchDrum`, `winchRope`, `rubble`, `oreSack`, `toolRack`, `pick`, `timberProp` i
    sześć `lantern`;
  - `rails` na odcinku hali (s 104–188): model ma własny tor z tym samym rozstawem 4.4 i na tej samej linii;
  - **wózek na s 176** (`for i, cs in { 58, 176, 250 }`): przy nowej hali stałby na środku drogi przy wyjściu, w (−2, 30).
    Pominąć go albo przenieść na s 215;
  - `crystal` na odcinku hali (dziś przy (−15, −40), (9, −6) i (−12, 32)).
- Tunele przed i za halą zostają bez zmian.

## Teren
- **Szyb trzeba wyciąć w `TunnelWay.carve` / `TunnelWriter`, nie przez `holes` w Data/WorldModels.** `writeHole` czyści
  kolumnę do 64 studów w górę, więc przebiłby strop hali i górę. Proponuję pole `shaft` obok `dock`:
  - powietrze w obrysie szybu (wielokąt wyżej) od y = 13 do y = −9 (świat). Prostsza wersja: prostokąt x −37…−16.5,
    y −17…17 oraz x −31…−16.5, y −28…28;
  - wykładzina skalna 7 studów pod spodem i dookoła, czyli do y ≈ −16. Dziś `BELOW` = 6, trzeba ją pod szybem pogłębić;
  - `floorOf` ma zwracać w szybie dno, tak jak przy basenie `dock`.
- Cały szyb i całe koło mieszczą się w r 42, więc wnęka za kołem (potrzebna w v01) **już nie jest potrzebna**.
- Podłoga hali ma być równa na y = 13 (jest). Nic więcej w terenie.

## Kolizje / rozgrywka
- **Droga jest wolna.** `check_fit` w `build_v02.py` sprawdza pas 9 studów w każdą stronę od linii drogi do wysokości 10. Wchodzi
  w niego tylko róg płaskiej kupki popiołu przy (5.7, 37.5), 0.5 studa wysoki. Wiszący wózek kończy się powyżej 10.2.
- Kolizja: oś, bęben i łożysko koła; koło jako dwie–trzy skośne bryły; płot szybu; pomosty pochylni, bocznicy, mostu,
  galerii i pomostu; słupy; chata; kruszarka; wózki; ławka; głazy; wieża windy (słupy) i klatka; duże kryształy przy podłodze.
- Bez kolizji: łańcuchy, liny, paprocie, korzenie, mech, kałuże, ciek, płyty na podłodze, szyny, drobna ruda, kryształy na
  ścianach, belki stropu.
- **Szyb:** niewidoczna ściana wzdłuż krawędzi (wys. 6), także w wyrwanym przęśle, albo niewidoczna podłoga na poziomie 0.
  Szyb ma 22 studia, dno się żarzy i nie ma stamtąd wyjścia. Pod pomostem i kikutem mostu to samo: upadek z góry nie może
  wpaść do szybu.
- **Wejście na górę:** pochylnia ma 13° do +14.5 i 17° dalej; na całej długości da się iść. Prześwit pod mostem, tam gdzie
  pochylnia przechodzi pod nim, to 6.2 studa.
- Drabiny (niewidoczne `TrussPart`): z pochylni na galerię (34.4, 12.5) od +12.3 do +22; z kikuta mostu na pomost (−12.2, 21.4)
  od +22 do +28; z pochylni do chaty w ok. (31.9, −11.4) od +6.8 do +14.
- Przerwa w moście (12.6 studa, na +22) jest celowo za szeroka na zwykły skok. Kikut od zachodu i balkon na pomoście to
  dobre miejsca na skrzynię.
- **Grupy potworów** stoją teraz dobrze i nie trzeba ich ruszać: elita `stara_sztolnia_2` (−6.6, −5.0) i grupa
  `stara_sztolnia_3` (6.7, 4.7, promień 10) mieszczą się na pustym placu.
- Żadnych krzyży ani szubienic: koło ma 14 szprych, stężenia są pojedynczymi zastrzałami, okna nie mają szczebli, deski na
  chodniku są tylko poziome, winda jeździ w czterosłupowej wieży z dachem, a nie na wysięgniku, płyty z żarem ułożone są
  mijankowo, żeby szczeliny nie tworzyły krzyży.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Stara Sztolnia v02 (hala powiększona do r 42 / h 42, koło 50 st., wieża windy, pochylnia na pomost +28,
  zerwany most ze składem, kryształowa ściana; 29 756 trójkątów, 20 obiektów), montaż
  `art/zespol/swiat/stara-sztolnia/v02_montaz.png`.
