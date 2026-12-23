# Wpisy do plików wspólnych: swiat.kryjowka-przemytnikow v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Kryjówka stoi w hali tunelu Ścieżka
Przemytników (`sciezka_przemytnikow`, Szepczące Łąki → Mroczny Bór, poziom 20; PLAN §1, przejście 2). Dawna banda odeszła,
trzymają ją wilkołaki i leśne zjawy. Bez krwi, bez krzyży (oba maszty mają żagle gaflowe po jednej stronie, bez rei), dźwig to
koło deptakowe i skośny wysięgnik z pełną siecią. Skała, grunt, woda i ludzie na renderach są tylko do oceny i **nie ma ich w GLB**.

**v02 wymaga powiększonej hali** (r 45, wys. 40; zmiana niżej). v01 (`v01*`, `build.py`, `montage.py`) pasuje do dzisiejszej hali
r 30 × 26 i zostaje jako zapas; jego WPISY są w historii gita (commit 8d2f7b93). Źródła v02: `v02_build.py`, `v02_montage.py`.

## Co nowego wobec v01
- Miejsce ułożone od nowa, nie przeskalowane: drzwi, poręcze, drabiny, skrzynie i prycze mają wielkość z v01.
- Laguna r 22 (było 13.5), dwumasztowy statek (kadłub 31, z bukszprytem ok. 37, maszt do z 33), łódka wiosłowa z latarnią,
  dwa pęki pali z latarniami w wodzie.
- Trzy poziomy galerii (9 / 18 / 26.5), cztery mosty linowe (ok. 33, 29 i dwa po ok. 23 nad wodą), wodospad po ścianie.
- Plac walki r 18 (było 12). Kajuta herszta na poziomie 18, dwa biegi prawdziwych schodów pod same drzwi.
- Smuga księżyca usunięta: szczelina w stropie tylko świeci. Latarnie przy otworach mają wysięgniki na zewnątrz: nic nie wisi nad linią marszu.

## Zmiana w `src/shared/Data/Terrain/Tunnels.luau` (dokładnie dwie linie w `sciezka_przemytnikow`)
```lua
halls = { { at = 11, r = 45, h = 40 } },                            -- było r = 30, h = 26
dock = { hall = 11, off = 31, along = 5, r = 22, depth = 5 },       -- było off = 19, along = 8, r = 9
```
- Sprawdzone na kopii roboczej: `tests/run.luau tunnelway passterrain openworld` = **56 przeszło, 0 błędów**. Całego zestawu nie
  dokończyłem (przerwany limitem czasu po 9 minutach), trzeba go puścić przy wstawianiu.
- Skała (`MeadowsTerrain.height` i `RegionTerrain` Boru, wyższa z dwóch): nad środkiem y 78.8, w promieniu 45 najmniej 75.0,
  w promieniu 54 najmniej 71.5. Strop hali y 49, z okładziną (`ROOF` 9) y 58: **zostaje co najmniej 13.5 studa skały nad okładziną**
  i 22 nad samym stropem. W bok: do r 180 grunt nigdzie nie schodzi poniżej y 58, hala nie przebije żadnego zbocza.
- Podłoga na linii marszu ±9 opada najwyżej o 0.42 studa (brzeg misy laguny). Podłoga y 9, otwory i droga bez zmian.
- Uwaga na lagunę: jej misa sięga ok. 7.5 studa za ścianę hali po wschodniej stronie, więc pod ścianą powstaje zalana wnęka
  (lokalnie kąt −16…38°). Dać **niewidzialną ściankę** po łuku r 44.5 od z −6 do 1, żeby gracz nie wpłynął pod skałę.
- Nisze (najbliższa 207 studów) i pułapki są daleko. Grupy potworów zostają: s 255 (elita, lokalnie (6.6, −12.4)) i s 262
  (lokalnie (−7.8, −5.4), r 10) stoją teraz na placu.

## Hala i ustawienie w grze
- **world = { x = 690, z = −762 }, rot = 227**, `ground = { y = 9 }`, `map = "meadows"`. Przód (−Y) patrzy w tunel od Łąk.
  Punkt modelu (x, y) → świat: X = 690 + 0.6820x − 0.7314y, Z = −762 − 0.7314x − 0.6820y.
  Plac (688.3, −751.3), laguna (706.3, −788.8), statek (703.1, −784.3), dźwig (679.5, −789.8), kajuta (663.4, −733.5),
  wodospad (696.2, −806.2).
- Z v01 (środek ten sam): żadne wstawienie `Data/WorldModels` nie leży bliżej niż 450 studów, najbliższa kotwica zadania 586, `trollVillage` 696.
  Hala jest pod górą: `clear` niepotrzebne.
- Rola: `landmark` albo nowe pole w samym `Tunnels` (`halls[1].model = "world_smuggler_den_01"`), bo zestaw należy do hali. Jeśli
  idzie przez `WorldModels`, `tests/worldmodels.spec` może wymagać wyjątku „pod ziemią” (tego nie sprawdzałem).

## Kit / import
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), **29 638 trójkątów** (limit ~30 000, największy obiekt 2 416), 21 obiektów
  `kryjowka_<element>` + sześcian 1 stud `world_smuggler_den_01__ref` w początku sceny (nie renderować). Każdy obiekt ma własne
  sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `statek` 2416, `lodka` 354, `nabrzeze` 2280 (z palami i linami), `dzwig` 1710, `siec` 1334;
  - `kajuta` 2060, `galeria_1` 1624, `galeria_2` 1432, `galeria_3` 1064 (lewa ściana, poziomy 9 / 18 / 26.5), `galeria_prawa` 1884
    (trzy poziomy nad laguną), `schody` 1220 (2 biegi i 5 drabin), `mosty` 2328, `legowiska` 792;
  - `kontrabanda` 2296, `ladunek_gora` 502, `zycie` 2182, `podloga` 822, `latarnie` 1070, `swiatlo` 570 (sam neon),
    `stalaktyty` 1062 (też kolumna od podłogi do stropu i wargi szczeliny), `wodospad` 636.
- Proponowana nazwa: `world_smuggler_den_01`.
- Obrys x −44.4…44.5, y −44.4…42.5, z −6 (pale w lagunie)…41 (stalaktyty 1 w strop). W r 45 mieści się wszystko poza
  tyłem wodospadu (46.6), korzeniami stalaktytów (46.3) i tylnymi rogami kajuty (45.1); chowają się w skale.
- Znaki bandy (na skrzyniach, deskach, żaglu) i proporzec to pojedyncze płaskie wielokąty 0.03–0.15 nad powierzchnią. Żagle i proporzec
  mają ścianki z obu stron.
- Nowe kolory (do `KitColors`; jak w v01 plus woda):
  - drewno `deski` #8A6B4A, `deski2` #775A3E, `deski3` #9A7B56, `belki` #4A3527, `belki2` #5C4330, `pal` #3B3129, `mokre` #33332D,
    `skrzynia` #94714B, `skrzynia2` #7C6044, `beczka` #7A5434, `obrecz` #34343A;
  - statek `kadlub` #5B3F2C, `kadlub2` #6E4C33, `rufa` #6B4229, `rufa2` #7D5033, `pas` #2F5B60, `pas2` #B98A45, `zagiel` #B7693A,
    `zagiel2` #8E4A2E, `plotno` #D2C29C, `lina` #B09468, `siec` #C2A878;
  - towar: jedwab `j_teal` #2F8A86, `j_wino` #8C3350, `j_szafran` #D89A3A, `j_fiolet` #6A4A92, `j_nieb` #4F7FA8; olej `szklo` #3E6B5A,
    `glina` #A8643E; `worek` #A8946C, `papier` #DCCB9E, `zielen` #4C6B46, `farba` #E4D6B4 (znaki na skrzyniach);
  - `metal` #35343A, `zloto` #C99B45, `moneta` #E8B84E (Metal); skała `kamien` #59626E, `kamien2` #4A525E, `kamien3` #6B7580 (Rock).
  - woda na skale `fala` #3F7383, `fala2` #5F95A3 (Glass lub SmoothPlastic, przezroczystość ~0.25), `piana` #A9C8D0.
- Neon: `ogien` #FFB35C (latarnie), `okno` #FFC06A (okna), `ksiezyc` #CFE2FF (szczelina w stropie).

## Układ (Blender x, y, z; gra = x, z, −y)
- Początek = środek hali na podłodze. Wejście od Łąk z −Y, wyjście do Boru na +Y, laguna po prawej (+X), kajuta po lewej (−X).
- **Linia marszu** |x| ≤ 9 od y −44 do 44 jest pusta do wysokości 14 (promienie co 0.5 studa: nic). Mosty nad drogą od z 16.1.
- **Plac walki**: środek (−9, −6), **r 18**, płaskie deski (wierzch 0.12), pusty do wys. 14 (promienie: nic). Miejsce elity r 4 też.
- **Laguna** (30.7, 6.4), r 22, lustro 1 pod podłogą; otwarta woda przed dziobem i pas ok. 15 między statkiem a ścianą.
- **Statek** środek (25.2, 5.6), dziób do wejścia. Pokłady nad podłogą: dziobowy 4.8, śródokręcie 2.6 z otwartą ładownią, rufowy 5.8. **Łódka** (34.8, −0.6).
- **Nabrzeże** x 9.6…17, y −7.6…21, wierzch ~0.7; trap na statek w y 3. **Dźwig** (13.2, 26.6), platformy 18 i 26.5, dach 34.4;
  sieć nad burtą statku, dół na z 11.8.
- **Droga do kajuty**: schody (−14.6, 32, 0) → (−28.8, 22.4, 9), galeria pod kajutą, schody (−27.7, −26.7, 9) → (−36.2, −14.3, 18), drzwi
  z obu stron. Drabina na poziom 26.5: pokład ze sterem na dachu kajuty.
- **Pętla górą**: poziom 26.5 lewy → most nad wyjściem → dźwig → most nad wodą, przed wodospadem → prawa galeria 26.5 → drabina →
  prawa galeria 18 → most nad wejściem → lewa galeria 18. Drugi most nad wodą: dźwig (18) → prawa galeria 18.
- Drabiny (dół → góra, dać TrussPart): (−34.3, 19.8, 18) → (−35.5, 20.5, 26.5); (32.3, −17.2, 0) → (33.9, −18, 9);
  (38.8, −2, 9) → (40, −2.1, 18); (39.5, 6.3, 18) → (40.5, 6.4, 26.5); dźwig (14.6, 21.2, 0) → (14.6, 23.3, 26.5).
- **Wodospad**: kąt 35° na ścianie, od z 31.6 po trzech półkach do laguny. W grze dodać cząsteczki mgiełki u dołu (31.6, 22, 1) i szum wody.
- **Światła** (PointLight #FFA85A):
  - kajuta: rufa (−33.4, ±8, 30.7) zasięg 30, wnętrze (−39.8, 0, 23.6) 18, pod nią (−36, ±6.6, 13.4) 20;
  - statek (23.6, 20.8, 11.6) i (30.3, 20.2, 11.4) 26, dziób (27.6, −5.5, 8.7) 20, burta (30.3, 6.1, 6.7) 18; łódka (37.5, −3.5, 2.8) 16;
  - pale w wodzie (28.6, −11.4, 4.2) i (37, 8.6, 5.2) 20; nabrzeże (15.8, −6.8, 4.2), (16.5, 11.6, 4), (16, 19.6, 4.9) 16;
  - dźwig (13.2, 26.6, 30.1) 26; otwory (±12.2, ±41, 6.4) 20; stolik (−24.8, −25.6, 4.4) 12, ściana map (−30.5, −23.3, 6) 14;
  - galerie: (−18.2, 31.5, 6.5), (−20.4, −30.2, 6.5), (−30.5, 25.6, 15.5), (−25.6, −30.5, 15.5), (33.1, −22.3, 15.4), (37.7, 15.6, 23.9), zasięg 20;
  - reszta może być samym neonem. Pełna lista: `v02_build.py --no-render`, linie `LIGHT`.
  - szczelina: miękki SpotLight #B8D4FF z (24, 17, 38.5) w stronę (33, 0, 0), kąt ~55°, zasięg 50, Brightness ~2, bez części udającej smugę.

## Co zastępuje
- `Logic/TunnelWay.hallProps` dla motywu `smugglers`: latarnie na ścianach, hamaki, stół ze stołkami, skrzynie i beczki, kufry,
  pomost, łódkę. **Pominąć w kodzie dla tej hali**, gdy model jest zaimportowany. Nie przez `replaces` po nazwach: `crate`,
  `lantern`, `barrel` stoją też w korytarzu i zniknęłyby w całym tunelu.
- Zostają: latarnie i stosy w korytarzu, wnęki, pułapki, ramy wylotów, ciemność (`darkAt`).
- `Logic/CaveDress/Smugglers` to inna mapa (loch Kryjówka 7–12), bez zmian.

## Kolizje
- Pudełka: podłoga (jedna płyta), nabrzeże (płyta, wierzch 0.7), trap (rampa), dwa biegi schodów (rampy szer. 3.8 i 2.9),
  galerie (płyty co ok. 10°, gr. 0.4) z niewidzialną ścianką 3 na krawędzi, mosty (4 płyty każdy, z bocznymi ściankami),
  platformy dźwigu, pokłady statku i burty po 5 pudełek, łódka jedno pudełko.
- Kajuta: podłoga (z 18), 4 ściany z otworami drzwi 4 × 6.6, dach (z 26.5). Nogi dźwigu 4 słupy, koło walec r 4.3, kolumna skalna walec r 2.5.
- Duże skrzynie i stosy: pojedyncze pudełka. Bez kolizji: sieć, liny, pranie, proporczyki, żagle, monety, papiery, stalaktyty, woda, światła.
- Laguna ma 4 studów wody. Wyjście z niej: łagodny brzeg misy od strony wejścia (x 18…34, y −15) i przy końcu nabrzeża.
- Otworów i podkładów w `WorldModels` nie trzeba. Deski są 0.12 nad podłogą i sięgają 0.38 w głąb, więc fala wokseli nie przebije.

## Pomysły na zachowanie (opcjonalnie)
- Statek, łódka i sieć lekko się kołyszą, proporczyki falują, krople z większych stalaktytów (`Kit.life "drips"`), mgiełka pod wodospadem.
- Skrzynia z łupem elity w kajucie albo w ładowni statku; kufry przy stole do liczenia.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Kryjówka Przemytników v02 (Blender, 29 638 trójkątów, 21 obiektów, hala 90 × 90 st., wys. 40), montaż
  `v02_montaz.png`, czeka na kartę odbioru. Wymaga zmiany `halls` i `dock` w `Data/Terrain/Tunnels`.
