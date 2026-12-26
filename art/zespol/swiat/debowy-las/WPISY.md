# swiat.debowy-las v02 (2026-12-26)

Przebudowa pod dziki: ta sama rama co v01 (Dziadek Dąb z łukiem, huby, dziupla, podkowa siedmiu skałek, korzenie-mosty,
kłody), nowe wszystko, co mówi „dziki”. `build_v02.py` (samodzielny), zdjęcia `widoki_v02.py`, `v02_*.png`.
**30 017 trójkątów** (v01: 28 674), 26 obiektów `dab_*`, każda siatka < 2 500, obrys 143 x 142 bez zmian.

- **Kamienny Dzik** (`dzik`, (30, 9), 14 studów sztuki wysoki) nad kąpieliskiem, twarzą do miejsca Elity: omszały grzbiet, grzebień
  z płyt, szable, oczy z żywicy, szczecina ryta w bokach. Stoi na spękanej płycie na brzegu błota.
- **Kąpielisko** większe (30 x 27, środek (35, -10)) i bliżej Elity, z błotnym wałem, odpryskami, kałużami; tropy racic od wejścia.
- **Nora**: wielki korzeń wygięty nad wejściem, reszta jak grzywa wokół bryły ziemi, w środku ciemno, barłóg ze słomy, szczecina na korzeniach.
- **Ziemia**: trzy bliskie zielenie, jedna wydeptana droga z miękkim brzegiem (siatka idzie po linii brzegu, `trod`), ryjowiska jako poszarpane bruzdy.
- **Skały** w 1-3 piętrach z półkami, mchem i pęknięciami zamiast słupów; **wodospad** spada w wyciętej niszy prosto do stawu.
- **Drwal**: wiata nad sągiem, pniak z wbitą siekierą, szczapy, latarnia (20.4, -61.4, 4.5). Dzwonki w łanach, żołędzie o połowę mniejsze.
- Teren: `dab_cap` w `tools/kit/world_models.py` trzyma teren pod rysowaną ziemią w niszy wodospadu, za łukiem i na dalekim brzegu błota.
- Koła bez strat (świat): polana 31,6 (było 30,8), plac 21,9 (21,0), miejsce Elity 25,6 (25,6), wejście 43 (40).

---

# Wpisy do plików wspólnych: swiat.debowy-las v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Dębowy Las: Ostoja Dzików, dom dzików i kruków padlinożerców w Szepczących Łąkach (`meadows_oldforest`, „Stary Las”,
6–11). Jasny, ciepły, stary las: celowo przeciwieństwo ciemnej, zamglonej Gawry Czarnych Niedźwiedzi i Serca Puszczy
(tu nikt nie mieszka w drzewie, nie ma okien, run ani świecących grzybów).
- **Dziadek Dąb**: 75 studów wysokości, pusty pień gruby na ok. 18, w korzeniach **łuk na wylot** (14 szeroki przy ziemi,
  13,5 wysoki). Korona w trzech piętrach, ok. 70 szeroka. Po prawej stronie pnia 9 wielkich hub jak stopnie, aż pod
  dziuplę sowy na wysokości 25.
- **Podkowa siedmiu omszałych skałek** z małymi klifami: 9, 17, 25, 31, 20, 11 i 11 studów; na sześciu rosną mniejsze
  stare dęby. Da się obejść całość górą: korzeń z ziemi → 9 → grzbiet → 17 → korzeń-most → 25 → korzeń-most → 31 →
  korzeń-most → 20 → grzbiet → 11 → kłoda nad odpływem → 11 → kłoda na ziemię.
- **Wielkie błotne kąpielisko** (27 × 23, dno −2.1) z rozrytym brzegiem; zasila je strumień, który spada ze skałki 20.
- **Nora dzików** pod bryłą korzeni zwalonego dębu (15 wysoka), z legowiskiem z suchych liści; kłoda za nią ciągnie się
  na skałkę.
- **Otwarta polana na szarże** r 15 i prosta droga wejścia.
- Zryta ziemia, stratowane krzaki, pnie z rysami od kłów, sterty wielkich żołędzi, paprocie, dzwonki, 2 krucze gniazda,
  zapomniany sąg drwala z pieńkiem, siekierą i wciąż świecącą latarnią.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud): **28 674 trójkąty** (limit ~30 000, każda siatka < 5 000), 24 obiekty
  `dab_<element>` + sześcian 1 stud `world_old_oakwood_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt
  ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:

  | obiekt | trójkąty | co to jest |
  |---|---|---|
  | `grunt_p`, `grunt_t` | 1399, 1591 | ziemia: polana, niecka, skałki, dwa ziemne grzbiety (przód, tył) i fartuch do −5 |
  | `klify_l`, `klify_p`, `klify_t` | 1040, 1644, 1722 | bloki skalne z mchem: lewe, prawe, tylne |
  | `glazy` | 446 | pojedyncze głazy |
  | `dziadek`, `konary`, `korona`, `korzenie` | 1110, 400, 1952, 560 | Dziadek Dąb: pień z łukiem, konary, liście, korzenie |
  | `huby` | 700 | 9 hub-stopni i 5 ozdobnych |
  | `deby_l`, `deby_p` | 2352, 2352 | po 3 mniejsze dęby |
  | `mosty`, `klody` | 1216, 752 | korzenie do chodzenia; kłody (2 do chodzenia, 1 za norą) |
  | `nora` | 1118 | bryła korzeni i nora |
  | `woda`, `ryjowisko` | 363, 999 | wodospad, strumień, błoto; bruzdy i grudy |
  | `pnie`, `krzaki`, `zoledzie` | 1560, 982, 1760 | porysowane pnie z gniazdami; stratowane krzaki; żołędzie |
  | `runo`, `dzwonki`, `drwal` | 420, 950, 1286 | paprocie; dzwonki; sąg, pieniek, siekiera, latarnia |

- Proponowana nazwa: `world_old_oakwood_01` (Data/WorldModels, rola `"camp"`, mapa `meadows`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek lasu na poziomie polany, wejście od −Y. Obrys z koronami
  x −72…71, y −68…74 = **143 × 142 studów** (sama ziemia ok. 135 × 135), wys. 74,6.
- Kolory (do `KitColors`):
  - ziemia: `trawa` #6E8C3C, `trawa2` #82A046, `trawa3` #5C7A36, `mech` #7C9A3A, `mech2` #658434, `sciolka` #95733F,
    `sciolka2` #7F6038, `sciezka` #A3834F, `ziemia` #5E4630, `ziemia2` #6F5438, `bloto` #54402C, `bloto2` #453424;
  - woda: `woda` #4C8C8C, `woda_b` #6A5138 (błotna, chrop. 0.16), `piana` #D6E8E0;
  - skała: `skala` #938B79, `skala2` #7F7868, `skala3` #A69E8A;
  - drewno: `kora` #7A6048, `kora2` #69523D, `kora_z` #54412F, `kora_j` #92775A, `korzen` #83694E, `korzen2` #6F573F,
    `dziupla` #7D5734, `prochno` #5A3D26, `ciemny` #241A13, `drewno_j` #D9B988;
  - liście: `lisc_j` #A9B53C, `lisc` #7F9E36, `lisc_d` #587A2E, `zloty` #D2A136, `zloty2` #A9812E, `liscie` #B07A34,
    `liscie2` #8C5E30, `paproc` #6FA046, `paproc2` #588A3C, `lodyga` #5F8A3E, `dzwonek` #6673E0, `dzwonek2` #8A84EC;
  - drobne: `zoladz` #B9813A, `zoladz2` #9A9A3E, `miseczka` #6E5236, `huba` #B0713C, `huba2` #E3BC82, `zelazo` #4A4A4E.
- Neon: `ogien` #FFB35C (szybki latarni). Jedno światło: latarnia (17.2, −59.6, 1.7), #FF9E4D, zasięg ~16, świeci zawsze.
- Wodospad: warto dodać efekt wody i pluskanie przy (41, 25, 1); pod koroną drobne spadające liście.
- Dziki, kruki, postać, dalsze drzewa i złota mgiełka na renderach pokazują skalę i nastrój, nie ma ich w GLB.

## Ustawienie w grze (sprawdzone na danych, do obejrzenia w Studio)
- **at = { x = -205, z = -560 }, rot = 230**, podłoże y = 11: dokładnie na dzisiejszym kąpielisku dzików (`SITES.wallow`),
  wejście na południowy wschód, w stronę leśnej ścieżki. Mapa = (−205 + 0.643·bx − 0.766·by, −560 − 0.766·bx − 0.643·by).
- Tło renderów to prawdziwy teren gry próbkowany w tym miejscu.
- Punkty: polana (0, −24) r 15 → (−187, −545); brama (0, −44) → (−171, −532); próg (0, −66) → (−154, −518); Dziadek Dąb
  (−2, 21) → (−222, −572); kąpielisko (33, −9) → (−177, −579); nora (−34, −11) → (−218, −527).
- Proponowany wpis obozu:
  - `sites = { "wallow" }`, nowy krąg `avoid` { x = −205, z = −560, r = 80 };
  - `camp = { area = "meadows_oldforest", kind = "boar", plaza = { { 0, -24, 15 } }, gate = { 0, -44 }, door = { 0, -66 } }`;
  - `clear = 80`; w `Data/MeadowsGrounds.meadows_oldforest` grupa obozowa `boar` na polanie (dx 18, dz 15 od `wallow`).
- Odległości od środka modelu: kryjówka `meadows_poacherspen` 204 (r 22, luz ponad 100), `logpile_4` 101, `logpile_3` 135,
  ruiny wieży 188 (krąg r 32) i `tower_crest` 180, przybycie do obszaru (−23, −376) 259. Leśna ścieżka, strumień leśny,
  drwal (104, −452), punkty odrodzenia, jaskinie i inne modele są jeszcze dalej.
- Dojście: dziś od ścieżki idzie się przez las. Proponowana dróżka (szer. 8, `Ground`): (14, −443) → (−45, −447) →
  (−110, −485) → (−154, −518); omija krąg kryjówki o co najmniej 11, a strumień o 13, spadki łagodne (6,4 → 12).
- `build.py` sprawdza promieniami: polana i droga wejścia są płaskie i puste do 14 w górę, łuk w pniu drożny na 8,5, wszystkie
  8 podejść drożne na wysokość 8.

### Co zastępuje
- `replacesBuilds = { "BoarWallow", "FallenTree_1", "Rocks_forest_7", "Ground_rooting_meadows_oldforest_4",
  "Ground_rooting_meadows_oldforest_6", "Ground_rooting_meadows_oldforest_7" }`: proceduralne kąpielisko z
  `Logic/MeadowsGen/Landmarks.luau` (`wallow`) oraz bruzdy i kłoda z `Grounds.luau` (`rooting`) w obrysie. Numery scen mogą się
  przesunąć po dodaniu kręgu `avoid`, więc sprawdzić po nim.
- W obrysie leżą też grupa potworów `meadows_oldforest_3` (−233, −581) i krzak `bush_nightshade` (−163, −595): krąg `avoid`
  powinien je przenieść, potem przejrzeć liczbę grup w obszarze.
- `patches`: plama `Mud` r 18 przy `sites.wallow` do usunięcia albo przesunięcia na (−177, −579).
- `fallenOak`, `acorns`, pozostałe `rooting` i drwal zostają: rozrzucają ten sam motyw po całym Starym Lesie.

## Teren
- Dziś teren w obrysie ma 7,3–13,1. Potrzebne wyrównanie: `pads = { { x = 0, y = 0, rIn = 70, rOut = 92, h = -0.4, material = "Grass" } }`
  (tuż pod modelem, który ma własną ziemię). Model ma skałki u siebie, **nowych wzgórz nie trzeba**.
- Wycięcia `holes`: kąpielisko { x = 33, y = −9, rx = 17, ry = 15, depth = 3 }, strumień i staw { x = 38, y = 14, rx = 6, ry = 12, depth = 2 },
  odpływ { x = 55, y = −14, rx = 12, ry = 4, depth = 3.5 }.
- `grunt_*` potrzebują kolizji z siatki (albo pudeł z list `KN` i `WAYS` w `build.py`).
- Test „camp” mierzący płaskość terenu przejdzie na wyrównanym placu; wysokie skałki to model, nie teren.

## Kolizje / rozgrywka
- Kolizja: ziemia, bloki klifów, pień Dziadka (dwie połówki obok łuku x ±7, powyżej 13,5 walec r 9), wielkie korzenie,
  9 hub-stopni (płaskie dyski; skoki po ok. 2 studach, pierwszy na wysokości 7 z grzbietu prawego korzenia), korzenie-mosty i
  kłody (płaski wierzch), pnie dębów (walce r 2.3), bryła nory z wolnym otworem 9 × 6, sąg i pieniek.
- Bez kolizji: korony, konary, paprocie, dzwonki, krzaki, żołędzie, grudy i bruzdy, gniazda, rysy, drobne korzenie.
- Błoto `woda_b`: tafla na −0.95, najgłębiej ok. 1 studa; można dać lekkie spowolnienie. Dziupla sowy to miejsce na skrytkę.
- Bez krwi i kości, bez symboli religijnych; nic nie wisi, korzenie nory celowo się nie krzyżują.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Dębowy Las, Ostoja Dzików v01 (Blender, 28 674 trójkąty, 24 obiekty, obrys 143 × 142 st., Dziadek Dąb
  75 st., skałki do 31 st.), montaż `art/zespol/swiat/debowy-las/v01_montaz.png`.
