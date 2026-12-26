# Większe miejsca: jak powiększyć model w otwartym świecie

Właściciel (2026-12-23): w wielu miejscach nie ma się gdzie ruszyć ani gdzie zmieścić potworów. Projekt i pliki GLB
zostają bez zmian. Powiększa kod, jedną liczbą.

**Cel dla każdego obozu potworów:** największe wolne koło r ≥ 24, drugie r ≥ 18 rozłączne z pierwszym, przejścia ≥ 10.

## Zasada

- `Data/WorldModels` zapisuje wszystko w studach **sztuki** (Blender). Nie przeliczaj tam niczego ręcznie.
- `Logic/WorldModels.active` (i `camp`, `footprint`, `fishingSpots`, `clearings`, `elites`) oddaje wszystko w studach
  **świata**, już powiększone. Czytający niczego nie mnoży.
- Punkt spisany ze sztuki ręcznie (zwykle w teście): `WorldModels.artPoint(place, x, y)`, w drugą stronę `artLocal`.
- `Data/Terrain`, `Data/Areas`, `tests/fixtures/preparedModels` (`flat`, `bad`, `way`) są w studach świata. Te liczby
  trzeba zmienić samemu.

## Pola umiejscowienia

| Pole | Co robi |
| --- | --- |
| `scale = 1.7` | powiększa siatkę, kolizję, drabiny, światła (zasięg do 60), relief, próbki gruntu, pady, dziury, `clear`, bramę, pokład, łowiska, obóz i części zestawu |
| `fill = { … }` | dodatkowa niewidzialna kolizja w studach sztuki, wpisy jak w `Geo.collide`: rampa przed za wysokim stopniem, skrzynia w dole bez wyjścia |
| `clears = { { x, y, r }, … }` | kilka kół bez drzew i dekoracji zamiast jednego `clear`, dla miejsca o nieregularnym kształcie (Krucze Pole) |
| `keep = { { x, y, r }, … }` | koła wokół litych rzeczy, które omijają stada: `WorldModels.keepOff(id)` w `avoid` obszaru; reszta miejsca zostaje łowiskiem |
| `camp.elite = { x, y, r, variant, kind? }` | wolne koło elity, w studach sztuki |
| `camp.upper = { x, y, r, h }` | druga grupa obszaru na piętrze `h` nad gruntem sztuki (tylko, gdy jest; `h` ujemne: dno niecki) |
| `camp.upperKind = "…"` | gatunek tej drugiej grupy (domyślnie gatunek obozu) |

`variant = "elite"`: jedna Elita więcej (`<id>_elite`). Gatunek obozu albo `kind`, poziom z góry przedziału obszaru,
odrodzenie 180–300 s jak przywódca stada (Elity w jaskiniach 90–150 s). Stoi na swoim miejscu.

`variant = "elite2"`: tu stoi istniejąca kryjówka Elity II tego obszaru, bez nowego potwora. W `Data/Areas/<mapa>`:

```lua
local WorldModels = require("../../Logic/WorldModels")
lairs = {
	WorldModels.hideout("duskwood", "rotting_grove", {
		id = "duskwood_hangedring", nameKey = …, area = …, rot = …, lv = …, elite2 = …, guards = …,
		guardGroups = …, nodes = …, theme = …, -- bez x, z, r: bierze je z camp.elite
	}),
```

`place` ustawia się samo. Generator nie buduje wtedy dekoracji kryjówki, bo jest nią model. Promień kryjówki to 18–26,
większe koło jest przycinane do 26. Nowej Elity II nie dodajemy: gatunek jest Elitą II w jednym miejscu świata.

## Krok po kroku

1. Zmierz (katalog musi istnieć):
   `mkdir -p /tmp/p; lune run tools/world_audit.luau duskwood only=bear_hollow dump=/tmp/p`, potem
   `python3 tools/world_room.py /tmp/p`. W nawiasie kwadratowym są te same punkty w studach sztuki, do przepisania.
2. Wpisz `scale` = większe z 24/r1 i 18/r2, z małym zapasem. Zmierz jeszcze raz.
3. Powiększ teren: koło w `Data/Terrain/<mapa>` (`flats`, `r` × skala), `avoid` w `Data/Areas/<mapa>` (ok. `clear` ×
   skala) i `flat` w `tests/fixtures/preparedModels`. `clear` skaluje się samo.
4. Wpisz `camp.elite` w drugim kole i powiększ `plaza` do tego, co naprawdę wolne. Koła nie mogą na siebie zachodzić.
5. Uruchom audyt z `deep` i popraw: `TRAP` (dół bez wyjścia: `fill`), `STEP` (stopień ponad 2,2, na który teraz trzeba
   skoczyć: `fill` z rampą, jeśli leży na drodze), `FLOATS` (pad pod stopą), `HIT`, `POINT`.
6. Testy: `biggerplaces`, `lairs`, `elite2loot`, `<mapa>`, `areaspawns`, `monsterbudget`, `contracts`, `questbudget`,
   na końcu `worldmodels` (kilkanaście minut) i
   `lune run tools/wikidump.luau` (dane wiki).

## Pułapki

- **Kontrakty.** Większe koło `avoid` przesuwa grupy obszaru, więc zmieniają się kontrakty i sumy w `tests/<mapa>`.
  Uruchom `lune run tools/contracts_gen.luau`, `stylua` na pliku, `lune run tools/quest_budget.luau`. Po połączeniu
  gałęzi zrób to jeszcze raz, nie scalaj tych plików ręcznie.
- **Stopnie i doły rosną ze skalą**, rampy zachowują nachylenie. Skok w sztuce na 4,1 to przy 1,7 już 7,0 (za dużo).
- **Teren się nie skaluje.** Drzewo stojące w sztuce na zboczu obok modelu zawisa w powietrzu (`FLOATS`): daj pad.
- **Tył w zboczu góry** zapada się głębiej (`BURIED`). Na szczytach skał to nie szkodzi, na placu tak.
- **Koło elity musi leżeć na poziomie gruntu** (najwyżej 2,5 od podstawy), nie na tarasie: `biggerplaces` to sprawdza.
- **Brzeg mapy.** Obrys modelu kończy się co najmniej 200 studów od krawędzi kwadratu (`rim`: 100). `bear_hollow`
  trzeba było przesunąć o 3,6 studa. Nowe `at` wpisz też w `SITES` (`Data/Areas`) i w `flats` terenu.
- **Odległości od sąsiadów** (10 studów od innego modelu, drogi, NPC, miejsca zadań) licz od nowa.
- **Testy ze ścieżkami** (`tests/world_<model>.spec`, części `worldmodels.spec`) mają punkty przepisane ze sztuki. Po
  powiększeniu modelu owiń je: `ModelFloor.walk(geo, ModelFloor.art(entry, { … }), od * skala)`. Droga musi przejść dalej.
- **Nie skaluj** ról `hall` (doły wycina `World/TunnelWriter`) i modelu związanego z wejściem do jaskini
  (`cave_cliff`) bez sprawdzenia tunelu: wejście ma stały rozmiar.

## Gawra Czarnych (`bear_hollow`), pierwszy przykład

| | przed | po (skala 1,7) |
| --- | --- | --- |
| rozmiar | 140 × 143 | 237 × 242 |
| największe koło | 19,9 | 33,2 |
| drugie koło | 10,6 | 18,0 |
| wolne wokół środka placu | 18,4 | 32,0 |
| wejście / przejście do elity | 26 / – | 38 / 14 |

Pomiar dotyczy środka ciała, więc wolne miejsce jest o ok. 0,9 studa większe. W drugim kole stoi Elita (Czarny
Niedźwiedź). W Niedźwiedzim Jarze nie ma kryjówki Elity II, więc nic się nie przenosiło.

Od v02 modelu (2026-12-25): największe koło 33,6, miejsce Elity 20,1 (pod gołym niebem, przed otwartym leżem), wejście 44, plac do
elity 30. Ziemię niesie teren (`relief`), `fill` i `pads` są puste.

## Szepczące Łąki

Koła zmierzone środkiem ciała, największe / drugie; „elita” to zmierzone koło jej miejsca.

| miejsce | skala | koła przed | koła po | elita |
| --- | --- | --- | --- | --- |
| `bandit_camp` | 1,55 | 17,0 / 16,1 | 25,0 / 24,1 | Elita (Bandyta) na ogrodzonym dziedzińcu z lewej od bramy (model v03), 21,0 |
| `goblin_camp` | 1,5 | 21,6 / 15,0 | 25,1 / 19,1 (v03) | Elita (Goblin Zwiadowca) w ogrodzonym kręgu przed tronem herszta (model v03), 19,1 |
| `old_oakwood` | 1,25 | 24,7 / 15,0 | 30,8 / 18,4 | Elita II, `meadows_poacherspen`, na polanie, 25,6 |
| `rabbit_glade` | 1,2 | 25,3 / 16,0 | 31,8 / 20,0 (v03) | Elita (Wilk) na dworze przed kopcem Króla Królików (model v03), 19,6 |
| `toad_mire` | 1,15 | 24,4 / 17,0 | 27,2 / 22,4 (v03) | Elita II, `meadows_snarecamp`, w rozdeptanym błocie wśród sprzętu wnykarzy, pod martwą wierzbą (model v03), 22,0 |
| `wolf_den` | 1,5 | 27,5 / 17,5 | 28,8 / 26,1 (v03) | Elita (Wilk) przed wielką jamą, skała przewodnika na skraju koła (model v03), 28,3 |
| `old_quarry` | 1 | 22,0 / 21,0 | 24,2 / 23,2 (v03) | Elita (Kobold Górnik) na dworze sztygara z lewej od wjazdu (model v03), 23,2 |
| `bear_ravine` | 1 | 25,0 / 22,8 | bez zmian | Elita (Niedźwiedź Brunatny) przy potoku, 19,8 |

Kamieniołom nie urósł, bo jego dół w terenie (`Data/Terrain/meadows` `quarry`, obrzeże, zbocze, rampa, tunele koboldów) jest
wycięty pod model i nie skaluje się sam. W `bandit_camp` drugie wolne miejsce w środku ma dojścia szerokie tylko na 6,
dlatego Elita stoi obok bramy, a od v03 modelu palisada obejmuje też jej dziedziniec. Punkty wydarzeń świata omijają teraz okolicę kryjówki Elity II (`Logic/WorldEvents`).

## Lodowe Szczyty (2026-12-23)

| miejsce | skala | koła przed | koła po (plac / elita) | elita |
| --- | --- | --- | --- | --- |
| `mammoth_graveyard` | 2,0 | 16 / 14, plac 4 | 25 / 22 | Elita II, kryjówka `frostpeak_tuskcamp` |
| `ice_wolf_valley` | 1,5 | 18 / 14 | 26 / 20 | Elita II, kryjówka `frostpeak_frozencamp` |
| `yeti_caves` | 1,32 | 20 / 13 | 25 / 18 | Elita |
| `crystal_heart` | 1,28 | 21 / 15 | 26 / 19 | Elita |
| `harpy_rocks` | 1,3 | 21 / 18 | 25 / 19 | Elita |

`crystal_heart` od v02 modelu (2026-12-26, skala bez zmian): plac 37,3, Elita 25,1 na podniesionym kręgu pod sercem, wejście 36, plac do
Elity 48. Mamutów i niskich potworów nic nie zasłania: posadzka jest płaska (0,3), krąg Elity ma 1,1 wysokości.

Koła 16 i 14 cmentarzyska leżały na zewnątrz jego wału. Przejście z placu do Elity II miało tam 7 studów dla środka ciała
i ma 12 (ok. 14 w świetle): zaspa (`pads`) przykryła płytę przy czubku prawego kła. Dalej zwęża je sam kieł i chata.

Druga część: dwa dawne `landmark` są teraz obozami (`role = "camp"`), a posągi urosły razem ze szczytem przełęczy.

| miejsce | skala | koła przed | koła po (największe / drugie) | plac / elita (w danych) | wejście / plac do elity |
| --- | --- | --- | --- | --- | --- |
| `dragon_temple` | 1,5 | 16 / 16 | 33,0 / 32,4 | 25,5 / 22,5, Elita | 62 / 42 |
| `ice_watch` | 1,4 | 17,5 / 14,3 | 37,5 / 36,2 | 25,2 / 21,0, Elita | 67 / 20 |
| `giant_statues` | 1,42 | 17,1 / 11,7 | 24,2 / 16,4 | strażnicy szlaku (`WayDangers`) | 30 / – |

- `dragon_temple` od v02 modelu (bruk, wyrm wokół Elity, żebra nad drogą): koła 25,6 / 24,8, wejście 27, plac do elity 18.
- `dragon_temple`: pole przed schodami wyrównane do drugiego tarasu (`flats`), smocze pomioty na wschód od ścieżki, Elita
  na zachód. Schody i kotwica zadania `temple_colossus` zostały w tym samym miejscu, model urósł od nich na północ.
- `ice_watch`: przesunięta o 26 na południe, bo jej północny róg dotykałby kurhanu Hrimvalda. Rycerze stoją przed
  zamarzniętym wodospadem, Elita za donżonem. Halgrim i giermek stoją co najmniej 58 studów od brzegu obu kół. Droga patrolu,
  pochodnie, kotwice tarcz i miejsca NPC przeniesione razem z nią.
- `giant_statues` ma rolę `pass`, więc skalę trzeba wpisać także w punkty 10 i 12 drogi (`Data/WorldWays`) oraz w
  `floor`, `hollows`, `levels`, `ledges`, `gap` (`Data/Terrain/Passes`). Drugie koło nie sięga 18: plac dzielą sosny modelu.
- Audyt (`dump`) mierzy teraz także koła obozu leżące przed murami modelu.

Nowa siedziba, `wyrm_lair` (Leże Lodowych Wyrmów, 2026-12-24, dwa pliki o jednym początku):

| miejsce | skala | koła (największe / elita) | plac / elita (w danych) | wejście / plac do elity |
| --- | --- | --- | --- | --- |
| `wyrm_lair` | 1 | 39,1 / 24,7 | 28 / 24, Elita | 34 / 47 |

- Stoi w miejscu szkieletu i obelisku z generatora; Kościany Szlak kończy się pod żebrami. Niecka to teren (`flats`, 3,6 pod
  płaskowyżem). Drugie wejście prowadzi do Kręgu Obrzędu, trzecie na południowy wschód.
- Smocze pomioty mają własne koło 9 u stóp schodów tarasu (`camp.upper` z `upperKind`).
- Walka z zadania (`foe`) jest pod żebrami bramy, 20 wolnego. Ślady bosych stóp idą teraz przez bramę do Kręgu.

## Szersze wejścia i Krąg Szeptów (2026-12-24)

Wąskie wejście można poszerzyć bez zmiany skali: `pads` to widoczny teren, więc zaspa popiołu albo piasku zasypuje niski
gruz, próg lub kłodę i idzie się po niej. Wysokość zaspy to wierzch kamienia, który ma zakryć. Kolizji sztuki nie ruszaj. Gdzie
zaspa wchodzi w dziurę (`holes`), podziel dziurę: dziury są cięte po padach.

| miejsce | skala | koła (największe / elita) | wejście przed → po | plac → elita przed → po |
| --- | --- | --- | --- | --- |
| `desert_tombs` | 1,48 bez zmian | 26,6 / 24,7, plac 20,2 | 8 → 23 | 8 → 18 (krótsza droga wprost na wschód: 11) |
| `crab_cove` | 1,46 bez zmian | 33,4 (elita na łasze) / 18,1 (plac) | 6 → 16 | 27 → 27 |
| `whisper_circle` | 1 → 1,5 | 12,8 → 18,0; w samym kręgu ok. 30 od środka do kamieni | 26 → 38 | – |

- Krąg Szeptów od v03 modelu (2026-12-26): zagłębiony plac w kręgu 26,4, największe koło obok alei 38,5, brama 25; bez `pads`, ziemię niesie `relief`.
- Grobowce od v02 modelu (2026-12-26): droga na poziomie ziemi, bez dziury i bez zaspy na alei; plac 23,7, Elita 24,8, wejście
  30, plac do Elity 36.
- Grobowce v01: zaspa po zachodniej stronie końca alei (mur, cokół złamanego strażnika, niski gruz) i niska po wschodniej.
  Aleja między posągami nadal wymaga skoku, wejściem jest zaspa.
- Zatoka: od v02 modelu bez wydmy: pień leży pod ścianą, kopiec muszli przy drugiej, wejście nadal ma 16.
- Krąg: między ołtarzem a bramą mieści się wolne koło 14, bo ołtarz stoi pośrodku. Koło 18 w tym miejscu wymagałoby
  skali ok. 1,9, a wtedy nasyp sięga koryta strumienia pod wschodnim zboczem. Od v02 modelu kolizje ołtarza i głogu są w samym
  modelu, a aleja od drogi ma własny teren; wolne koła to 27,8 i 25,5 (przy alei i na zachód od bramy), wejście 56.

## Mroczna Puszcza: siedziby przy drodze i na bagnie (2026-12-24)

Miejsce zapisane jako `role = "landmark"` też może być siedzibą: wystarczy blok `camp`. Rolę „camp” czytają tylko testy
i `campClearings` (Szczyty), grupa, Elita i tłumy (`SpawnPlaces`) biorą `camp` bez względu na rolę. Gdy przez środek modelu
idą drogi i stoją postacie, plac leży **obok** modelu: płaski teren (`flats`), drugie koło w `clears` i `avoid`, a wygląd
siedziby dają budowle generatora. `world_audit` i `world_room` mierzą teraz także koła leżące obok modelu.

| miejsce | skala | koła przed | koła po (plac / elita) | wejście przed → po | plac → elita |
| --- | --- | --- | --- | --- | --- |
| `misty_crossroads` | 1 | 17,5 / 16,5 (na drogach) | 30,0 / 21,1 | 15 → 32 | 42 |
| `witch_hut` | 1 → 1,4 | 12,4 / 10,0 | sucho 26,9 / 20,6 (v03) | 25 → 28 (v03) | 28 (v03) |
| `haunted_ruins` | 1,1 → 1,45 | 26,0 / 19,1 | 31,4 / 22,6 (v02) | 10 → 14 | 30 → 28 (v02) |

- **Rozstaj:** plac kultu za tarasem z kamiennym kręgiem, na wschód od niecki, 20 studów od drogi głównej. Głazy z runami,
  sztandary, ołtarz i namioty stawia `DuskwoodGen/Crossroads`. Niecka, drogi, Jorund i strażniczka zostają na miejscu.
- **Chata Wiedźmy:** chata przesunięta 20 studów na południe, wokół niej wyspa z błota: plac na wschód, Elita na zachód,
  grobla do wschodniego brzegu. Kładka biegnie nad wodą do północnego brzegu. Miejsce zadania (`witchHut`) idzie za kotłem.
  Od v03 modelu (2026-12-26) chata stoi nad stawem, a plac i krąg zamykają wierzby, korzenie i Trzy Siostry.
- **Nawiedzone Ruiny:** szerokie wejście to wyrwa w zachodnim murze. Brama między basztami ma w sztuce 6,5, teraz 9,4;
  14 w samej bramie wymagałoby skali 2,2.

## Styk modelu z terenem (2026-12-24)

Sprawdza to `tools/swiat/styk_z_terenem.py`:

```
lune run tools/world_audit.luau <mapa> terrain=<katalog>
python3 tools/swiat/styk_z_terenem.py <katalog> [miejsca…] [lista] [json=<plik>] [przed=<plik>]
```

Kolumny (w studach kwadratowych): `rowno` podłoga modelu na równi z terenem (migotanie), `pod` podłoga pod terenem,
`dubel` dwie części samego modelu na równi (pomaga tylko zmiana modelu), `warga` krawędź arkusza nad ziemią obok (długość),
`wisi` liczba części w powietrzu. Teren stojący celowo na modelu (wydma, łacha) też liczy się jako `pod`.

- **`sink`**: płaskie podłogi leżą w sztuce na z = 0, więc `sink = 0` daje migotanie, a dodatni je zakopuje. Mały ujemny
  `sink` (−0,06…−0,2) podnosi model ponad ziemię.
- **`relief`** (`tools/kit/world_models.py`): teren 0,35 pod własnym gruntem modelu zamiast dziesiątek padów. `skirt` ciągnie
  ziemię poza krawędź arkusza, `cap` ogranicza wysokość (skarpy), `bed` głębokość (stawy). Opis: `ground_relief`.
- **`relief` z `art`** (2026-12-25, `latarnia-cypla`): model bez własnej murawy; wysokości daje `gz(x, y)` jego `build.py`, tylko tam, gdzie
  `has_ground(x, y)`. Trawa terenu dochodzi wtedy do ścian i skał, bez szwu.
- **`over = true`** w padzie: rysowany po reliefie i tylko tam, gdzie jest wyższy (wydma na piasku modelu, trawa na krawędzi).
- **`water`** w dziurze (`holes`): dziura napełniona wodą do tej wysokości nad podstawą (niecka pod wodospadem niedźwiedzi).
- Przy drodze przejścia (`walk`) pad nie może podnieść ziemi: robią to `levels` w `Data/Terrain/Passes` (brzegi brodu).

## Ozdoby siedzib (2026-12-24)

Małe elementy dwóch zestawów (`art/zespol/swiat/ozdoby-siedzib/WPISY.md`) na obrzeżach pustych placów i miejsc Elit: 24 siedziby
i łąka za Bramą Kupiecką, 80 elementów (farma na Łąkach, Serce Puszczy, Nawiedzone Ruiny i Latarnia na Cyplu mają własne). Tabela: `Data/WorldModels/Dressing.luau`, rola `dressing` w `Data/WorldModels`.

- Punkt `at` jest w studach świata w układzie miejsca (ten sam, który drukuje `world_audit dump=`), bez względu na jego `scale`.
  Elementy jadą i obracają się razem z miejscem, stoją w swoim rozmiarze, wczytują się i znikają jak reszta (`persistent = false`).
- Po każdej zmianie miejsca (skala, przesunięcie, kręgi, wejście) uruchom `worldmodels_dressing.spec`: mówi, który element wszedł
  w krąg, drogę, wejście, kotwicę, ścianę, drzewo generatora albo stoi na skosie.
- Podgląd: `podglad_gracza.py` dokłada kadry „5 ozdoby” i „6 ozdoby” (z placu i od Elity); `--bez-ozdob` rysuje to samo bez nich.
- Bez ozdób zostały: `rotting_grove` (brak miejsca na obrzeżu) i miejsca, które w tym czasie przebudowywały inne zadania.
