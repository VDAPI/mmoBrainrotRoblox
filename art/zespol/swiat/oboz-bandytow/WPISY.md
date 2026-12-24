# Wpisy do plików wspólnych: swiat.oboz-bandytow v03

v03 zastępuje v02 po przeglądzie krytyków z 2026-12-24 (72 pkt: rekwizyty za duże przy skali 1,55, pusty środek, Elita za
palisadą, czerwone strzępy jak krew). Pliki i rendery v01 i v02 zostają; skrypt v02 jest w historii gita tego pliku.

## Co się zmieniło
- **Skala rekwizytów.** Gra stawia model w skali 1,55, więc gracz (5 st.) ma tu 3,23 j. W grze: beczka 3,0 st., skrzynia 2,4,
  siedzisko tronu 2,2, wejście do namiotu 5,5, do pawilonu herszta 7, klatka 7,3 z kupcem 5, koń 5 w kłębie, płot 4,3.
- **Środek.** Na placu leży tylko płaska płachta bandy (maska), wokół niej: stoły do liczenia łupów pod straganową markizą,
  skarb, wóz rozbierany na części, ognisko z kłodami, beczki piwa, beczka do kości, kamień szlifierski, tarcze ze słomy.
- **Dziedziniec Elity.** Palisada biegnie dalej wokół koła (−36, −36): wylot na stronę traktu (x −18, y −38,8…−27,2, dwa słupy
  i proporczyki) i furta w palisadzie do obozu (x −33…−22,6). Siedzisko z koła wozu, łupy pod długą markizą, sterta kół,
  włócznie, stół z mapą zasadzek.
- **Namioty otwarte**, w środku posłania; w pawilonie herszta dywan, łóżko, skrzynia i latarnia, można wejść.
- **Znak bandy**: jasna twarz w czarnej masce na granatowym płótnie zamiast skrzyżowanych sztyletów. Chorągwie są
  przywiązane bokiem do słupów (bez poprzeczek), latarnie do słupów (nic nie zwisa z ramienia), kukła z poprzeczką i miecze
  z jelcami zniknęły, zapory mają kły w jedną stronę. Jabłka są zielone, dywany śliwkowe, płótna niebieskie, morskie, musztardowe.

## Kit / import
- `v03.glb` (Y w górę), 30 973 trójkąty, 21 obiektów `oboz_<element>` (największy `palisada` ok. 3,3 tys.) i znacznik
  `world_bandit_camp_01__ref`: `palisada`, `palisada_dziedzinca`, `brama`, `czatownia`, `woz`, `ladunek`, `woz2`,
  `woz_rozbierany`, `namiot_herszta`, `namioty`, `ognisko`, `ognisko2`, `tablica`, `klatka`, `lupy`, `sortownia`, `dziedziniec`,
  `stragan`, `stojak`, `drobiazgi`, `zagroda`.
- Nazwa w grze bez zmian: `world_bandit_camp_01`. Te same klucze materiałów co w v02, nowe barwy: `sztandar` #2F2B3D,
  `dywan` i `pieczec` #51406B, `jablko` #9DB04A, `woz2_farba` #5C6B3A, `kupiec_czapka` #5B3A6E.
- Początek, zwrot i wysokość podstawy jak w v02. Obrys x −57…64, y −53…41.

## Dane miejsca
- `Data/WorldModels` (`bandit_camp`): bez zmian (skala, pady, `plaza`, `gate`, `door`, `elite`).
- `Data/WorldModels/Dressing`: cztery ozdoby przestawione, bo stały tam, gdzie teraz jest mur i stoły.
- Kolizje i światła: `tools/kit/world_models.py` (`bandit_solids`, wpis `world_bandit_camp_01`).

## Rozgrywka
- Klatka w tym samym miejscu (−16, −6, obrót 0,3), drzwi = prawa połowa frontu z kłódką. Kupiec: funkcja `merchant()`.
- Tron herszta (2,75, 19,1) po prawej od wejścia do pawilonu; siedzisko kapitana na dziedzińcu (−48,4, −44,4).
- Wejścia: brama x 1,6…12,4 na y −18; wyłom na wschodzie y 1…9,8; furta i wylot dziedzińca; tył otwarty.
- Drabina czatowni bez zmian.
