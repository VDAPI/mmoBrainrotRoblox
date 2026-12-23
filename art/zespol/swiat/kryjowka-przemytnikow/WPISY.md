# Wpisy do plików wspólnych: swiat.kryjowka-przemytnikow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Kryjówka stoi w **prawdziwej hali**
tunelu Ścieżka Przemytników (`sciezka_przemytnikow`, Szepczące Łąki → Mroczny Bór, poziom 20; PLAN §1, przejście 2). Dawna
banda odeszła, trzymają ją wilkołaki i leśne zjawy. Bez krwi, bez krzyży (kuter ma żagiel gaflowy, bez rei), dźwig to koło deptakowe
i skośny wysięgnik z pełną siecią. Skała, grunt, woda i ludzie na renderach są tylko do oceny i **nie ma ich w GLB**.

## Hala (zmierzona w `Data/Terrain/Tunnels` i `Logic/TunnelWay`)
- Środek świat **(690, −762)** (punkt 11 drogi), walec **r 30, wys. 26**, podłoga y **9**, strop y 35. Tunel: szer. 20, wys. 18.
- Wejście od Łąk z kierunku południowo-wschodniego (kierunek marszu (−0.761, −0.648)), wyjście do Boru (−0.707, −0.707):
  droga skręca w hali tylko o 4.4°. Hala leży 267 studów od wylotu na Łąkach, tunel ma 699.
- Dziś jest tam basen r 9 (`dock`: off 19, along 8, głęb. 5), lustro wody 1 pod podłogą.
- Zestaw jest więc mniejszy niż zwykłe 110–140 studów: **ok. 60 × 60 × 26**, od ściany do ściany.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 746 trójkątów** (limit ~30 000, największy obiekt 4 304), 19 obiektów
  `kryjowka_<element>` + sześcian 1 stud `world_smuggler_den_01__ref` w początku sceny (nie renderować). Każdy obiekt ma własne
  sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `kuter` 2888 (ładownia z towarem, żagiel ze znakiem bandy, bukszpryt, oświetlone okna rufy), `dzwig` 1578 (wieża, koło
    deptakowe, wysięgnik z dwóch belek, krążek), `siec` 1986 (sieć z 4 skrzyniami, beczką, jedwabiem), `nabrzeze` 2364;
  - `kajuta` 2250 (kajuta herszta: rufa starego statku wbudowana w ścianę, na dachu pokład ze sterem);
  - `galeria_lewa` 1220 (poziom 8.5), `galeria_gorna` 1324 (poziom 17), `galeria_prawa` 1980 (nad laguną), `schody` 1060
    (schody i 5 drabin), `mosty` 1452 (2 mosty linowe z proporczykami), `legowiska` 792 (4 kojce z zasłonami);
  - `kontrabanda` 4304, `ladunek_gora` 1050 (towar na galeriach), `zycie` 2222 (stół do liczenia monet z wagą, ściana map,
    stolik do kart na beczce, sznur z praniem, 2 hamaki, luneta), `podloga` 756 (deski, znak bandy: haczyk i fala);
  - `latarnie` 1058, `swiatlo` 510 (sam neon), `stalaktyty` 908 (stalaktyty, stalagmity, skalne wargi szczeliny), `promien` 44.
- Proponowana nazwa: `world_smuggler_den_01`.
- Obrys x −29.2…29.4, y −30.1…29.6, z −6 (pale w lagunie)…27 (stalaktyty wchodzą 0.8 w strop). Wszystko mieści się w r 30.
  Wystają tylko: końce desek w tunelach (30.7), głazy i narożniki skrzyń (do 30.3) i stalaktyty (31.2); chowają się w skale.
- Nowe kolory (do `KitColors`):
  - drewno `deski` #8A6B4A, `deski2` #775A3E, `deski3` #9A7B56, `belki` #4A3527, `belki2` #5C4330, `pal` #3B3129, `mokre` #33332D,
    `skrzynia` #94714B, `skrzynia2` #7C6044, `beczka` #7A5434, `obrecz` #34343A;
  - statek `kadlub` #5B3F2C, `kadlub2` #6E4C33, `rufa` #6B4229, `rufa2` #7D5033, `pas` #2F5B60, `pas2` #B98A45, `zagiel` #B7693A,
    `zagiel2` #8E4A2E, `plotno` #D2C29C, `lina` #B09468, `siec` #C2A878;
  - towar: jedwab `j_teal` #2F8A86, `j_wino` #8C3350, `j_szafran` #D89A3A, `j_fiolet` #6A4A92, `j_nieb` #4F7FA8; olej `szklo` #3E6B5A,
    `glina` #A8643E; `worek` #A8946C, `papier` #DCCB9E, `zielen` #4C6B46, `farba` #E4D6B4 (znaki na skrzyniach);
  - `metal` #35343A, `zloto` #C99B45, `moneta` #E8B84E (Metal); skała `kamien` #59626E, `kamien2` #4A525E, `kamien3` #6B7580 (Rock).
- Neon: `ogien` #FFB35C (latarnie), `okno` #FFC06A (okna), `ksiezyc` #CFE2FF (szczelina w stropie). `promien` #BFD8FF: Neon,
  przezroczystość ~0.95, bez cienia i kolizji.

## Układ (Blender x, y, z; gra = x, z, −y)
- Początek = środek hali na podłodze. Wejście od Łąk z −Y, wyjście do Boru na +Y, laguna po prawej (+X), kajuta po lewej (−X).
- **Linia marszu** |x| ≤ 9 od y −30 do 30 jest pusta do wysokości 14 (sprawdzone promieniami; jedyny wyjątek to daszek latarni
  w (−9, 26.4), wys. 6.7). Najniższa rzecz nad drogą to most linowy, z 15.4.
- **Plac walki**: środek (−7, −3), r 12, płaskie deski (wierzch 0.12). Rufa kajuty wystaje nad zachodni brzeg placu ok. 1.5 studa
  od wys. 7.5. Miejsce elity (6.6, −12.2), r 4, też jest wolne. Obie grupy potworów (`groups` s 255 i 262) zostają bez zmian.
- **Laguna** (22, 3), r 13.5. **Kuter** ok. 25 studów z bukszprytem, środek (20.8, 5.2), dziób do wejścia, maszt do z 21.9.
- **Nabrzeże** x 9.5…16, y −9.4…17.6, wierzch ~0.7; trap na kuter w y 4.5. **Dźwig** (12.6, 15.4), platforma 17, dach 24.9;
  sieć nad skrajem nabrzeża (17.1, 0.5), dół na z 8.1.
- **Pętla górą**: schody (−12, 20.4) → (−20.4, 11, 8.5) → lewa galeria → przez kajutę (drzwi z obu stron) → drabina 219° → galeria
  górna → pokład na kajucie → most nad wejściem → prawa czatownia → drabina → galeria z kojcami nad laguną → drabina 37° →
  tylna czatownia → platforma dźwigu → most nad wyjściem → galeria górna.
- Drabiny (dół → góra, dać TrussPart): kąt 236.5° r 21.6 → 23.4 (0 → 8.5), 219.5° r 23.7 → 25 (8.5 → 17), −34° r 23 → 25.2
  (0 → 8.5), −43° i 37° r 24.2 → 24.8 (8.5 → 17), dźwig (14, 11) → (14, 12.3) (0.6 → 17). Punkt: (r·cos, r·sin).
- **Światła** (PointLight #FFA85A):
  - rufa kajuty (−18.4, ±6.6, 21.2) zasięg 26, wnętrze (−24.8, 0, 14.1) 16, pod kajutą (−20.4, ±5.6, 5.2) 18;
  - lewa ściana (−11.6, 20.1, 6.1), (−18.5, 14, 6.1), (−20.5, −10.9, 6.1), (−15.8, −17, 6.1), zasięg 18;
  - dźwig (12.6, 15.4, 20.6) 22, kuter (22.2, 15.5, 6.7) 20 i (19, −2.4, 5.4) 14, nabrzeże (15.8, −8.6, 3.2) i (15.5, 10.6, 4) 16;
  - otwory (−9.6, −26.6, 6.2), (11.4, −26, 6.2), (−9.4, 26.4, 6.2), (10.6, 26.9, 6.2) 20; stolik i ściana map (−18, −19, 5) 14;
  - pozostałe latarnie (galerie, kojce) mogą być samym neonem. Pełna lista: `build.py --no-render`, linie `LIGHT`.
  - księżyc: SpotLight #B8D4FF z (15, −11, 25.3) w dół do (20, −6, −1), kąt ~26°, zasięg 40, Brightness ~3.

## Ustawienie w grze
- **world = { x = 690, z = −762 }, rot = 227**, `ground = { y = 9 }`, `map = "meadows"` (lokalnie (−918, −762); punkt przełączenia
  na Bór jest dalej). Przód (−Y) patrzy na południowy wschód, w tunel od Łąk.
  Punkt modelu (x, y) → świat: X = 690 + 0.6820x − 0.7314y, Z = −762 − 0.7314x − 0.6820y.
  Plac (687.4, −754.8), laguna (702.8, −780.1), dźwig (687.3, −781.7), kajuta (−24, 0) → (673.6, −744.4).
- Sprawdzone (lune): żadne wstawienie `Data/WorldModels` z podanym `at`/`world` nie leży bliżej niż 450 studów. Z danych obszarów
  (NPC, `sites`, kotwice zadań, koła) najbliższa na Łąkach jest kotwica zadania 586 studów stąd, w Borze `trollVillage` 696.
  Hala jest pod górą: `clear` niepotrzebne.
- Rola: `landmark` albo nowe pole w samym `Tunnels` (`halls[1].model = "world_smuggler_den_01"`), bo zestaw należy do hali. Jeśli
  idzie przez `WorldModels`, `tests/worldmodels.spec` może wymagać wyjątku „pod ziemią” (liczy wysokości i drogi na powierzchni):
  tego nie sprawdzałem.

## Co zastępuje
- `Logic/TunnelWay.hallProps` dla motywu `smugglers`: 6 latarni na ścianach, 4 hamaki, stół ze stołkami, 4 skrzynie i 2 beczki,
  2 kufry z monetami, pomost, łódkę. **Pominąć w kodzie dla tej hali**, gdy model jest zaimportowany. Nie przez `replaces` po
  nazwach: `crate`, `lantern`, `barrel` stoją też w korytarzu i zniknęłyby w całym tunelu.
- Zostają: latarnie i stosy w korytarzu, wnęki, pułapki (najbliższa 78 studów od środka hali), ramy wylotów, ciemność (`darkAt`).
- `Logic/CaveDress/Smugglers` to inna mapa (loch Kryjówka 7–12), bez zmian.

## Teren
- **Jedna zmiana**: większa laguna, `dock = { hall = 11, off = 22, along = 2, r = 13.5, depth = 5 }` (dziś off 19, along 8, r 9).
  Sprawdzone na próbę: `tests/tunnelway.spec` przechodzi (13/13), podłoga na linii ±9 opada najwyżej o 1.2 studa i tylko pod
  deskami nabrzeża. Wschodni brzeg wody wchodzi pod ścianę hali (tam jest skała, nic nie widać).
  Bez tej zmiany kuter stałby rufą i dziobem w gruncie.
- Otworów w `WorldModels` i podkładów nie trzeba. Szczelina w stropie to tylko neon z wargami skalnymi, góry nie przebija.
- Podłoga terenu ma zostać na y 9; deski są 0.12 nad nią i sięgają 0.38 w głąb, więc fala wokseli nie przebije.

## Propozycja: większa hala
- Skały jest dość: nad halą teren ma y 69–84 w promieniu 60 studów, a strop dziś kończy się na y 35.
- Najlepiej **r 45, wys. 40** (`halls = { { at = 11, r = 45, h = 40 } }`): strop y 49, z okładziną 58, nadal co najmniej 14 studów
  skały nad nią. Średnica 90, plac r 18, dwumasztowy statek, trzeci poziom galerii, dźwig ~36. Górna granica to ok. r 52, wys. 44.
- Powód: właściciel ocenia małe zestawy nisko, a tu 60 studów wynika z hali, nie z wyboru. Obecny układ da się rozsunąć: galerie są
  liczone od promienia (`gallery(r0, r1, …)`), laguna i plac są parametrami. To byłaby wersja v02, nie samo skalowanie, bo drzwi,
  poręcze i drabiny muszą zostać w skali postaci. Trzeba wtedy dać nowy `dock` (np. off 32, r 20).

## Kolizje
- Pudełka: podłoga (jedna płyta), nabrzeże (płyta, wierzch 0.7), trap (rampa), schody (rampa szer. 3.6), galerie (po ok. 8 płyt na
  łuk, gr. 0.4) z niewidzialną ścianką 3 na krawędzi, mosty (3 płyty każdy), platforma dźwigu, pokłady kutra (dziobowy z 1.35,
  rufowy 2.6 nad podłogą) i burty po 4 pudełka.
- Kajuta: podłoga (z 8.6), 4 ściany z otworami drzwi 4 × 6.6, dach (z 17). Nogi dźwigu 4 słupy, koło walec r 4.3.
- Duże skrzynie i stosy: pojedyncze pudełka. Bez kolizji: sieć, liny, pranie, proporczyki, żagiel, monety, papiery, stalaktyty, światła.
- Laguna ma 4 studów wody: wyjście z niej po głazach przy (15.2, −10.4) i przy dolnym końcu nabrzeża (brzeg misy jest łagodny).

## Pomysły na zachowanie (opcjonalnie)
- Sieć i kuter lekko się kołyszą, proporczyki falują, krople z większych stalaktytów (`Kit.life "drips"`), pył w promieniu księżyca.
- Skrzynia z łupem elity w kajucie albo w ładowni kutra; kufry przy stole do liczenia.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Kryjówka Przemytników v01 (Blender, 29 746 trójkątów, 19 obiektów, hala 60 × 60 st., wys. 26), montaż
  `v01_montaz.png`, czeka na kartę odbioru.
