# Wpisy do plików wspólnych: swiat.oboz-bandytow v03

v03 zastępuje v02 po przeglądzie krytyków z 2026-12-24 (72 pkt: rekwizyty za duże przy skali 1,55, pusty środek, Elita za
palisadą, czerwone strzępy jak krew). Pliki i rendery v01 i v02 zostają; skrypt v02 jest w historii gita tego pliku.

## Co się zmieniło
- **Skala rekwizytów.** Gra stawia model w skali 1,55, więc gracz (5 st.) ma tu 3,23 j. W grze: beczka 3,0 st., skrzynia 2,4,
  siedzisko tronu 2,2, wejście do namiotu 5,5, do pawilonu herszta 7, klatka 7,3 z kupcem 5, koń 5 w kłębie, płot 4,3.
- **Środek.** Na placu leży tylko płaska płachta bandy (maska), wokół niej: stoły do liczenia łupów pod straganową markizą,
  skarb, wóz rozbierany na części, ognisko z kłodami, beczki piwa, beczka do kości, kamień szlifierski, tarcze ze słomy.
- **Dziedziniec Elity.** Palisada biegnie dalej wokół koła (−36, −36): wylot na stronę traktu (x −18, y −38,8…−27,2, dwa słupy
  i proporczyki) i furta w palisadzie do obozu (x −33…−22,6). Łupy pod długą markizą, sterta kół,
  włócznie, stół z mapą zasadzek.
- **Namioty otwarte**, w środku posłania; w pawilonie herszta dywan, łóżko, skrzynia i latarnia, można wejść.
- **Znak bandy**: jasna twarz w czarnej masce na granatowym płótnie zamiast skrzyżowanych sztyletów. Chorągwie są
  przywiązane bokiem do słupów (bez poprzeczek), latarnie do słupów (nic nie zwisa z ramienia), kukła z poprzeczką i miecze
  z jelcami zniknęły, zapory mają kły w jedną stronę. Jabłka są zielone, dywany śliwkowe, płótna niebieskie, morskie, musztardowe.

## Druga runda (2026-12-25, krytyk: 80 pkt, „wesoły jarmark, nie groźny obóz”)
- **Płótna.** Czerwone pasy ma tylko namiot herszta, w przygaszonych barwach i z łatami. Spłowiałe pasy zostały na dwóch
  kradzionych markizach (stoły z łupami, stragan). Namioty, stajnia, dach czatowni i markiza na dziedzińcu są z brudnego płótna,
  skór albo ciemnego sukna, z łatami i postrzępionym brzegiem. Z czterech sznurów proporczyków został jeden, ze szmat, nad furtą.
- **Siedzisko Elity.** Podest z desek 1,7 st. ze stopniem wyciętym w przodzie (koło zostaje wolne), oparcie z desek trzech wozów,
  tarcze, wachlarz włóczni i poroże, dwie misy z ogniem, dwie chorągwie z maską po 19 st. Widać je z wylotu i z furty.
- **Podłogi.** Koleiny z traktu przez bramę do rozbieranego wozu i na dziedziniec, wydeptane błoto, słoma, deski. Każda
  płaszczyzna leży 0,1 j. nad ziemią gry (0,17 tam, gdzie ziemia jest wyższa), a jej skośny brzeg wchodzi pod ziemię, więc nic nie migocze. Bez kolizji.
- **Wysokość.** Na wschód od bramy pomost bojowy: pokład na 8 st., drabina od wschodu, przedpiersie z pali i kolczastych tarcz
  nad palisadą, dach ze skór, chorągiew na 23 st. Pod nim stojak z bronią (przeniesiony z x 21). Przed nim barykada z burty
  wozu, skrzyń i zaostrzonych pali; kolczaste tarcze też na słupach bramy i na palisadzie.
- **Markiza herszta.** Tylny brzeg jest węższy i leży na dachu tuż nad okapem, boki mają krokwie: narożnik już nie wystaje.

## Trzecia runda (2026-12-25, krytyk: 82 pkt)
- **Pochodnia** z osi bramy (6,4, −11,8) stoi teraz pod palisadą, na zachód od bramy: (−1,4, −16,6), razem ze światłem.
- **Namiot herszta.** Kremowe pasy są brudną ochrą (nowy klucz `p_ochra`), a na dachu od strony bramy leżą zszyte ciemne
  skóry z łatami, postrzępione u dołu, z liną wzdłuż górnego brzegu.
- **Podłogi.** Błoto: dwa odcienie bliskie ziemi, jeden na drugim, łamane obrysy, więcej słomy. Koleiny węższe, nierówne, przerywane.
- **Zachodni brzeg placu.** Sterta skrzyń pod siatką (−18,4, 11,4), 10 st. w grze, i słup z tarczami pokonanych strażników
  (−12,6, 6,2), 17 st., bez poprzeczki. Oba poza wolnym kołem i poza drogą z placu do Elity.
- Ścianki leżące spodem na ziemi i pod ramami skrzyń są usunięte (nie widać ich), stąd miejsce w limicie trójkątów.

## Kit / import
- `v03.glb` (Y w górę), 31 962 trójkątów, 24 obiekty `oboz_<element>` (największy `dziedziniec` ok. 3,4 tys.) i znacznik
  `world_bandit_camp_01__ref`: `palisada`, `palisada_dziedzinca`, `brama`, `czatownia`, `woz`, `ladunek`, `woz2`,
  `woz_rozbierany`, `namiot_herszta`, `namioty`, `ognisko`, `ognisko2`, `tablica`, `klatka`, `lupy`, `sortownia`, `dziedziniec`,
  `stragan`, `stojak`, `drobiazgi`, `zagroda`, `podest` (pomost bojowy), `barykada`, `podloga`.
- Nowe klucze materiałów: `plotno2`, `p_ochra`, `skora3`, `skora_c`, `bloto`, `bloto2`, `sloma`, `rog`; przygaszone barwy `p_*`, `tarcza`,
  `woz_farba`, `woz_kolo`.
- Nazwa w grze bez zmian: `world_bandit_camp_01`. Te same klucze materiałów co w v02, nowe barwy: `sztandar` #2F2B3D,
  `dywan` i `pieczec` #51406B, `jablko` #9DB04A, `woz2_farba` #5C6B3A, `kupiec_czapka` #5B3A6E.
- Początek, zwrot i wysokość podstawy jak w v02. Obrys x −57…64, y −53…41.

## Dane miejsca
- `Data/WorldModels` (`bandit_camp`): bez zmian (skala, pady, `plaza`, `gate`, `door`, `elite`).
- `Data/WorldModels/Dressing`: cztery ozdoby przestawione, bo stały tam, gdzie teraz jest mur i stoły.
- Kolizje i światła: `tools/kit/world_models.py` (`bandit_solids`, wpis `world_bandit_camp_01`).

## Rozgrywka
- Klatka w tym samym miejscu (−16, −6, obrót 0,3), drzwi = prawa połowa frontu z kłódką. Kupiec: funkcja `merchant()`.
- Tron herszta (2,75, 19,1) po prawej od wejścia do pawilonu; siedzisko kapitana na podeście dziedzińca (−48,4, −44,4), pokład 1,1 j.
- Wejścia: brama x 1,6…12,4 na y −18; wyłom na wschodzie y 1…9,8; furta i wylot dziedzińca; tył otwarty.
- Drabina czatowni bez zmian. Druga drabina: (21,65, −15,15), na pokład pomostu 5,2 j. (x 13,4…20,6, y −17,3…−13,4); z tyłu pokładu
  można zeskoczyć na wschód od x 17,3.
