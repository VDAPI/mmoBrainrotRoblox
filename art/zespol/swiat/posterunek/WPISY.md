# Wpisy do plików wspólnych: swiat.posterunek v03

## v03 (2026-12-26): poprawki po krytyce i osobny wygląd czterech krain
Nazwy części, ich początki, obroty, miejsca i prześwit bramy (16 × 14) bez zmian.

- **Stajnia**: szczelina w ścianie szczytowej zamknięta (belka oczepowa na obu końcach). Tak samo zamknięte prześwity między
  belkami nad bramą, między palami i na zgięciach podmurówki.
- **Wieża**: drabina stoi obok godła i świecącej szczeliny, a w poręczy jest wejście na jej wysokości.
- **Strona przełęczy**: chorągwie na obu skrzydłach, skrzynie, beczka i worki, ława.
- **Wóz**: bruk bez krawężnika, z płytami schodzącymi w ziemię i pochylnią na obu końcach. Wierzch leży 1,2 nad zerem części,
  tuż nad najwyższym gruntem pod kołami (sprawdzone na wszystkich 11 postojach). Uprząż: postronki idą do orczyka, jarzmo leży
  pod szyjami, konie stoją przywiązane do dwóch słupków.
- **Obozowisko**: słup z latarnią stoi obok ogniska, nie przed nim.
- **Druga runda krytyki:** derka konia okrywa grzbiet i boki w jednym kawałku, 0,13 na zewnątrz ciała, a postronki idą po niej. Koło na daszku tablicy leży
  całe na łupkach; śnieg i piasek je omijają. Piasek na dachach to cienkie kliny przy kalenicy i w koszach lukarn. W Rybackiej Przystani i Osadzie
  Młyńskiej bruk otacza ziemny nasyp (`pads` w `Data/WorldModels`).
- 30 302 trójkąty, 126 siatek, 16 świateł (największa siatka poniżej 20 000).

### Wygląd krain (`looks` w `Data/WorldModels`)
| kraina | wygląd | co dochodzi |
|---|---|---|
| Frostpeak | `mroz` | śnieg na dachach i murach, sople, zaspy |
| Popielne Pustkowia | `piach` | zaspy piasku, proporczyki, dzbany, żagiel nad korytem |
| Wybrzeże | `morze` | sieci, pływaki, liny, kotwica |
| Duskwood | `las` | mech, bluszcz, paprocie, dodatkowe latarnie |

- Przemalowanie dachu, płótna itd. jest w kodzie (`looks[..].colors`) i działa bez nowego pliku. Łąki noszą zestaw podstawowy.
- Dodatki są w drugim pliku, `world_outpost_lands_01` (`krainy.py` → `krainy.glb`): 19 082 trójkąty, 98 siatek, z czego jedna
  kraina używa 3 974–6 176. Gra stawia tylko części `<wygląd>_<część>` swojej krainy, dokładnie na części głównej (`over`),
  więc nie ma ani siatek, ani kolizji innej krainy. Śnieg, piasek i sieci nie mają kolizji.
- Zagłębienie poszczególnych części: `SetPiece.sink`, liczone z gruntu pod kołami i paleniskiem. Na Łąkach, w Duskwood
  i na Wybrzeżu jest też wyrównany grunt pod obozowiskiem.
- Boki bruku nie mają pochylni w kolizjach (jeden stopień 1,2): w Rybackiej Przystani i Osadzie Młyńskiej woźnica stoi tuż obok.

Podgląd: `lune run tools/world_audit.luau <mapa> only=outpost terrain=<katalog> wide=60`, potem
`tools/swiat/podglad_posterunku.py` (`--postoje` = sześć miejsc z samym wozem, `--bez-krain` = bez dodatków).
Obrazy `v03_gracz_<kraina>.jpg` i `v03_gracz_postoje.jpg`.

---

## v02 (2026-12-26): przebudowa całego zestawu
v01 (17 grudnia) oceniona oczami gracza w pięciu krainach: jednolicie brązowa brama z desek, bez znaku i światła od strony
przełęczy (stamtąd gracz widzi ją pierwszy raz), stajnia jak szopa, ognisko prawie niewidoczne z drogi, a na zboczach
skrzynie, drewno i koła wozu tonęły w ziemi. Nazwy części, ich początki, obroty i miejsca w `OUTPOST_PIECES` **bez zmian**.

- **Brama** (`brama`): kamienne filary, oświetlona izba nad drogą z wielkim złotym kołem, obie strony wykończone; wieża z latarnią
  szlaku (47 st.), na pomost wchodzi się po drabinie; palisada na kamiennej podmurówce, słupy z lampami, drewutnia, towary.
  Prześwit 18,4 między filarami (16,4 między otwartymi skrzydłami), 15,6 wysoki; gra wymaga 16 × 14.
- **Wóz** (`woz`): ten sam wóz i konie, teraz na brukowanym postoju, więc koła nie toną w trawie. Tak samo w sześciu osadach,
  gdzie z zestawu stoi tylko wóz. Postój jest wąski (8,3), bo woźnica stoi tuż obok.
- **Stajnia** (`stajnia`): dwa boksy (w jednym koń), strych z sianem, izba woźnicy z kominem; oświetlony szczyt patrzy na wóz.
- **Tablica, drogowskaz**: większe, na kamieniu, pod łupkiem. **Ognisko**: murowane palenisko, ławy, pasiasty daszek ze stołem
  i posłaniem, latarnia przy drodze.
- **Kolory** wspólne dla wszystkich krain: szary kamień, ciemny dąb, jasny tynk, niebieskawy łupek, karmazyn, złote koło.
- Każda stopa schodzi 1,5–2,6 pod zero części, a podłogi leżą ok. 1,3 nad nim: gra stawia część na najniższym punkcie gruntu.
- 29 125 trójkątów (było 16 466), 125 siatek (było 89), 16 świateł. To więcej niż v01, ale pod limitem 30 000.
- Dane: kolizje w `PIECES` (`tools/kit/world_models.py`); w `Data/WorldModels` jeden `pad` pod stajnią na Łąkach (zbocze zakrywało
  jej podłogę); w `tests/worldmodels.spec` nowy punkt pomostu wieży (17,4 zamiast 15,6).
- Podgląd: `tools/swiat/podglad_posterunku.py`, obrazy `v02_gracz_<kraina>.jpg`.

---

# v01 (poprzednia wersja; liczby i kolory poniżej już nie obowiązują)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 16 466 trójkątów (limit 18k), 7 osobnych obiektów, każdy z początkiem
  u własnej stopy (środek obrysu, dół), żeby gra mogła je układać dowolnie. Jeden zestaw na każdy posterunek
  (Posterunek Wąwozu, Osada Leśna, Oaza Karawan, Obóz Traperów, Schronisko …); nic nie jest przypisane do krainy,
  jedyny znak to rzeźbione koło wozu (znak sieci wozów).
  | obiekt (propozycja nazwy kitu) | trójkąty | obrys x × z (gra) × wys. |
  |---|---|---|
  | `posterunek_brama` → `outpost_gate_01` | 4 052 | 72.7 × 18.3 × 31.4 (z chorągiewką) |
  | `posterunek_woz` → `outpost_wagon_01` (wóz + 2 konie + koniowiąz) | 5 400 | 19.4 × 23.4 × 10.0 |
  | `posterunek_stajnia` → `outpost_stable_01` | 1 804 | ok. 16 × 10 × 13.3 (przed obrotem 45°) |
  | `posterunek_tablica` → `outpost_board_01` | 808 | 6.8 × 2.2 × 9.9 |
  | `posterunek_drogowskaz` → `outpost_signpost_01` | 346 | 5 × 6 × 11.3 |
  | `posterunek_ognisko` → `outpost_campfire_01` | 1 288 | 10.7 × 9.0 × 3.7 |
  | `posterunek_rekwizyty` → `outpost_props_01` (beczki, skrzynie, worki, stos drewna, pieniek z siekierą, słup latarni) | 2 768 | rozrzucone po placu |
  `rekwizyty` ma początek w (0, 0, 0) układu bramy; najlepiej rozbić go w Studio na pojedyncze grupy.
- Brama: początek = środek drogi pod bramą; front (od strony podejścia) patrzy w −Z gry (Blender −Y). Układ
  pokazany na renderach: `LAYOUT` w `build.py` (wóz 35°, stajnia 45°, tablica −35°).
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`). Nowe względem wieży: `pal` #77553A, `pal2` #664630
  (pale palisady), `stare` #7E6A55 (szare deski), `plotno` #DCD0B2, `plotno2` #BFAF8C, `kolo` #5C3B24, `czerwien`
  #8C3A2A, `kon1` #8A5232 (gniady), `kon2` #A8A096 (siwy), `kon1g` #2E2019, `kon2g` #3E3832, `kopyto` #3A332C,
  `biel` #ECE6DA (szczotki pęcin, strzałka), `skora` #4A2A1E, `koc` #2F4652, `siano` #D2B060, `siano2` #B8954A,
  `worek` #B9A27A, `papier` #E8DEC4, `woda` #3E6F7A, `popiol` #3A3533.
- Neon: `ogien` (latarnie), `plomien` #FF7A1F i `zar` #FF5A10 (ognisko).
- Światła PointLight #FFA857 (Blender (x, y, z) → gra (x, z, −y)), wg układu z renderów: latarnie bramy (±10.6, −2.5,
  9.7) zasięg 20; pod czatownią (−16.6, −0.5, 12.6); słup przy drodze (7.5, −24, 6.9); wóz (−13.1, −28.7, 7.3);
  stajnia (−23.1, −11.6, 5.7); drogowskaz (13.1, −40.7, 8.4), zasięg 14–18; ognisko (17, −20, 1.8) zasięg 30,
  pomarańczowe #FF9950, może migotać. Po przestawieniu obiektu światło idzie z nim (lista `LIGHTS` w `build.py`).

## Kolizje (programista / teren)
- Przejazd bramy: cokoły słupów x ±9.2 → 18.4 szer.; słupy x ±9.6; nic poniżej 14.2 w świetle przejazdu (tablica
  z kołem 14.4–17.2, nadproże 16), zastrzały schodzą do 13.6 tylko przy samych słupach. Skrzydła otwarte za bramą
  (x ±8.7, y gry 1…10) → 17.3 szer. za bramą.
- Pudełka: słupy 2×2×21 (x ±9.6…±11.6); palisada pas 1.6 gr. od x ±11.2 do ±36 (końce zagięte ku podejściu do
  −5.4); czatownia 8×8×28 (środek x −16.6, y Blendera 3.6); stajnia, wóz, tablica, drogowskaz — proste pudełka
  z obrysów wyżej. Konie, liny, latarnie, płomienie bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R05: posterunek z wozem v01 (Blender, 16 466 trójkątów, 7 obiektów), czeka na krytyka i kartę;
  montaż `zespol/swiat/R05/posterunek/v01_montaz.png`.
