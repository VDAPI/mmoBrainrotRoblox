# okna (miasto R26, v1): okna bez krzyży, żuraw bez sylwetki szubienicy

Pliki do importu (nazwy z gry, mają znacznik `<nazwa>__ref`; siatki, materiały, pivot i pudełko całości jak dotąd):

| GLB | źródło (wersja) | siatki | trójkąty przed → po |
|---|---|---|---|
| `city_patrician_lt_01` | `dom-patrycjusza/build.py --ver v4`, potem `lzejsze/domy.py patrycjusz` | 10 | 3294 → 3268 |
| `city_corner_lt_01` | jw., `domy.py narozny` | 10 | 2484 → 2466 |
| `city_cathedral_01` | `swiatynia/build.py --variant A --version v04` | 39 | 34924 → 34456 (runda 2: bez zmian) |
| `city_quay_crane_01` | `nabrzeze/build.py --variant 8` | 16 | 1266 → 2500 |
| `city_tavern_01` | `karczma/build.py` (v03) | 61 | 23705 → 23613 |
| `city_pawnshop_01` | `lombard/build.py --variant A3` | 65 | 14870 → 14484 |
| `city_townhouse_2f_lt_01` | `kamienice/build.py v4`, potem `lzejsze/domy.py 2f` | 11 | 1886 → 1873 |

Pakowanie: `okna/pakuj.py <zbudowany.glb> <nazwa z gry>`. Porównanie liczbowe: `okna/porownaj_glb.py stary.glb nowy.glb`.
Stare wersje odbudowane tymi samymi skryptami wyszły identyczne z plikami z gry. Źródła katedry i karczmy pochodzą
z gałęzi `swiatynia-v1` i `karczma-v2` (nie było ich na main).

## Zmiany
- Patrycjusz, narożny: dwa pionowe słupki w oknach od 1,6 szerokości, węższe bez słupka, zero poprzeczek.
- Katedra: dwa słupki do łuku, sześcioboczne oczko między nimi, bez poprzeczek; bez ciemnego zacieku pod parapetami
  (to on wyglądał jak wystający słupek).
- Żuraw: domek na kamiennej podmurówce, koło deptakowe w otwartych bokach, podwójny wysięgnik na dwóch zastrzałach,
  siatka z trzema beczkami na podwójnej linie. Pudełko i miejsce latarni jak w v7.
- Karczma: okna i lukarny na dwa słupki; daszki lukarn były obrócone odwrotnie i krzyżowały się w X; zastrzały pod
  oknami frontu już się nie krzyżują.
- Lombard: pusta lina z kadru 04 należy do niego (`city_pawnshop_01`), nie do karczmy. Lina i skrzynia zdjęte, okna na
  dwa słupki, belki i tynk szczytów nie są już wywrócone na lewą stronę (front szczytu był przezroczysty).

## Dla integracji
- `Data/Kit` (wysokość, kotwica) i kolory: bez zmian.
- `Logic/TownGen/Quays`, `crane`: bryły zastępcze i kolizja opisują stary słup. Propozycja (układ `m(x0, x1, z0, z1, y0, y1)`):
  podmurówka `m(-2, 2.1, -4.85, 1.35, -0.5, 2.05)`, domek nad nią `m(-1.9, 2, -4.75, 1.25, 2.05, 6.35)`; bez słupa.
  Wysięgnik nadal bez kolizji. Bez tej zmiany gracz wejdzie w ściany domku. `lamp` zostaje.
- `tools/kit/town_models.py`: etykiety wersji (`dom-patrycjusza v4`, `nabrzeze v8_zuraw`, `swiatynia v04`, `karczma v03`,
  `lombard vA3`).

## Runda 2 (v2)
- Katedra: słupki kończą się na granicy ciepłego szkła, sześcioboczne oczko samo w błękitnym polu, na osi okna.
- Lombard: bez wyciągu (belka, wspornik, koło); po jednym zastrzale na pole na bokach i z tyłu (parter i piętro), szeroka
  tylna ściana dostała dwa słupki. Siatki `dach_drewno_jasne` i `dach_lina` zostają: deska i zwój liny na parapecie
  okna szczytu.
- Kamienica 2p: lukarna bez środkowego słupka, wąskie ościeża przy oknach, szczytowe okienko w jednym kawałku.
  `city_townhouse_3f_lt_01` i `city_townhouse_narrow_lt_01` nie mają takiego krzyża: odbudowane wyszły identyczne co do
  bajtu, plików nie ma w folderze.
- Belki odwrócone na lewą stronę: 24 modele poniżej, przepis `okna/belki.sh` (`build.py --beams-ok`, potem
  `tools/kit/town_models.py`; stare modele tą samą drogą = pliki z gry). Same obrócone ściany: nazwy, pudełka, pivot,
  kolory (`Data/KitColors`) i liczba trójkątów bez zmian. Przy okazji: burty barki, liny (tak samo odwrócone) i jasne pola
  na deskach drogowskazu, których gra nie pokazywała.
- Bez odwróconych belek, nie ruszane: `city_quay_stairs_01`, `city_street_bench_01`, `city_street_postercolumn_01`,
  `city_garden_flowerbed_01`, `city_garden_hedge_01` / `_lt_01`.
- Sprawdzanie: `sprawdz_belki.py` (bryły na lewej stronie), `roznica_scian.py` (ile ścian obrócono), `plecy.py` (ile
  promieni z oczu gracza trafia w tył ściany).

| GLB | trójkąty przed = po (bez znacznika) | obrócone |
|---|---|---|
| `city_fill_drewno` | 1208 | 236 |
| `city_fill_golebnik` | 796 | 120 |
| `city_fill_kurnik` | 1381 | 724 |
| `city_fill_ogrodek` | 1494 | 612 |
| `city_fill_pranie` | 1018 | 284 |
| `city_fill_studnia` | 753 | 172 |
| `city_fill_warsztat` | 1028 | 656 |
| `city_fill_woz` | 1210 | 688 |
| `city_garden_appletree_01` | 1776 | 48 |
| `city_garden_beds_01` | 1990 | 12 |
| `city_garden_compost_01` | 899 | 128 |
| `city_garden_pergola_01` | 1820 | 380 |
| `city_quay_barge_01` | 1542 | 832 |
| `city_quay_bollards_01` | 1421 | 548 |
| `city_quay_pier_01` | 2000 | 456 |
| `city_stallsign_backpack_01` | 1142 | 84 |
| `city_stallsign_barber_01` | 1176 | 144 |
| `city_stallsign_fish_01` | 1176 | 156 |
| `city_stallsign_purse_01` | 1140 | 84 |
| `city_street_peddlercart_01` | 1215 | 316 |
| `city_street_rainbarrels_01` | 1048 | 340 |
| `city_street_signpost_01` | 404 | 104 |
| `city_street_trough_01` | 348 | 160 |
| `city_street_well_01` | 1218 | 204 |

## Zostało
- Żywopłot (`city_garden_hedge_lt_01`): rant darni u dołu odwrócony (nie z `beam()`), nie ruszany.

## Runda 3 (v3, R26): poprawki krytyka
| GLB | źródło | trójkąty przed → po (bez znacznika) |
|---|---|---|
| `city_cathedral_01` | `swiatynia/build.py --variant A --version v04`, `pakuj.py` | 34456 → 35309 |
| `city_street_trough_01` | `belki.sh` (`meble-ulic` v3) | 348 → 357 |
| `city_fill_woz` | `belki.sh` (`zapelniacze` v3) | 1210 → 1186 |
| `city_townhouse_3f_lt_01` (ten stoi w grze) | `kamienice/build.py v5`, `lzejsze/domy.py 3f`, `pakuj.py` | 2379 → 2382 |

Pudełko całości, pivot i nazwy siatek bez zmian we wszystkich czterech.
- Katedra (34 okna z zewnątrz): sześcioboczne oczko oparte wierzchołkiem i ramionami o łuk okna, pod nim dwa słupki i dwa
  boczne ostrołuki; ciepłe szkło idzie za łukami, bez prostej granicy. Od środka tylko dwa słupki (budżet).
- **Do kodu:** `Data/Town/Models/city_cathedral_01.luau`, `["swiatynia_szklo_blekit"]`: `#405E96` → `#26385A` (-40%). Ta sama
  siatka to tło rozety, więc i ono ciemnieje.
- Koryto: bez słupów, belki i wiszących kółek; dwa kółka na skoblach leżą na czole koryta, stara deska na wiadra pod pompą
  (siatka `drewno_stare`), ziemia dookoła koryta z brzegiem schodzącym do gruntu.
- Wóz: dwa źdźbła nad sianem usunięte, pozostałe zaczynają się w sianie; kopa wyższa, do wysokości dawnego źdźbła, bo gra
  skaluje wóz po wysokości.
- Kamienica 3p: bez belki, liny i haka; dach nad drzwiami strychu kończy się szpicem o tym samym wysięgu (Kit liczy
  kotwicę z pudełka). Okna szczytów i tyłu 3p oraz `city_townhouse_narrow_lt_01` sprawdzone: same pionowe słupki, bez krzyży;
  wąska bez zmian.
- `sprawdz_belki.py` liczy w katedrze 19 płatów szkła jako odwrócone: to płaskie arkusze bez objętości, stoją dobrze.

## Runda 4 (v4, R26): siano na wozie
- Tylko `city_fill_woz` (`belki.sh`, `zapelniacze` v3): 1186 → 1228 trójkątów bez znacznika. Pudełko (−0,223..5,343), pivot,
  nazwy siatek, materiały i kolory bez zmian; ruszone tylko `woz_siano_jasne` i `woz_slomka_jasna`.
- Cztery spłaszczone, zachodzące kopki leżą na dnie wozu (dawna bryła wisiała nad deskami), środkowa w jaśniejszej słomie; miękkie
  cieniowanie. Wierzch najwyższej kopki = dawna wysokość.
- 12 kęp zaczyna się w sianie: 8 zwisa przez burty, 4 przez końce. Na ziemi dwa niskie placki z brzegiem schodzącym pod grunt
  do dawnego najniższego punktu (gra liczy skalę z całej wysokości).
- `sprawdz_belki.py` liczy 12 płatów jako odwrócone: to spodnie strony kęp, tak mają stać.
- Gołębnik, warsztat i kurnik z tego samego skryptu wychodzą identyczne co do bajtu.
- **Propozycja koloru** (`Data/KitColors`, niekonieczna): `woz_siano_jasne` `#C8AB60` → `#B09A62`, `woz_slomka_jasna` `#D4BA72` → `#C0AB74`,
  gdyby siano w grze nadal wyglądało złoto. Rendery pokazują obecne kolory.

## Runda 5 (v5, R26): siano od nowa, kryształy Mostu Maga
- `city_fill_woz` (`belki.sh`, `zapelniacze` v3): 1228 → 1982 trójkąty bez znacznika (limit 2000). Pudełko, pivot, nazwy siatek i
  materiałów bez zmian. Jedna nierówna kopa w postrzępionych warstwach, płaskie cieniowanie; źdźbła na stokach, 8 kęp ponad obrys,
  12 pęków przez burty i końce (0,35–0,95, różne kąty); 5 garści na ziemi; dyszle zagięte w dół, końce leżą na gruncie.
- **Do kodu:** `Data/KitColors` `city_fill_woz`: `woz_siano_jasne` `#B09A62`, `woz_slomka_jasna` `#C0AB74` (te same kolory są już w GLB).
- `city_bridge_mage_02.glb`: Most Maga v5 pod nazwą z gry, opis w `../most-maga/WPISY.md`.
- Gołębnik, warsztat i kurnik z tego samego skryptu wychodzą identyczne co do bajtu.
- Rendery: `render_v5.py` (dzień / wieczór, postać 5 studów, Neon jak w grze: płaski kolor bez cieniowania).

## R38 (2026-12-25): bryły na lewej stronie w reszcie miasta
- `odwroc.py OUT a.glb …` obraca w gotowym GLB zamknięte bryły o ujemnej objętości i belki bez końców (nazwy siatek, pudełko i
  pivot bez zmian). Obrócone 16 modeli: bramy 03 i 04, wartownia, skryptorium, Plac Próby, wartownia i schody na murze, baszta 04,
  stajnia, młyn, most młyński, Sala Sław, Iglica, herold, Stół Wojenny, warsztat. Po przebudowie z `build.py` puść go znowu.
- `baszta-schody/build.py`: rzędy gontu na daszku wartowni szły pod złym kątem (z góry dach był dziurawy), poprawiony znak kąta.
- `swiatynia/build.py --version v05`: posągi z twarzą, taras bez ciemnych płyt i bez płyt w poprzek promieni.
