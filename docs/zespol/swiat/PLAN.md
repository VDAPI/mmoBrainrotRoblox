# Otwarty świat: plan (obszar `swiat`)

> Właściciel 2026-12-15 12:11: gra bardziej „open space”, bez typowego skakania portalami po małych, kwadratowych
> mapach; ścieżki, którymi się idzie, a zejście z nich blokują góry, skały i potwory. „Zróbmy to raz, a porządnie.”
> 12:13 wybrał na karcie: **jeden ciągły świat z przełęczami** (krainy stykają się, przejście pieszo bez wczytywania;
> jaskinie, bossy i arena zostają osobno, kamienie teleportu zostają).
>
> Ten plik to plan, nie kod. Szkic v1: `img/szkic-swiata-v1.png`; v2: `img/v2/` (mapa świata + 4 krainy, `tools/swiat/mapa_v2.py`) i droga w 3D
> `img/v2/droga-3d/` (Blender, `tools/swiat/droga_3d.py` + `podpisy.py`). Każdy etap niżej to osobny wątek-Producent wg `docs/ZESPOL.md`.

## 1. Dlaczego to nie jest dużo droższe w utrzymaniu

- Miasto i wszystkie 4 krainy już dziś stoją w **jednym miejscu Roblox na jednym serwerze** (`Data/Maps` offsety
  co 4000 studów: city 0, meadows 4000, duskwood 8000, ashen 12000, frostpeak 16000), z `StreamingEnabled`
  (promień 512, min 128). Portal między krainami to w praktyce teleport między kawałkami tego samego świata.
- Po złączeniu serwer trzyma prawie to samo (dochodzą tylko przełęcze i większe krainy), a klient dalej dostaje
  tylko to, co blisko.
- Każda kraina zostaje **osobnym plikiem danych i generatorem** (`Data/Terrain/<kraina>`, `Logic/<Kraina>Gen`,
  `World/Layouts/<kraina>`), więc poprawki dalej robimy po kawałku.
- Prawdziwy koszt to **jednorazowa przebudowa** rzeczy, które zakładają „jesteś na mapie X” (§5) i większy teren do
  zbudowania przy starcie serwera (§4).

## 2. Układ świata (v2, do oceny)

> v1 (12:13) miał jedną drogę między krainami. Właściciel 12:39: „mapa wydaje się mega mała, pojedyncze ścieżki;
> struktura ścieżek bardziej rozbudowana, mapa większa i ładniejsza, chcę widzieć mniejsze ścieżki”. v2: rysuje
> `tools/swiat/mapa_v2.py` (cały świat + zbliżenia 4 krain z expowiskami, jaskiniami, posterunkami).

Kolejność krain bez zmian (właściciel: „to jest ok, nasz początkowy świat V1”): Łąki z miastem na południu →
Mroczny Bór (NW) → Spalone Pustkowia (NE) → Lodowe Szczyty (cała północ). Wymiary w studach, 1000 ≈ 1 min pieszo.

| Kraina | Poziomy | Rozmiar v2 | Pole wobec dziś | Wnętrze |
|---|---|---|---|---|
| Szepczące Łąki | 1–20 | ok. 5800 × 3600 | ok. 4× | miasto w środku, rzeka przez miasto (§13), 3 lasy, jezioro, 3 klify; 5 bram miasta = 4 drogi + ścieżka |
| Mroczny Bór | 20–45 | ok. 4500 × 3500 | ok. 3× | 5 gęstych lasów, jezioro, bagno, urwiska; trakt przez Serce Puszczy |
| Spalone Pustkowia | 45–70 | ok. 4500 × 3500 | ok. 3× | wulkan w środku, rzeki lawy dzielą krainę, trakt okrąża wulkan |
| Lodowe Szczyty | 70–100 | ok. 10600 × 3500 | ok. 7× (do przycięcia po S1) | lodowiec, jezioro, 3 klify; pętla przez tundrę i świątynię do Iglicy |

Terenu razem ok. 4,5× tyle co dziś; S1 mierzy, ile telefon i start serwera uniosą, i wtedy przycinamy (najpierw
Szczyty).

**Trzy rodzaje dróg:** główny trakt (prowadzi przez wszystkie krainy, szeroki, latarnie), boczne drogi (pętle,
wioski, jaskinie; każda kraina ma co najmniej 2 pętle, żeby nie wracać tą samą drogą), ścieżki (wąskie, skróty,
sekrety, tunele, zejścia do jaskiń).

**Osiem przejść między krainami** (4 główne trakty + 4 boczne):

| # | Przejście | Skąd → dokąd | Rodzaj | Od poziomu |
|---|---|---|---|---|
| 1 | Wilczy Wąwóz | Łąki → Bór | główny trakt, posterunek | 20 |
| 2 | Ścieżka Przemytników | Łąki → Bór | ścieżka przez Kryjówkę Przemytników (tunel; S5: wylot Łąk świat (892, −588) = Łąki lokalnie (−716, −588), wylot Boru (412, −1090); kryjówka z przystanią w hali (690, −762)) | 32 (od 2026-12-29, 20 wcześniej) |
| 3 | Stara Sztolnia | Łąki → Pustkowia | tunel ze Starego Wyrobiska do Opuszczonej Kopalni (S5: wylot Łąk świat (2456, −866) = Łąki lokalnie (848, −866), koniec drogi 3; wylot Pustkowi (2460, −1188); hala z kołowrotem (2478, −1010)) | 45 |
| 4 | Spalony Bród | Bór → Pustkowia | główny trakt przez kanion z rzeką | 45 |
| 5 | Wiszący Most | Bór → Pustkowia | boczna droga, most nad kanionem obok Grobowca Morvane (S5 2026-12-17: `wiszacy_most`, most z desek i lin nad przepaścią 50 st., stada, 2 elity, spadające kamienie) | 45 |
| 6 | Popielne Schody | Pustkowia → Szczyty | trakt po zboczu wulkanu | 85 (od 2026-12-29, 70 wcześniej) |
| 7 | Szlak Olbrzymów | Bór → Szczyty | wysoka ścieżka od Wiedźmich Moczarów do Schroniska (S5 2026-12-17: `szlak_olbrzymow`, od drogi Wioski Kultystów: schody, półka nad przepaścią, Schronisko na szczycie, kopce olbrzymów, stada, elita, spadające kamienie; od 2026-12-29 główne wejście do Szczytów) | 70 (75 wcześniej) |
| 8 | Nadmorski Trakt | Łąki → Wybrzeże Mgieł | główny trakt do portu | – |

**Posterunki i wioski** (wóz, odrodzenie, NPC): Łąki: Posterunek Wąwozu, Wieś Młyńska, Przystań Rybaka; Bór:
Osada Leśna; Pustkowia: Oaza Karawan; Szczyty: Obóz Traperów, Schronisko.

**Wybrzeże Mgieł (v3, właściciel 12:53):** kraina nad morzem na południe od Łąk, przejście 8 „Nadmorski Trakt”
(główny trakt od Kruczego Pola, bez limitu poziomu). Z brzegu widać otwarte morze. **Port Mgieł**: molo, 3–4 statki
na redzie, kupcy (co sprzedają: pytanie 5). **Kapitan** przy molo: rejsy na nowe wyspy/expowiska pokazane jako
„Wkrótce” (przycisk nieaktywny); to miejsce na przyszłe krainy za morzem. Obok 2 małe expowiska nadmorskie
(Zatoka Krabów 10–16, Wrak Przemytników 14–20), latarnia jako punkt orientacyjny, ujście rzeki z Łąk. Rysunek:
`img/v3/swiat_v3.png`, `img/v3/wybrzeze.png`.

**Wybrzeże Mgieł zbudowane (2026-12-22, gałąź `noc/wybrzeze`):** mapa `coast`, przesunięcie (−200, 2952), kwadrat
1504 × 1504 (x −952…552, z 2200…3704), północną krawędzią styka się z południową krawędzią Doliny Młyńskiej (szew
`LandTerrain` jak przy innych ziemiach). Teren na silniku krain (`Data/Terrain/coast`, `Data/Areas/coast`,
`Logic/CoastGen`, `World/Layouts/coast`): wrzosowiska i sosny na górze, wydmy, klif cypla na zachodzie, plaża, morze
(koła `lakes` na poziomie −1) do południowej krawędzi, dalej pas morza na horyzoncie (`Data/Horizons coast`).
Przejście 8 Nadmorski Trakt (`WorldWays nadmorski_trakt`, bez limitu poziomu) idzie od drogi 9 Doliny Młyńskiej
(spod Kruczego Pola) przez kanion w południowych wzgórzach doliny i wąwóz na wybrzeżu do portu. Odpływ Młyńskiego
Stawu wpada wąwozem w rzekę wybrzeża, która uchodzi do morza na zachód od portu, pod kamiennym mostem drogi do
zatoki. Port Mgieł: model swiat.port-mgiel v02 w dwóch plikach Import 3D (`world_fog_harbor_01` = część wodna,
`world_fog_harbor_town_01` = miasteczko; razem ~47 tys. trójkątów), do czasu wgrania zastępczy port z generatora.
Posterunek `coast_port` z wozem (zadanie `wagon_coast`: 10 potworów na Kruczym Polu, poziom 8, bo pasmo 1–19 nie
mieści wyższego zadania wozu w budżecie), punkty odrodzenia przy porcie i u wylotu kanionu. NPC: kapitan Maren
(rejsy: wszystkie „Wkrótce”, nieaktywne przyciski, `Data/Voyages`), Mistrz Wędkarski przeniesiony spod chaty Wita na
nabrzeże portu (wędki z `Data/Rods`), woźniczka Morwen. Expowiska: Zatoka Krabów 10–16, Wrak Przemytników 14–20.

*Zastępcze / do zrobienia:* potwory zatoki i wraku to ropuchy i kruki oraz bandyci i goblini zwiadowcy (TODO: kraby
i przemytnicy); miejsca `crabCove` i `smugglerWreck` mają proste bryły z generatora do podmiany na modele R10;
latarnia na wschodnim cyplu jest proceduralna (model portu ma też własną latarnię na zachodnim końcu falochronu);
karczmarz i pozostałe kramy bez NPC; brak jaskiń i malowanego nieba; wybrzeża nie ma jeszcze w
kontraktach (`ContractGen.REGION_MAPS`) ani w bestiariuszu miejsc; Kamień Mapy i portal z miasta nie prowadzą na wybrzeże (tylko pieszo i wozem).

**Kupcy w Porcie Mgieł (2026-12-22, gałąź `noc/port-kupcy`):** kupiec zamorski Idris (rynek, kram z tkaninami; 4 z 11
towarów, zmiana w każdy poniedziałek 00:00 UTC, `Data/Shops overseas` + `Logic/ShopStock`; tylko rzeczy, które stale
sprzedaje inny NPC, w tej samej cenie), handlarka ryb Dorota (przed targiem rybnym: wędka i mikstury, skup połowu),
szkutnik Gniewko (przy narożniku warsztatu, tylko rozmowa: statki w naprawie, rejsy wkrótce). Muzyka: „Medieval: Exploration”
(ta z ekranu postaci) zamiast muzyki Łąk; wiatr na wrzosowiskach, plusk wody przy molach, w zatoce i przy wraku (nagranie
jeziora; mewy nadal bez dźwięku). Wybrzeże ma mapę i postacie w wiki. *Do decyzji:* prawdziwie unikalne towary (nowe
przedmioty z ikonami i cenami). Uwaga: przy `rot = 0` x modelu portu jest odbity (x mapy = −x z `WPISY.md`).

**Miejsce na rozwój:** morze (rejsy z Portu Mgieł) i 2 miejsca na brzegach (Zachodnie Bagniska za Borem,
Wschodnie Stepy za Pustkowiami). Nowa kraina = nowe przejście w istniejącej granicy gór albo nowy rejs, bez
przebudowy reszty.

**Co zostaje osobno (portal / tunel):** 12 jaskiń (wejście pieszo tunelem, portal w hali jak dziś,
`Data/CaveTunnels`), 4 komnaty bossów, arena, Plac Czempionów zostaje w mieście. Kamienie teleportu i Kamień Mapy
działają dalej (lista krain i miejsc, `Logic/StonePlaces`).

**Szybka podróż w zamian za portale z bram miasta:** w każdym posterunku i wiosce stoi wóz (stajnia). Wóz do danego
miejsca **odblokowuje się prostym zadaniem na miejscu** (właściciel 13:34): woźnica prosi „oczyść szlak wozu”, czyli
zabij N potworów na odcinku drogi od poprzedniego posterunku (zwykle 8–15 sztuk z expowisk przy tym trakcie,
licznik w trackerze, nagroda: odblokowany wóz + trochę EXP i złota). Potem wóz wozi między wszystkimi odblokowanymi
posterunkami za drobne złoto. Pierwszy raz zawsze idziesz pieszo. Okno wozu i jego ikony na mapie robi wątek
„Ulepsz mapę świata i minimapę”; ten plan daje listę posterunków i zadań.

**Przystań Rybaka ma wóz (2026-12-22, gałąź `noc/przystanek`):** drugi posterunek na mapie Łąk (`Data/Outposts
fisher_haven`). Wóz z zestawu posterunku (bez bramy i stajni, bo przystań ma własną wiatę, `gateless` w
`Data/WorldModels`) stoi obok końca drogi z traktu do przystani, woźnica Radko między wozem a drogą. Zadanie
`wagon_haven`: 10 potworów nad Żabim Oczkiem, poziom 6. Mapa może mieć kilka wozów: podpowiedź jazdy w nawigacji
bierze najbliższy odblokowany (`Wagon.nearestOn`).

**Wieś Młyńska ma wóz (2026-12-22, gałąź `noc/woz-wies`):** posterunek `mill_village`, pierwszy w „ziemi” poza kwadratem
mapy. Woźniczka Lubawa i sam wóz z zestawu (bez bramy i stajni, `gateless`) stoją na zachodnim skraju wsi, na południe od
drogi do drwala: równa trawa, ok. 95 st. od studni, 150 st. od rzeki. **Miejsce do zostawienia wolnym (model wsi):
koło o promieniu 20 st. wokół punktu świata (−510,7; 1152,1)**, czyli lokalnie w dolinie (−310,7; −247,9); teren ma
zostać na obecnej wysokości. Świat: wóz (−511,0; 1154,3), obrót 290 (konie na wschód, ku wsi), Lubawa (−519,6; 1151,1),
wysiadanie (−526,2; 1153,5). Zadanie `wagon_mill`: 10 potworów na Polanie Królików, poziom 4. W Dolinie Młyńskiej nie ma
jeszcze żadnych potworów, więc to najbliższe expowisko przy drodze wozu (ok. 2050 st. przez miasto i Bramę Kupiecką); gdy
dolina dostanie własne, przenieść zadanie tam. Prowadzenie zna teraz ziemie za bramami (`WorldRegions.groundOf`,
`MapRoute`): z Łąk do wsi i na wybrzeże prowadzi przez miasto i Bramę Młyńską, nie na wprost przez góry. Wszystkie
wioski Łąk mają wóz.

**Strachy na wróble (2026-12-22, gałąź `noc/przystanek`):** wszystkie strachy z generatorów (pola, Krucze Pole, ogródki
miasta, manekin goblinów w jaskini) rysuje jeden plik `Logic/Scarecrow`: pochylona, wypchana postać z opuszczonymi
rękami, słomianą spódnicą i kapeluszem, nigdy krzyż. Slot `prop:scarecrow` z modelem `common_scarecrow_01` usunięty,
bo model ma ręce na poprzeczce.

## 3. Jak wygląda droga w krainie (zasady dla `dyrektor-swiat` i `teren-kompozytor`)

- Każda kraina ma **szkielet dróg**: główny trakt od przełęczy do przełęczy i 2–4 odnogi do jaskiń, wiosek, ruin.
  Drogi wiją się (nie prosto), korytarze 40–120 studów, co ~45–60 s marszu polana z expowiskiem albo coś do zobaczenia.
- **Ściany są naturalne i czytelne**: klify za strome na wejście, gęsty las z kolizją, rzeka tylko przez most/bród,
  głazy zwężające przejście, bagno, lawa. Żadnych niewidzialnych ścian w polu (tylko na samym brzegu świata).
- **Boczne ścieżki nagradzają**: elita, skrzynia, widok, zioło, NPC z zadaniem.
- **Punkty orientacyjne** widoczne z daleka: zamek miasta, wulkan, iglica w Szczytach, wieża strażnicy na każdej
  przełęczy, wiatrak na Łąkach.
- Expowiska zostają te same (nazwy, poziomy z `docs/SWIAT.md`), ale ustawione **wzdłuż drogi rosnąco poziomem**:
  im dalej od miasta / przełęczy, tym trudniej.
- Przy wejściu na wyższą krainę bez poziomu nie ma twardej blokady: posterunek ostrzega („tu potwory od 20 lvl”),
  a potwory po drugiej stronie są po prostu za mocne (domyślnie; patrz pytania §8).

## 4. Technika Roblox

> **Jedyna wersja od 2026-12-17** (właściciel, 15:04: gra wychodzi z otwartym światem): przełącznik `VaelOpenWorld`
> i portale między krainami usunięte; offsety otwartego świata to offsety `Data/Maps`; bramy miasta prowadzą pieszo,
> szybka podróż to wozy na posterunkach i kamienie teleportu. Zapis postaci: pozycja ze starego układu (krainy co 4000
> st.) ląduje w punkcie pojawienia się swojej mapy (`WorldRegions.savedOnMap`, `WorldService.ResolveLocation`).

- **Jedno miejsce, jeden serwer** jak dziś. Krainy dostają nowe offsety tak, żeby się stykały (`Data/World`: położenie
  krain, granice jako wielokąty, przełęcze jako korytarze). `Data/Maps` dalej opisuje każdą krainę osobno.
- **Teren**: każda kraina dalej ma własną funkcję wysokości; na granicy wspólny grzbiet (`Logic/WorldBorder`), w
  przełęczy płynne przejście wysokości i materiału. `MapRim` zostaje tylko na zewnętrznym brzegu świata.
- **Start serwera**: terenu przybędzie ok. 2–2,5×. Dziś krainy budują się w tle (`buildLate`, `ctx.pace`). W etapie
  0 mierzymy czas i pamięć; jeśli start będzie za długi, teren „wypiekamy” raz w Studio i zapisujemy w miejscu
  (generator zostaje narzędziem), zamiast liczyć go przy każdym starcie.
- **Klient / telefon**: streaming zostaje (promień 512, na słabych urządzeniach mniej). Detal klienta
  (`DecorController`, `HorizonController`, `TownDetailController`) przechodzi z „cała mapa X” na **komórki wokół
  gracza** (np. 256 studów), żeby w przełęczy widać było obie krainy. Daleki widok (wulkan, szczyty, zamek): lekkie
  sylwetki z niską liczbą trójkątów zawsze widoczne (LOD modelu / SLIM z Roblox do sprawdzenia w etapie 0).
- **„Gdzie jestem”**: dziś `character.location.map` ustawia `TravelService` przy portalu, a czyta go ok. 56 plików.
  Nowy `RegionWatcher` na serwerze ustawia go sam, gdy gracz przejdzie granicę (strefa przejścia w przełęczy, żeby
  nie migało). Dzięki temu większość systemów działa bez zmian.
- **Światło, mgła, niebo, muzyka**: płynne przejście w przełęczy (mieszanie dwóch `lighting` po odległości), nie
  przeskok.
- **Zapis postaci**: stare pozycje są w starych współrzędnych → wersja układu świata w zapisie; po zmianie postać
  ląduje w najbliższym posterunku swojej krainy.

## 5. Co się psuje i kto to poprawia

| System | Dziś | Po zmianie |
|---|---|---|
| Portale miasto↔krainy, kraina↔kraina (`Portals`, „Dokąd?”) | portal w bramie/kanionie | znikają; bramy miasta i przełęcze to droga; „Dokąd?” zastępuje wóz na posterunku |
| `TravelService.TeleportToMap` | każde przejście | zostaje dla jaskiń, bossów, kamieni, wozu, śmierci |
| `location.map` i ~56 czytelników | ustawiany przy portalu | ustawia `RegionWatcher` po pozycji |
| Mapa świata M, minimapa, `MapRelief` | jedna kraina, węzły i linki | jeden duży obraz świata z przybliżaniem na krainę; minimapa pokazuje też sąsiada |
| „Idź do” (`NavController`, `MapRoute`), strzałka fabuły, wskaźniki questów | trasa przez portale | trasa po drogach przez przełęcze |
| Zadania z krokiem „wejdź na mapę” | wejście portalem | wejście w granicę krainy (to samo zdarzenie) |
| Spawny, kontrakty, Auto Polowanie, inwazja, kupiec wędrowny, boss świata | pozycje względem offsetu krainy | to samo, nowe pozycje po przebudowie krainy |
| Kamień Mapy / kamienie teleportu | mapa → miejsce | bez zmian w zasadzie; lista miejsc odświeżona |
| Śmierć i odrodzenie | spawn mapy | najbliższy posterunek krainy |
| Strefy PvP, wierzchowce, pogoda, cykl dnia | po mapie | po krainie z `RegionWatcher` |
| Wiki (mapy regionów, `npm run data`) | 4 osobne mapy | mapa świata + krainy |
| Narzędzia admina (`/tp`, `/film`, zrzuty) | po mapie | po krainie i miejscu |

## 6. Etapy (każdy kończy się kartami na stronie odbioru)

> **Jedyna wersja od 2026-12-17:** od decyzji właściciela nie ma „prototypu” i „gry na żywo”: S2 („usunięcie portali
> krain, zapis/migracja pozycji”) zrobione w noc/jeden-swiat; kolejne etapy pracują na jedynym układzie.

| Etap | Co | Kto (role z `docs/ZESPOL.md`) | Ocena właściciela |
|---|---|---|---|
| **S0 Szkic** (ten plik) | układ świata, zasady dróg, lista zmian | dyrektor-swiat, dyrektor-tech | szkic v1 i przykład drogi |
| **S1 Próba** | miasto + Łąki przysunięte, jedna prawdziwa brama z drogą, Wilczy Wąwóz do Boru (szary teren), `RegionWatcher`, przejście światła; pomiar startu serwera, pamięci i płynności na telefonie | programista, teren-kompozytor, operator-studio, tester-qa | przejście w grze (film/zrzuty) + liczby; decyzja „idziemy dalej” |
| **S2 Szkielet świata** | wszystkie krainy na nowych miejscach, granice, 3 przełęcze w wersji szarej, brzeg świata, zapis/migracja pozycji, usunięcie portali krain, wozy na posterunkach | programista ×2, teren-kompozytor, tester-qa | przejście całego świata pieszo |
| **S3 Nawigacja i UI** | mapa świata M, minimapa, „Idź do”, strzałka fabuły, kamienie, wiki | projektant-ui, programista, grafik-2d | okno mapy i minimapa |
| **S4 Krainy po kolei** (= etap E z `ZESPOL.md`) | Łąki (razem z budową miasta), potem Bór, Pustkowia, Szczyty: szkic dróg → szary teren z blokadami → expowiska i jaskinie → detal w stylu z przewodnika | dyrektor-swiat, teren-kompozytor, modelarz-blender, balansista, krytyk | każda kraina 3 rundy: szkic dróg, szary teren, gotowa |
| **S5 Przełęcze i widoki** | 3 sceny przełęczy, wieże, wulkan, iglica, zamek widziany z daleka | modelarz-blender, vfx-artysta, teren-kompozytor | każda przełęcz osobna karta |
| **S6 Balans i test całości** | czasy marszu, gęstość potworów przy drodze, ceny wozu, odrodzenia, wydajność na żywym serwerze | balansista, tester-qa, dyrektor-tech | lista liczb + test na telefonie |

**Kolejność względem reszty pracy:** przewodnik stylu (A) i środek miasta (B) idą równolegle z S1–S2 (S1–S2 to
technika i szary teren, bez grafiki). Okolice miasta i bramy robimy dopiero po S1, bo od nich wychodzą drogi.
Wątek „Upiększ wjazd do miasta i Łąki” trzyma się środka miasta, a wjazd/bramę bierze z S1.

## 7. Ryzyka

- **Start serwera za długi** (już raz padł live na „Script timeout”): pomiar w S1, plan B = teren zapisany w miejscu.
- **Telefon**: więcej terenu w pamięci; pomiar w S1 na telefonie właściciela, promień streamingu i detal w komórkach.
- **Duży diff w wielu systemach**: S2 robi tylko szkielet i zostawia stare pozycje expowisk „mniej więcej”, żeby gra
  była grywalna po każdym etapie; krainy przebudowujemy po kolei w S4.
- **Pusto na drogach**: większy świat bez treści nudzi; S4 trzyma zasadę „co 45–60 s coś”, S6 mierzy czasy marszu.

## 8. Pytania do właściciela (z domyślnymi odpowiedziami)

1. ~~Układ krain~~: właściciel 12:39 „jest okej” (kolejność krain jak w v1), ale więcej dróg → v2.
2. Wejście na wyższą krainę: tylko ostrzeżenie i mocne potwory, czy zamknięta brama do danego poziomu?
   *Domyślnie: ostrzeżenie.*
3. Wóz z posterunku do odwiedzonych posterunków za drobne złoto? *Domyślnie: tak.*
4. Wielkość v2 (teren ok. 4,5× dziś, z wybrzeżem ok. 5×): zostaje, a przycinamy dopiero, jeśli S1 pokaże problem z telefonem/startem? *Domyślnie: tak.*

5. Wybrzeże Mgieł: co sprzedają kupcy w porcie? Właściciel: lepsze wędki + ich ulepszanie, unikalne towary (§12). *Rybak = Mistrz Wędkarski z wątku łowienia (§12). Domyślnie reszta: kupiec zamorski
   (rzadkie materiały i barwniki za złoto, asortyment zmienia się co tydzień), szkutnik z kosmetykami „morskimi”
   (wygląd wierzchowca/stroju, bez statystyk).* Wybrzeże bez limitu poziomu, expowiska 10–20? *Domyślnie: tak.*

## 9. Charakterystyczne elementy krain (jeden model = jeden subagent)

Właściciel 2026-12-15 12:24: elementy, po których poznaje się krainę, robimy jako osobne modele w Blenderze, każdy
przez własnego subagenta (`modelarz-blender`, ocenia `krytyk`, potem karta na stronie odbioru), bardzo starannie.
Każdy model: 3 rendery z tych samych ujęć + ujęcie z oczu gracza z drogi, budżet od `dyrektor-tech`, styl z
przewodnika (`docs/zespol/styl/`). Lista startowa; `dyrektor-swiat` dopisuje przy szkicu dróg każdej krainy.

| Kraina | Punkt orientacyjny (widać z daleka) | Elementy miejsc (expowiska, osady) | Zestaw powtarzalny (kit) |
|---|---|---|---|
| Przełęcze | wieża strażnicy Wilczego Wąwozu; kamienny bród ze spalonym mostem; Popielne Schody wykute w skale z dwoma posągami | brama posterunku, wóz i stajnia, ognisko obozowe | drogowskaz, barierka, schody skalne |
| Szepczące Łąki | wiatrak na wzgórzu, krąg kamieni | farma, chata rybaka i pomost, kapliczka, ruiny, obóz bandytów, obóz goblinów, stare wyrobisko z rusztowaniem, wóz kupiecki | dąb, brzoza, płot, kamienny mostek, snopy, skały łąkowe |
| Mroczny Bór | Serce Puszczy (olbrzymie stare drzewo) | nawiedzone ruiny, osada kultystów z ołtarzem, chaty na palach (Trolle Bagno), chata wiedźmy, drogowskaz Mglistego Rozstaju, urwiska z jaskinią | ciemna sosna, martwe drzewo, wielkie grzyby, korzenie, kładka na bagnie |
| Spalone Pustkowia | wulkan z dymem | obóz Popielnych Orków, martwa oaza, spalone ruiny, posągi i szczątki golemów, turnie wywern z gniazdami, grobowce pustyni, kuźnia przy lawie | spalone drzewo, skała wulkaniczna, kryształy popiołu, most nad lawą, wydma |
| Wybrzeże Mgieł | latarnia na cyplu, statki na redzie | Port Mgieł z molo i magazynami, chata kapitana z tablicą rejsów „Wkrótce”, zatoka krabów, wrak przemytników | molo, łódka, sieci, beczki, skały przybrzeżne, sosny nadmorskie |
| Lodowe Szczyty | Iglica Wyrmów | ruiny Smoczej Świątyni, Lodowa Strażnica, posągi olbrzymów na przełęczy, chata nad zamarzniętym jeziorem, gniazda harpii, kości mamuta (bez krwi) | ośnieżona sosna, bryła lodu, lodowy kryształ, zaspa, lodowa skała |

**Gotowe paczki:** tylko darmowe CC0 (np. Quaternius, Kenney), tylko jako baza do przeróbki w Blenderze i tylko gdy
po przeróbce pasują do przewodnika stylu; płatnych paczek nie kupujemy (właściciel 2026-10-20). Punkty orientacyjne
i przełęcze zawsze robimy od zera, bo to one mają być niepowtarzalne. Paczka idzie najwyżej na kit powtarzalny
(drzewa, skały, płoty), i też przechodzi przez krytyka i kartę. Nic z krwią ani ranami (`tools/icons/content_block.json`).

Kolejność: elementy danej krainy robimy w S4 tej krainy (po szarym terenie, żeby znać miejsce i skalę), przełęcze i
punkty orientacyjne w S5. Wyjątek: punkty orientacyjne widoczne z miasta (wulkan, szczyty, Iglica w sylwetce) mogą
iść wcześniej, równolegle z budową miasta.

**Wstawione do gry (2026-12-17, noc/punkty-orientacyjne):** wiatrak, Serce Puszczy, wulkan (v02a), Iglica Wyrmów,
wieża Wilczego Wąwozu, Spalony Bród i Strażnicy Popielnych Schodów jako `world_*_01` (`Data/WorldModels`, tylko z
`VaelOpenWorld`, po Import 3D do `Assets.Kit.world`). Miejsca i powody: `Data/WorldModels/init.luau`, `docs/DECYZJE.md`.
Do zrobienia: zestaw `schody_brama` (portal schodów) dopasowany do terenu przełęczy, wejście na Iglicę
(dziś tło za krawędzią świata). Korzenie Serca mają kolizję od 2026-12-23 (niżej, noc/drabiny).
**R05 (2026-12-17, noc/modele-r05):** zestaw posterunku przy 4 posterunkach (`outpost_*`, jeden wóz na posterunek),
Chata Wiedźmy (Moczary), Krąg Szeptów (Wilcze Wzgórza), Lodowa Strażnica; zastępują Buildy generatora, gdy są wgrane.
**R08 (2026-12-18):** obozy potworów jako domy expowisk (§10–11, rola `camp`): Obóz Bandytów (Kupiecki Trakt) i Obóz
Goblinów (Łąki), Wioska Trolli (Trolle Bagno, na palach, kładka do grobli od północy) i Osada Kultystów (z salą
i kręgiem rytualnym, Bór), Obóz Orków (płaskowyż obozu wojennego nad Krwawym Kręgiem, Pustkowia). Grupa obozu stoi
na placu modelu (`camp.plaza`: MeadowsGrounds, SpawnerPlan, AshenGen/Grounds), liczby grup bez zmian; totem goblinów
i klatki kultystów osobnymi Buildami na podwórzach modeli.
**Większe miejsca Boru (2026-12-23, wieksze/bor; zasady: `WIEKSZE-MIEJSCA.md`):**
- Nawiedzone Ruiny 1,1 raza: zjawy w zachodniej części dziedzińca, Elita (Zjawa Mgieł) we wschodniej.
- Wilcza Nora bez powiększenia (wylot modelu obejmuje korytarz jaskini o stałej szerokości 18): stado wilkołaków na
  wschód od drogi, Elita (Wilkołak Krwawej Pełni) na zachód od niej, w wolnym kole r 18.
- Wioska Trolli 1,45 raza, środek (698, 662): plac trolli na błocie wokół kładki wejściowej, Elita (Troll Starszy) na
  błotnym brzegu pod zachodnią chatą. Grobla od północy kończy się przy (681, 576), wyspa na południowym zachodzie leży
  przy (606, 716). „Krąg Topielców” zostaje na swojej wysepce: jego Elita II to wąż, a nie troll.
- Osada Kultystów 1,58 raza, środek (554, -563): plac kultystów od bramy do ołtarza, Elita (Kapłan Mroku) na placyku wschodniej
  uliczki. Obie klatki stoją teraz na zachodnim podwórzu (przedtem na placu), z nimi miejsca zadania „Klatki w osadzie”.

**Skały Harpii, 2026-12-23:** powiększone 1,3 raza (`scale`), środek (−434, 498): harpie w kole 24 na zachodzie placu,
Elita (Harpia Burzy) w kole 18 na wschodzie; teren pod skałami wyrównany, iglica (−372, 500) stoi 54 study dalej na
wschód. Opis: `WIEKSZE-MIEJSCA.md`.
**Ruiny Smoczej Świątyni (2026-12-22, noc/smocza):** `world_dragon_temple_01` na drugim tarasie Lodowych Szczytów
na północ od głównej drogi (miejsce sanktuarium), schody i dróżka na południe do drogi; zastępuje wygenerowane
sanktuarium i północny mur oporowy górnego tarasu, miejsce zadania `temple_colossus` między koszami zimnego ognia
u stóp schodów.
**R10 (2026-12-22, noc/r10):** Wrak Przemytników (`world_smuggler_wreck_01`, Wybrzeże Mgieł, expowisko 14–20) i
Zatoka Krabów (`world_crab_cove_01`, expowisko 10–16) zastępują zastępcze Buildy `CoastGen` w miejscach
`smugglerWreck` i `crabCove`, grupy na placach modeli; Obóz Traperów nad Zamarzniętym Jeziorem
(`world_trapper_camp_01`, Lodowe Szczyty, północny brzeg jeziora, miejsce `trapperLodge`) z 4 łowiskami przy
przeręblach (`fishing.hole`: spławiki w przerębli); Turnie Wywern (`world_wyvern_crags_01`, Turnie na Pustkowiach,
miejsce `wyvernCrags`) jako dom expowiska wywern, w miejscu jednej iglicy terenu (wpis zostaje płaski dla ziaren).
**R11 (2026-12-22, noc/r11):** Latarnia na Cyplu (`world_cape_lighthouse_01`, Wybrzeże Mgieł, wschodni cypel,
miejsce `lighthouse` przesunięte na początek modelu nad morzem; ścieżka z wraku kończy się na skraju lądu modelu,
zastępcza latarnia `CoastGen` stoi 42 st. na północ na skalnym stole; łowisko głębin na głowie pomostu, dwa miejsca);
Cmentarzysko Mamutów (`world_mammoth_graveyard_01`, tundra, brama z kłów na wschód do drogi, Gunnar między bramą a
drogą z własnym kołem `avoid`, miejsce zadania `fp_tusk_arch` przy bramie; zastępuje `mammothGraveyard` i `TuskArch`);
Grobowce Pustyni (`world_desert_tombs_01`, `ashen_tombs`, wylot zatopionej alei na zachód do przybycia; zastępuje
`courtyardWest` i `ProcessionAvenue`; zatopiony dziedziniec terenu tylko poza otwartym światem: nowe pole `layout`
basenów, wypłaszczeń i ramp w Data/Terrain, zamrożone wysokości testów bez zmian; kryjówka `ashen_sunkengrave`
26 st. na północ); Kuźnia przy Lawie (`world_lava_forge_01`, `ashen_golemfields`, kanał na niższej Ognistej Żyle
z prostokątnym otworem w terenie; droga do ruin biegnie przez kuźnię, jej most zastępuje `Bridge_1_stone`, nowe
pole `throughRoad`). Trzy obozy z grupami na placach (14 obozów, 38 wpisów); kontrakty tych expowisk
przeliczone (`tools/contracts_gen.luau`, nowe udziały rodzajów).
  2026-12-23: Cmentarzysko Mamutów powiększone 2 razy (`scale`), środek (112, −491), mamuty między kłami wielkiej
  czaszki (koło 24), kryjówka Elity II `frostpeak_tuskcamp` za prawym kłem (koło 21; było (242, −598)); obóz łowiecki
  olbrzymów 50 studów dalej na północ (100, −690), `fp_tusk_arch` przy nowej bramie.
**R12 (2026-12-22, noc/r12):** Posągi Olbrzymów (`world_giant_statues_01`, Lodowe Szczyty, szczyt Szlaku
Olbrzymów, punkt 11 drogi przesunięty na linię 10–12; zagłębienie szczytu szersze (nowe pole `flat`) i płaskie na 80
(nowe pole `levels` w `Data/Terrain/Passes`), półka do punktu 9, kopiec ze szczytu usunięty, schronisko za placem,
elita lodowego olbrzyma w `WayDangers` na placu; otwory: studnia schodów i szczelina pod mostem); Spalone Ruiny
(`world_burnt_ruins_01`, `ashen_burntruins`, (0, 600) rot 11, obóz impów ognia na rynku; zastępuje `ruinsGate`,
`ruinsSquare`, `BurntHouse_1`, `BurntHouse_4` i dziecięcy wózek; droga 9 przez most i bramę na rynek, prostokątna
fosa w terenie, `ash_dry_fountain` przy fontannie modelu, wypłaszczenie tylko w otwartym świecie); Mglisty Rozstaj
(`world_misty_crossroads_01`, Mroczna Puszcza, (364, −30), węzeł dróg przy totemie, drogi przez wyloty niecki
(nowe pole `throughRoads`, `deck` dla chodzonych tarasów); `wayShrine` na tarczy kręgu (398, −60) z celem zadania
i Jorundem, strażnik pod schronieniem; zastępuje `wayShrine` i `CrookedSign`, szubienica i jej miejsce usunięte;
trzy punkty zamrożonych wysokości Mrocznej Puszczy przemierzone). 15 obozów, 41 wpisów; przybycia regenerowane.
**R13 (2026-12-22, noc/r13):** Stare Wyrobisko v02 (`world_old_quarry_01`, Szepczące Łąki, obóz `meadows_diggings`,
wylot (552, −120) rot 90 na dnie −12.5; dół `Shape.quarry` to obrys modelu z jednym dnem, grunt przy krawędzi tak
wysoki jak krawędź modelu (nowe pole `rim` z `hold`/`fade`, pagór h 36 za podkową), rampa 2 schodzi na dno przed
wylotem, rampy 3 i 4 usunięte; zastępuje rusztowania, tory, rudę, latarnie koboldów, kołowrót i `QuarryTunnel_1`
(sztolnie nazwane po kotwicach), `tunnel_1` przed sztolnią modelu, `tunnel_2`/`tunnel_3` pod najniższym licem;
drabiny i słupy rusztowań jako `TrussPart` (nowy rodzaj kolizji `truss`); grupa koboldów na dnie
(`Data/MeadowsGrounds`); żyły rudy wokół wyrobiska); Urwisko z Jaskinią (`world_cave_cliff_01`, Mroczna Puszcza,
Wilcza Nora (−420, −745) rot 180, obóz wilkołaków `duskwood_werethicket` (prostokąt do Nory) na dziedzińcu; zastępuje
`WolfDen`, czarna zasłona wyrzucona, korytarz jaskini zaczyna się w wylocie; dziedziniec płaski, krawędź mapy obchodzi
łuk od tyłu); Farma na Łąkach (`world_meadow_farm_01`, (−652, −196) rot 180; zastępuje dom, stodołę, podwórze
i `TornWattle`; płot `fence_1..4` na narożnikach ogrodu modelu, owce na skoszonej łące); Postój Kupców
(`world_merchant_waystation_01`, Kupiecki Trakt (111, 311) rot 322, nowe miejsce `waystation`, punkt odrodzenia
(120, 300) na placu). 17 obozów, 45 wpisów.
**Audyt ustawienia (2026-12-23, noc/audyt-a; Łąki z krainami i Wybrzeże Mgieł, tylko pomiar poza grą):**
narzędzie `tools/world_audit.luau <mapa>` (dojście, miejsca bez wyjścia, wiszące i zasypane części, nakładanie, NPC
i kotwice) i `tools/world_audit_mesh.py` (podłogi widoczne w GLB a grunt pod stopami). Poprawione: wszystkie `pads`
i `holes` w całym świecie stały 2 studnie za wysoko (`TerrainLayers.LIFT`; teraz `WorldModels.padFill`/`holeFill`),
schody strażnicy polnej pod pomostem, piasek w ładowniach Wraku Przemytników, plaża Zatoki Krabów, nabrzeże Portu
Mgieł, skraj trawy i skały przy latarni, trawa Kręgu Szeptów, łowisko we wraku. Drabiny strażnic i klifu przy wraku:
zrobione w noc/drabiny (niżej).

**Audyt chodzenia (2026-12-23, noc/audyt-b: Puszcza, Pustkowia, Szczyty i ich przełęcze; statycznie, bez gry):**
Skały Harpii i Turnie Wywern: szczelina bez kolizji między końcem rampy a płaskowyżem (gracz wpadał przez widoczną
skałę do dołu bez wyjścia) zamknięta, skała rampy stoi do samych jej brzegów, łuk harpii ma kolizję od spodu; krypta
Nawiedzonych Ruin: wycięcie zaczyna się pod schodami, nie przed nimi; Posągi Olbrzymów: z rozpadliny pod mostem wychodzi się
śnieżnym nasypem (nowe pole `bank` w `Hole`), zaspa w ślepym kącie za torsem, drzwi schroniska na wysokość gracza;
Osada Kultystów: teren podniesiony pod wzniesieniem na tyłach; Kuźnia Lawy, Grobowce, Turnie, Oaza, Cmentarzysko:
niewidzialne bryły wokół torów, kości, rusztowań i gruzu rozbite na ciasne pudła (`split`, `low`, `tier`
w `cluster_boxes`). Nowe głazy i szkielety: grupować tylko z `split`. Do sprawdzenia w grze: nic z tego nie było jeszcze oglądane w Studio.

**Pułapki (2026-12-23, noc/pulapki; tylko kolizja i narzędzia, pliki GLB bez zmian):** Turnie Wywern: dwie dziury między
słupami skały, z których nie dało się wyskoczyć, podniesione tak, że wystarczy skok (`pit_fill`
w `tools/kit/world_models.py`). `tools/world_audit.luau` mierzy teraz każde miejsce STUCK drugi raz, dokładniej (`pit=x,z`
dla jednego miejsca, `shift=0.5,0.5` przesuwa siatkę): TRAP to prawdziwa pułapka, „gets away” to wąski stopień skały,
z którego schodzi się bez trudu. Tak zmierzone półki Urwiska Jaskini i Starego Wyrobiska oraz szpary w Spalonych Ruinach
i przy Posągach Olbrzymów nie są pułapkami. Do sprawdzenia w grze: szpary szerokie na ok. 2,2 studa w Ruinach (za
dzwonnicą) i przy zachodnim posągu.

**Drabiny, korzenie i brakujący grunt (2026-12-23, noc/drabiny; tylko kolizja i teren, pliki GLB bez zmian):** drabiny,
po których da się wejść (`ladder_truss` w `tools/kit/world_models.py`): strażnice bandytów, goblinów i orków, obóz
traperów, bramy posterunków, klif i czatownia przy Wraku Przemytników, drabinki z wody w Przystani Rybaka i Zatoce
Krabów; pokłady strażnic mają podłogę i barierki, dachy i płótna są bez kolizji (głowa może przez nie przechodzić).
Czatownia przy wraku nie ma drabiny w modelu: wchodzi się po narożnym słupie. Serce Puszczy: zgrubna kolizja wielkich
korzeni, łuki i wejście wolne; schody i galeria na pniu nadal bez kolizji. Latarnia: podłoga pod północno-wschodnim
rogiem i pod półką trawy na zachodzie (koło `avoid` wraku 91 zamiast 100 plus dwa narożniki klifu). Osada Kultystów:
23 małe `pads` dopasowane do siatki gruntu (brodzenie z ok. 3000 kratek do 29, najgłębiej 1,4). Pilnuje tego
`tests/worldmodels.spec`. Do sprawdzenia w grze: wchodzenie po drabinach i zejście na pokład.

### Przygotowane przed oceną właściciela (2026-12-23)

Dwadzieścia modeli podpiętych na gałęzi `przygotowane/razem`, każdy w osobnym commicie „swiat (prepared)” (`prepared = true`
w `Data/WorldModels`): do gry wchodzą dopiero po ocenie. Tabela modeli, wypisywanie jednego i wydanie po ocenie:
`docs/zespol/swiat/PRZYGOTOWANE.md`. Modele Łąk są opisane niżej, przy swoich expowiskach.

<!-- prepared: wiszacy-most -->
- **Wiszący Most** (`wiszacy-most` v01, `world_hanging_bridge_01`, na `wiszacy_most` nad potokiem): most 62 × 14 na linach,
  wieże strażników, iglice bazaltu, skalna iglica z placem i ogniem, chata myta. Zastępuje most z `PassTerrain.props`
  (z poręczami: `BridgeRail`). Kanion przy moście ma tarasy ±44 (`hollows`), także bez modelu. Wschodnia poręcz ma
  przerwę na iglicę, brzegi przepaści i iglica mają niewidzialne ściany (z dna nie ma wyjścia). Elity obu przyczółków
  stoją na tarasach (liczby bez zmian). Na iglicy nie ma grupy.
<!-- (end wiszacy-most) -->

<!-- prepared: wies-mlynska -->
- **Wieś Młyńska** (`wies-mlynska` v01, `world_mill_village_01`, ziemia `millvale`, świat (-360, 1142), obrót 45): młyn z dwoma
  obracającymi się kołami, 6 chat, piekarnia, plac z lipą, pomost z pralnią. Zastępuje `VillageGreen`,
  `VillageCottage_1..7`, `Watermill`, `MillWheel` (`LandWriter` je pomija, gdy model stoi). Droga i most z gry zostają.
  Pady z `keep` wyrównują teren bez zmiany materiału; sześć dodatkowych podnosi brzeg za młynem, skrzydłem, okrągłą chatą
  i murkiem przy pomoście (spadał o 1-2.6). Postój wozu (-510.7, 1152.1) leży 45 studów poza modelem.
<!-- (end wies-mlynska) -->

<!-- prepared: kryjowka-przemytnikow -->
- **Kryjówka Przemytników** (`kryjowka-przemytnikow` v02, `world_smuggler_den_01`, hala tunelu `sciezka_przemytnikow`): statek
  przy nabrzeżu, dźwig, trzy poziomy galerii z mostami linowymi, kajuta herszta. Hala ma teraz r 45 i 40 wysokości, laguna
  r 22 (z niewidzialną ścianą pod skałą po wschodniej stronie), także bez modelu. Zastępuje rekwizyty hali z
  `TunnelWay.hallProps`; korytarz bez zmian, grupy potworów i liczby bez zmian. Drabiny to TrussPart, galerie i mosty
  mają niewidzialne poręcze, ładownia jest zasypana towarem (nie da się do niej wpaść).
<!-- (end kryjowka-przemytnikow) -->

<!-- prepared: stara-sztolnia -->
- **Stara Sztolnia** (`stara-sztolnia` v02, `world_old_adit_01`, hala tunelu `stara_sztolnia`): koło wyciągowe 50 studów w żarzącym
  się szybie, pochylnia na pomost +28, galeria i zerwany most +22, wieża windy, kryształowa ściana. Hala ma r 42 i 42
  wysokości, dwie pułapki odsunięte (s 88 i 202), także bez modelu. Szyb (22 studia) wycina `TunnelWriter` tylko z
  modelem (`Hall.shafts`); ma ścianę 6 wysokości i drabinę na zewnątrz. Zastępuje rekwizyty, szyny, wózek i kryształy
  hali. Na zachodni balkon pomostu trzeba przeskoczyć stojący wózek. Koło się nie kręci (tak jest w projekcie).
<!-- (end stara-sztolnia) -->

<!-- prepared: klify-nietoperzy -->
- **Klify Nietoperzy** (`world_bat_cliffs_01`, Mroczna Puszcza, Krwawe Urwiska): (738, -120), obrót 160, poziom 21 na
  płaskim placu tylko w otwartym świecie. Nie zastępuje żadnej budowli (nawis z gniazdami przy (616, -40) zostaje);
  grupa nietoperzy stoi w niecce. Źródło Czarnego Strumienia przesunięte na (672, -200), nowa odnoga drogi od traktu
  (696, 0) do łuku bramy. Półka na wschodniej ścianie wchodzi rampami 9 / 18 / 27 na punkt widokowy.
  2026-12-23: powiększone 1,1 raza i przesunięte na (738, -146); w głębi niecki stoi kryjówka Elity II „Szubieniczne
  Wzgórze” (Krwawy Pan Nocy, przedtem przy (564, 50)), źródło strumienia od (658, -222).
<!-- (end klify-nietoperzy) -->

<!-- prepared: gawra-czarnych -->
- **Gawra Czarnych Niedźwiedzi** (`world_bear_hollow_01`, Mroczna Puszcza, Niedźwiedzi Jar): (-736, 742), obrót 301.5,
  poziom -7.8, ślepy koniec wąwozu. Zastępuje trzy małe legowiska z generatora (`BearDen_1..3`); powalony olbrzym przy
  pszczelarzu i obóz zaginionych zostają. Dno wyrównane tylko w otwartym świecie, zewnętrzne skarpy modelu wchodzą
  w zbocza. Siedem ziemnych ramp prowadzi na półki i na pień, drabina na ambonę jest do wspinania. Drogi nie ma:
  dojście dnem wąwozu od obozu zaginionych.
  2026-12-23: powiększona 1,7 raza (`scale`), Elita we własnym kole z tyłu gawry; opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end gawra-czarnych) -->

<!-- prepared: zgnily-gaj -->
- **Zgniły Gaj** (`world_rotting_grove_01`, Mroczna Puszcza, Serce Lasu): (205, 622), obrót 15, poziom 7.8 na płaskim
  placu tylko w otwartym świecie. Nie zastępuje żadnej budowli; nory ghuli (też `GhoulBurrow_3`, cel zadania) i kratery
  zostają. Nowa wąska ścieżka (22, 488) → (60, 470) → (150, 500) → (188, 558) omija krater. Ziemne rampy na półki, dalej
  huby co ok. 3 studa zwykłym skokiem na wielki pniak i na drzewo po prawej. Staw żywicy tylko do oglądania.
  2026-12-23: powiększony 1,35 raza; przed wielkim pniakiem stoi kryjówka Elity II „Krąg Wisielców” (Serce Zgnilizny,
  przedtem przy (258, 228)).
<!-- (end zgnily-gaj) -->

<!-- prepared: gniazda-skorpionow -->
- **Gniazda Skorpionów** (`world_scorpion_nests_01`, Spalone Pustkowia, Wydmy Skorpionów): (404, 492), obrót 0, poziom 10
  w zachodniej dolinie wydm, wyrównanej tylko w otwartym świecie. Złamane kolumny (`Dunes_column_1`) ustępują przed kręgiem
  modelu; małe nory przy Spalonych Ruinach i na wydmach zostają. Droga od końca drogi na wydmy (420, 360) do wejścia.
  Pancerz jest pusty: przechodzi się między kleszczami i wchodzi pod grzbiet do lęgu. Liczba potworów bez zmian (8 stad),
  a mieszanka taka jak przedtem (1/3 mumii). Krąg modelu leży na pierwszej grupie łowiska, więc losowanie szło od nowa i
  dawało 70% mumii (kontrakt 31 zamiast 15); `roll = 42` w `Data/Areas/ashen` wybiera losowanie ze starym udziałem.
<!-- (end gniazda-skorpionow) -->

<!-- prepared: leze-bazyliszka -->
- **Leże Bazyliszka** (`world_basilisk_lair_01`, Spalone Pustkowia, Szlak Popiołu): (118, -246), obrót 203, poziom 1.4 na
  miejscu starej jamy (jama i zimna szczelina zasypane tylko w otwartym świecie). Zastępuje build `basiliskDen` i trzy
  skamieniałe woły wokół niego. Miejsce `basiliskDen` i krąg (80) przesunięte, kotwica `ash_basilisk_den` stoi przed paszczą
  (97.2, -275.2), lustro patrzy w paszczę (`basiliskJaw`). Droga od starej drogi królewskiej (166.8, -131) do wejścia.
  Model v02 (2026-12-26): podwórze stada za bramą, scena Elity na dwóch stopniach, schody wzdłuż lewego muru, tarasy po prawej.
<!-- (end leze-bazyliszka) -->

<!-- prepared: rowniny-salamander -->
- **Równiny Salamander** (`world_salamander_springs_01`, Spalone Pustkowia, Równiny Salamander): (-618.5, 180), obrót 12, na
  wyrównanej równinie nad zimną szczeliną (tylko otwarty świat). Nie zastępuje żadnego nazwanego buildu. Miejsce
  `salamanderSprings`, krąg 90, odnoga od drogi miasta (-637, 81) - (-631, 111). Baseny są pełne do tafli, po której się
  brodzi, brzegi 0.6 wyżej; bazaltowe schody to pochyłe rampy aż na najwyższy basen (39.5). W wąskich szczelinach za
  schodami leżą niewidoczne podłogi, żeby nikt tam nie utknął. Dwie grupy salamander stoją na placu, węzły zbierania
  przesunęły się poza krąg.
<!-- (end rowniny-salamander) -->

Lodowe Szczyty (kolizja skał czytana z siatki piętrami: `storey_boxes` w `tools/kit/world_models.py`):

<!-- prepared: twierdza-olbrzymow -->
* Twierdza Lodowych Olbrzymów (`world_giants_hold_01` + `world_giants_hold_keep_01`, jedna sztuka w dwóch plikach o
  wspólnym środku, (262, 150) rot 0, obóz `frostpeak_pass`): zastępuje trony; miejsce `thrones` stoi teraz na
  dziedzińcu u stóp schodów (262, 114), bo towarzysz zadania idzie najwyżej 220. Południowa Grań przedłużona jako góra
  za twierdzą, obszar przełęczy poszerzony, odnoga drogi do bramy. Dwie grupy olbrzymów: dziedziniec (promień 38) i
  górny dwór 24 wyżej (nowe pole `camp.upper`: druga grupa obszaru na piętrze), elita przy kuźni. Rampy dla graczy
  obok schodów olbrzymów i na mury (48).
<!-- (end twierdza-olbrzymow) -->
<!-- prepared: leze-wyrmow -->
* Leże Lodowych Wyrmów (`world_wyrm_lair_01` + `world_wyrm_lair_bones_01`, jedna sztuka w dwóch plikach o wspólnym
  środku, (650, −484) rot 90, obóz `frostpeak_wyrmspire`): zastępuje `wyrmBones` i `wyrmObelisk`, miejsca zadań i kotwice
  zostają. Kościany Szlak kończy się pod bramą z żeber, niecka to teren, Krąg Obrzędu stoi w północnym przejściu. Wyrmy
  na placu, smocze pomioty u stóp schodów tarasu (`camp.upperKind`), Elita przed jaskinią lęgu.
<!-- (end leze-wyrmow) -->
<!-- prepared: jaskinie-yeti -->
* Jaskinie Yeti (`world_yeti_caves_01`, Zbocza Yeti, (−168, −702) rot 180, obóz `frostpeak_slopes`): zastępują
  `yetiDen` (miejsce przesunięte na środek niecki, krąg 96), krótka odnoga od drogi do Groty do lodowej bramy, wejście
  na oba tarasy śnieżną rampą; dwie grupy Zboczy wylosowane na nowo, kontrakty przeliczone.
  2026-12-23: powiększone 1,32 raza (`scale`), środek (−166, −702): yeti w kole 24, przy lodowej bramie Elita (Yeti Starszy) w
  kole 18; górna półka wyrównana na 92 studach, odnoga drogi przesunięta na zachód od ścian. Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end jaskinie-yeti) -->
<!-- prepared: dolina-wilkow -->
* Dolina Lodowych Wilków (`world_ice_wolf_valley_01`, (−470, 245) rot 90, obóz `frostpeak_valley`): nic nie zastępuje,
  Skała Wycia, obóz traperów i półka panter zostają; nowe miejsce `iceWolfValley` z kręgiem 90, półka wycięta w zboczu.
  Śnieżna rampa, lodowy most i dno rozpadliny do przejścia; grupy i węzły doliny wylosowane na nowo, kontrakty
  przeliczone.
  2026-12-23: powiększona 1,5 raza (`scale`), środek (−432, 245): stado w kole 24, przed północnymi jaskiniami kryjówka
  Elity II `frostpeak_frozencamp` (koło 18, śnieżna pantera; było (−554, −34)), nowa nazwa „Lodowe Legowisko”, bo
  obozu tu nie ma. Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end dolina-wilkow) -->
<!-- prepared: krysztaly-jeziora -->
* Kryształowe Serce Jeziora (`world_crystal_heart_01`, (289, 634) rot 0 na lodzie y 22, obóz `frostpeak_lake`):
  zastępuje `crystals` (trzy małe kryształy przy brzegu ustępują kręgowi 90); kotwica zadania `crystal_garden`
  („Serce pod lodem”) stoi teraz na wolnym lodzie przed jaskinią (289, 620), kamera przerywnika ma wolny kadr;
  zejście ze stromego brzegu to rampa terenu z odnogą od drogi patrolowej. Przejścia: jaskinia na wylot i pętla po
  krach z dziobem i pokładem kutra. Przeręble traperów zostają wolne. Puls serca (tween u klienta) nie jest zrobiony.
  2026-12-23: powiększone 1,28 raza (`scale`), środek (306, 638): żywiołaki w kole 24 na lodzie przed jaskinią, obok
  Elita (Żywiołak Zamieci) w kole 18; rampa z brzegu i odnoga drogi na x 306, `crystal_garden` (306, 621). Opis:
  `WIEKSZE-MIEJSCA.md`.
<!-- (end krysztaly-jeziora) -->

**Większe miejsca Pustkowi i Wybrzeża (2026-12-23, gałąź `wieksze/pustkowia`; pliki GLB bez zmian, w Studio nieoglądane).**
Skala w `Data/WorldModels`, koła w studach (największe / drugie); opis metody: `WIEKSZE-MIEJSCA.md`.

| Miejsce | Skala | Przed | Po | Elita |
|---|---|---|---|---|
| Spalone Ruiny | 1,7 | 14 / 14 | 25,5 / 19,4 | Elita (ognisty chochlik) na targu |
| Leże Bazyliszka | 1,4 | 18 / 16 | 26,1 / 21,4; model v02 (2026-12-26): stado 31,3, Elita 25,6 | Elita na scenie przed paszczą |
| Równiny Salamander | 1,2 | 20 / 14 | 24,3 / 19,0 | Elita na zachód od placu |
| Gniazda Skorpionów | 1,25 | 21 / 16 | 26,1 / 19,2 | Elita przy wschodnich norach |
| Turnie Wywern | 1,33 | 19 / 16 | 24,2 / 19,0 | Elita II `ashen_bonenest` przeniesiona |
| Grobowce Pustyni | 1,48 | 18 / 18 | 23,7 / 20,2 | Elita II `ashen_sunkengrave` przeniesiona |
| Kuźnia Lawy | 1,22 | 22 / 15 | 27,5 / 19,0 | Elita (golem) na dziedzińcu |
| Martwa Oaza | 1,42 | 19 / 18 | 26,8 / 19,2 | Elita (hiena) za suchą niecką |
| Obóz Orków | 1,36 | 21 / 14 | 24,7 / 19,0 | Elita (ork) przy wschodnich jurtach |
| Zatoka Krabów | 1,46 | 16 / 15 | 33,0 / 18,1 | Elita (ropucha) na łasze piasku w płyciźnie |
| Wrak Przemytników | 1,15 | 24 / 16 | 28,0 / 18,0 | Elita (bandyta) między rufą a klifem |

- `ashen_bonepit` zostaje na swoim miejscu: przez dziedziniec kuźni idzie droga, a kryjówka musi stać 14 studów od niej.
- Kuźnia orków stoi teraz po zachodniej stronie płaskowyżu; iglica (390, -430) przy turniach jest usunięta.
- W Zatoce Krabów przejście z wąwozu na plac ma tylko 6 studów (było 4): zwężają je kopiec muszli i kłoda z modelu. W Grobowcach Pustyni między placem
  a kryjówką jest 8 studów.

## 10. Klimat expowisk: miejsce mówi, kto tu mieszka

Właściciel 2026-12-15 12:33: każde expowisko ma wyglądać i działać jak dom swoich potworów, nie jak polana z
losowymi stworami. Potwory z Tripo na Łąkach zostają (na razie). Każde expowisko dostaje w S4 swojej krainy
**scenę** (kilka modeli z §9, każdy osobny subagent) i, gdzie pasuje, **zachowanie grupy** (`programista` +
`balansista`). Ocena: karta z ujęciem z drogi + krótki film z potworami w ruchu.

**Szepczące Łąki (pełna lista):**

| Expowisko | Scena (modele) | Zachowanie potworów |
|---|---|---|
| Kupiecki Trakt / Obóz Bandytów | trakt z przewróconym, obrabowanym wozem kupca, rozsypane skrzynie i beczki, zasieki z kłód na drodze, obóz w lesie z namiotami i stosem łupów, klatka z jeńcem (kupiec, do uwolnienia w zadaniu), czatownia na drzewie | bandyci czatują przy wozie i wybiegają z zasadzki z obu stron drogi; herszt siedzi w obozie przy łupach |
| Wilcze Wzgórza | legowisko w skałach, ogryzione kości zwierzyny, wydeptane ścieżki w trawie, samotne drzewo do wycia | wilki chodzą **watahą** (przewodnik + 3–5), krążą po stałej trasie po wzgórzach; zaatakujesz jednego, rusza cała wataha; wieczorem wycie |
| Gobliński Obóz / Gobliński Kopiec | styl **chciwych złodziei złota**: krzywe szałasy z łat i desek, palisada z pali, sterty kradzionych błyskotek (kielichy, świeczniki, korony z blachy), worki i rozsypane monety, skrzynie z wyłamanymi zamkami, wóz z kradzionym towarem, kocioł nad ogniem, pułapki | gobliny kręcą się przy łupach i ogniskach, zwiadowca na palisadzie podnosi alarm; goblin z workiem złota ucieka, gdy oberwie |
| Polana Królików | nory w pagórkach, koniczyna, płotek pola marchewek | króliki uciekają, wyskakują z nor |
| Żabie Oczko | staw z sitowiem, kładka, liście grzybieni | ropuchy siedzą na liściach i wskakują do wody |
| Dębowy Las | stare dęby, dziki ryj w ziemi, żołędzie, powalony pień | dziki ryją i szarżują, gdy podejdziesz za blisko |
| Krucze Pole | zaniedbane pole, strach na wróble, padlina zwierząt bez krwi, stary płot | kruki siedzą na płocie i strachu, zrywają się stadem |
| Stare Wyrobisko | rusztowania, wózki na szynach, rozbite skrzynie z rudą, zawalony szyb | potwory wychodzą z szybu i zza wózków |
| Niedźwiedzi Jar | wodospad, legowisko w jaskini pod skałą, rozbity ul z miodem | niedźwiedź pilnuje legowiska, młode trzymają się blisko |

**Pozostałe krainy (ta sama zasada; pełne listy w S4 danej krainy):** Osada Kultystów = ołtarz, świece, sztandary,
kultyści w kręgu przy rytuale; Trolle Bagno = chaty na palach, kości ryb, trolle śpią i budzą się na hałas;
Nawiedzone Ruiny = mgła i widma krążące po ruinach; Obóz Popielnych Orków = kuźnia, palisada, bębny, patrole;
Turnie Wywern = gniazda na szczytach skał, wywerny krążą i nurkują; Pola Golemów = rozbite golemy, które wstają;
Zbocza Yeti = jaskinie śnieżne, yeti rzuca śnieżkami/głazami; Skały Harpii = gniazda, harpie nurkują stadem.

Zasada stała: każda frakcja ma własny, od razu rozpoznawalny styl (bandyci = zasadzka na trakcie i łupy z wozów,
gobliny = chciwi złodzieje złota i błyskotek, kultyści = rytuał, orkowie = wojenny obóz). Nic z krwią ani ranami (padlina = kości i pióra), sceny ze zrabowanymi towarami opowiadają historię
bez słów i mogą prowadzić do zadań (jeniec bandytów, zaginiony kupiec).

**Później (nie teraz):** potwory na nowo w Blenderze, jeden subagent na potwora, każdy z kompletem animacji (chód,
atak, cios, śmierć) i do sprawdzenia przez właściciela w Blenderze przed przyjęciem. Osobny etap po S4, kraina po
krainie; Łąki zostają z modelami z Tripo.

## 11. Więcej potworów na expowiskach

Właściciel 12:39: na expowiskach ma być więcej potworów niż dziś, dynamicznie. Zasady (liczby ustala `balansista`
w S4/S6, wydajność sprawdza `dyrektor-tech`):
- Expowisko = 2–4 grupy po 4–8 potworów zamiast pojedynczych sztuk; razem ok. 1,5–2× potworów niż dziś.
- Grupy się ruszają: watahy i patrole chodzą po swoich trasach, część potworów krąży po drodze między
  expowiskami (zaczepka po drodze), reszta pilnuje swojego miejsca (obóz, legowisko).
- Szybsze odradzanie przy wielu graczach; dziś działa już losowe miejsce i rozmiar grupy przy odrodzeniu
  (`Data/Spawns`, notatka spawny 12-09).
- Budżet: potwory poza ok. 160 studami od gracza są tylko sylwetką (`MonsterViewController`), więc więcej potworów
  kosztuje głównie serwer; S1 mierzy to razem z terenem.
- **S6 (2026-12-17, zrobione w kodzie):** `Logic/MonsterBudget` + `Config.MonsterBudget`: grupy budzą się do 300 st. od
  gracza (śpią za 360), najbliższe dostają budżet pierwsze (`MaxActiveMonsters` 700 − 60 rezerwy), śpiące znikają po
  90 s albo od razu, gdy bliższe potrzebują miejsca; nowe grupy pojawiają się poza wzrokiem (wędrowne losują ukryte
  miejsce, stałe czekają do 12 s); limit sam spada, gdy AI serwera > 4 ms na klatkę. Pomiar i liczby: `docs/DECYZJE.md`
  (S6 budżet), `tools/diag/monster_budget.luau`. Do zmierzenia w Studio: AI ms na klatkę przy kilkuset potworach (`/monsters`).

## 12. Uwagi właściciela do v2/v3 (2026-12-15 ~13:25)

Układ v2 i wybrzeże v3 przyjęte. Do tego:
- **Rzeka Łąk do morza z ładnymi mostami.** Rzeka płynie z gór przez Łąki do morza, a w każdym miejscu, gdzie droga
  ją przecina, stoi osobny, ładny most (kamienny łukowy na trakcie, drewniany na bocznych drogach); każdy most to
  osobny model (§9). Na mapie v3 mosty są zaznaczone automatycznie na skrzyżowaniach dróg z rzekami.
- **Mroczny Bór nigdy płaski.** To wyżyna: wzgórza, tarasy, wąwozy, korzenie i skały; drogi wspinają się i
  schodzą, polany expowisk leżą na różnych wysokościach. Zasada dla `teren-kompozytor` w S4 Boru.
- **Każde miejsce potworów ma swoje otoczenie** (zasada §10 dla wszystkich krain), np.:
  - Kurhan Kultystów: budowle kultystów, ich własne wymyślone symbole i sztandary (żadnych prawdziwych symboli
    religijnych), ołtarz, kręgi świec.
  - Wiedźmie Moczary: chata wiedźmy z fiolkami i kotłami, nieudane eksperymenty (np. człowiek z głową królika),
    klatki, suszone zioła. Bez krwi i ran.
- **Skróty przez góry są trudniejsze:** Ścieżka Przemytników, Stara Sztolnia, Wiszący Most i Szlak Olbrzymów są
  wąskie, mają mocniejsze grupy i elity (i pułapki), więc są szybsze, ale ryzykowne.
- **Port Mgieł = małe miasteczko na wodzie:** pomosty nad wodą, domy na palach, chata rybaka, szkutnik, unikalne
  towary. **Lepsze wędki** kupuje się i ulepsza w porcie; podstawowa wędka jest w mieście.
- **Miejsce dla wątku „Rozbuduj łowienie i łowiska”** (`docs/zespol/lowienie/`): w Porcie Mgieł budka Mistrza
  Wędkarskiego przy molo (sprzedaż i ulepszanie wędek, przynęty, skup) i 3 punkty łowienia nad głęboką wodą:
  koniec mola, skały przy latarni, okolice Wraku Przemytników. Przystań Rybaka na Łąkach i rybak w mieście zostają
  z podstawową wędką. Ten plan nie stawia w porcie innego rybaka.
- **Wędkarstwo i alchemicy** dostają własne nowe wątki (zakłada koordynator); ten plan tylko rezerwuje im miejsce
  (port: wędki, alchemik: w mieście / osadach).

## 13. Rzeka przez miasto i 5 bram (układ miasta B, 2026-12-16)

Właściciel wybrał układ miasta B „Miasto Dwóch Brzegów” (gałąź `zespol/miasto/uklad-v1`,
`docs/zespol/miasto/UKLAD.md` §2 i §6). Mapa Łąk v4 jest do niego dopasowana:

- **Bieg rzeki Łąk:** z kanionu na północy (spod Gór, granica z Borem) w dół do **wodospadu w klifie Jaskini Mchów**
  (ok. x −100, z −800), potem **Wodną Bramą** w północnym murze (ok. x −135, z −470) do miasta: Staw Maga ze Skałą
  Maga, dwa ramiona wokół Wyspy Sukiennic, wypływ **Kratą Rzeczną** w południowym murze (ok. x +125, z +470), przy
  Moście Młyńskim. Za miastem rzeka skręca na południowy zachód, płynie **przez Wieś Młyńską** (młyn na rzece, most
  na drodze do Dębowego Lasu) i dalej starym korytem do morza, na zachód od Portu Mgieł. Wcześniej (v3) płynęła ok.
  500 st. na zachód od miasta.
- **Bramy i drogi Łąk** (współrzędne względem środka miasta, z mapy układu B):

  | Brama | Miejsce w murze | Droga |
  |---|---|---|
  | Brama Wąwozu | NW (−400, −285) | główny trakt do Posterunku Wąwozu i Wilczego Wąwozu (Bór) |
  | Brama Kupiecka | E (+470, +60) | główny Kupiecki Trakt (Obóz Bandytów, Stara Sztolnia) |
  | Brama Młyńska | S (−60, +450) | boczna droga do Wsi Młyńskiej, dalej Krucze Pole i Nadmorski Trakt |
  | Brama Wilcza | W (−465, +45) | boczna droga do Wilczych Wzgórz, ścieżka do Kryjówki Przemytników |
  | Furtka Królicza | SE (+350, +330) | ścieżka na Polanę Królików |

- **Żadna droga poza miastem nie przecina rzeki między miastem a wsią**: Brama Młyńska jest na zachodnim brzegu,
  rzeka płynie na wschód od drogi. Mosty poza miastem: we Wsi Młyńskiej i na Nadmorskim Trakcie (§12).
- Obrys miasta na mapie świata: ok. 940 × 905 st. (promień ok. 470), zamiast 800.
- Rysunki: `img/v4/laki.png`, `img/v4/okolice_miasta.png`, `img/v4/swiat_v4.png` (rysuje `tools/swiat/mapa_v2.py`).

**Zbudowane w S4 (2026-12-17, noc/laki-miasto, tylko z `VaelOpenWorld`):** Brama Wilcza i Brama Młyńska otwarte.
Za nimi **Dolina Młyńska** (`Data/Lands/millvale`): „ziemia” (land) Łąk poza ich kwadratem, kwadrat 1600 × 1600 st.
na południe od miasta (x −1000..600, z 600..2200; styka się z południową krawędzią miasta i z SW rogiem Łąk), bez
nowego id mapy (location.map = `meadows`). Drogi świata `brama_wilcza` i `brama_mlynska` (`Data/WorldWays`, `land`)
wcinają się od bram do krawędzi miasta na wysokości 10, dalej drogi ziemi: Młyński Trakt (zachodnim brzegiem rzeki, przy
kapliczce) do **Wsi Młyńskiej** (7 chat wokół studni, młyn wodny z kołem w rzece, drewniany most na drodze na wschód do
**Kruczego Pola**: zagroda, stodoła, pole ze strachem na wróble, dalej ruiny strażnicy na południowym wzgórzu); Wilczy
Trakt na **Wilcze Wzgórza** (kamienny krąg, wilcza nora), ścieżka do **kopca przemytników** pod zachodnimi klifami
(miejsce na Ścieżkę Przemytników), drogi do chaty drwala i do rybaka nad **Młyńskim Stawem**. Rzeka wychodzi Kratą
Rzeczną, płynie na SW przez wieś do stawu (poziom 0 jak w mieście); między miastem a wsią nie przecina jej żadna droga;
Wilczy Potok z brodem i mostkiem. Teren: `Logic/LandTerrain` (kształt jak region + 96 st. przejścia do krawędzi
sąsiadów), budowle `Logic/LandGen`, zapis `World/LandWriter` (po fillerze i przełęczach), testy `tests/lands.spec`.
Otwarte: stada/potwory w Dolinie, szkic minimapy i klientowy detal ziemi, powtórzone nazwy Wilcze Wzgórza / Krucze
Pole z obszarami Łąk (do przeniesienia w kolejnym kroku), Nadmorski Trakt dalej na południe.

**Łąki dookoła miasta (2026-12-17, noc/laki-dookola):** z otwartym światem miasto otaczają ziemie Łąk: N **Podgórze**
(`Data/Lands/foothills`), W **Owcze Pastwiska** (`sheepdowns`), S Dolina Młyńska, E kwadrat Łąk (bez zachodniego wału).
Bieg rzeki teraz: potok z kanionu w krawędzi Boru → **Biała Kaskada** (wodospad, ok. x 44, z −914) → staw pod kaskadą →
doliną Podgórza (drewniany most drogi doliny) → szczelina w niskim grzbiecie miasta (y 18 zamiast 55) → Wodna Brama →
miasto → Krata Rzeczna → Wieś Młyńska → Młyński Staw → odpływ zakręcającą szczeliną w południowych wzgórzach poza krawędź
Doliny (ku wybrzeżu; do podłączenia, gdy powstanie Wybrzeże Mgieł). Brama Wilcza: prosto na zachód do Rozstajów pod
Wiązem (Pasterski Trakt S → Wilczy Trakt Doliny, N → droga doliny Podgórza). Wilczy Wąwóz: wcięcie miasta → droga przez
Podgórze → kanion Boru (pas między kwadratami usunięty).

**TODO (scalenie noc/merge2, 2026-12-17):** kopiec przemytników w Dolinie Młyńskiej (świat ok. −860, 705: SW od
miasta) i wylot Ścieżki Przemytników po stronie Łąk (świat 892, −588: NE od miasta, `sciezka_przemytnikow` pkt 7) dzieli
ok. 2100 st. i całe miasto, więc tanie połączenie nie istnieje. Do decyzji: drugi tunel/ścieżka od kopca pod zachodnimi
klifami (nowa droga `shortcut`) albo przeniesienie kopca/opisu („miejsce na Ścieżkę Przemytników”) pod wylot na Łąkach.

## 14. Straż pól (2026-12-17, noc/straznicy)

Pomysł właściciela (2026-12-17, przyjęty): strażnicy pilnują pól zboża wokół miasta, żeby było widać, że pola są
chronione przed potworami Łąk. Dane `Data/FieldWatch`, reguły `Logic/FieldWatch`, serwer `FieldWatchService`, klient
`FieldWatchController`, test `tests/fieldwatch.spec.luau`.

| Strażnica | Gdzie (świat) | Droga, dokąd |
|---|---|---|
| przy Kupieckim Trakcie | (572, 100), wschodni skraj pierścienia pól | Kupiecki Trakt na Łąki, Polana Królików; miejsce Kamienia Mapy |
| pod Wąwozem | (−482, −786), Podgórze | droga do Wilczego Wąwozu (Bór) |
| Wilcza | (−708, 806), Dolina Młyńska | Wilczy Trakt na Wilcze Wzgórza |

- Każda: wieża (model `world_field_tower_01` z bramą, punktem widokowym i kamieniem teleportu, robiony w Blenderze;
  wejdzie wpisem `Data/WorldModels`, do tego czasu drewniana wieża zastępcza `World/FieldWatchPosts`), 2 strażników na
  posterunkach przy drodze, 1 patrol wzdłuż krawędzi pól (4 st./s, postoje na posterunkach). Nocą latarnie i pochodnie.
- Potwory: smycz już trzyma każdą grupę z dala od pól (dom > `leashMax` + 20 od upraw). Strażnicy odsyłają do domu
  potwora w pasie pól, jeśli żaden gracz go nie bije; przy potworze w 110 st. od wieży: róg, okrzyk, zwrot strażników.
- Wydajność: strona działa tylko przy graczu w 260 st. (śpi za 320), patrol liczony z czasu serwera po stronie klienta,
  strażnicy nie są potworami (budżet S6 bez zmian).
- Do zrobienia: wpis modelu wieży w `Data/WorldModels` po imporcie (wtedy wieża zastępcza znika sama); strażnicy na
  platformie widokowej, gdy model ją ma.

## 15. Łąki: modele łowisk przygotowane przed oceną (2026-12-23)

Modele podłączone na gałęzi `przygotowane/razem` (`docs/zespol/swiat/PRZYGOTOWANE.md`), każdy osobnym commitem (`prepared = true` w `Data/WorldModels`, plik GLB
w `art/zespol/swiat/<nazwa>/import/`). Póki pliku nie ma w grze, stoją budowle z generatora. Grunt pod modelami rysuje
serwer po siatce trawy modelu (`Geo.relief`, `World/WorldModelWriter`), dokładnie pod nią. Po wycofaniu któregoś commita
trzeba od nowa wygenerować dane zależne od miejsc (kontrakty, przybycia, zrzut wiki), jeśli test o to poprosi.

<!-- prepared: wilcze-legowisko -->
**Wilcze Legowisko** (`world_wolf_den_01`, Wilcze Wzgórza, (−365, 190), rot 0). Nowe miejsce `wolfTor`; szczyt pagórka
ścięty do poziomu 14. Zastępuje norę `WolfDen_3`, ścieżka watahy `WolfTrail_3` prowadzi teraz od bramy legowiska.
Samotne drzewo do wycia stoi tylko w modelu. Jedna z trzech watah łowiska mieszka na placu legowiska, liczba grup i
wilków bez zmian. Na Skałę Wycia wchodzi się rampą. To nie to samo co Wilcza Jama w Mrocznym Borze (klif z jaskinią).
2026-12-23: powiększone 1,5 raza (`scale`): wataha w bramie, Elita (Wilk) pod Skałą Wycia. Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end wilcze-legowisko) -->

<!-- prepared: matecznik-niedzwiedzi -->
**Niedźwiedzi Jar** (`world_bear_ravine_01`, (716, 300), rot 90, misa pod wodospadem). Zastępuje `Waterfall`, `FallsLedge`
i `UpperFalls`; z plikiem modelu gra zasypuje górny strumień za klifami, bez pliku działa stary wodospad. Bez obiektów
`jar_mrok` (za nim biegnie przejście do Jaskini Mchów), `jar_dno` i `jar_woda` (teren ma własne dno, staw i strumień).
Punkt odrodzenia przeniesiony z (680, 322) na (590, 284), przed wejście do jaru. Strumień przy jarze jest do przejścia w
bród. Grupa niedźwiedzi mieszka na dnie misy. Do sprawdzenia w grze: woda wodospadu w modelu jest nieruchoma; styk prawego
ramienia z rampą od obozu myśliwego; skały czoła przejścia do jaskini przy łuku modelu.
2026-12-23: bez powiększania (stoi w nim wejście do Jaskini Mchów); Elita (Niedźwiedź Brunatny) przy potoku, z boku drogi do jaskini. Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end matecznik-niedzwiedzi) -->

<!-- prepared: ropuszy-mokradel -->
**Ropuszy Mokradeł** (`world_toad_mire_01`, (−330, 636), rot 90, za Żabim Oczkiem). Nowe miejsce `toadHall`, własny staw na
poziomie jeziora (do przejścia w bród), od punktu przybycia prowadzi sucha grobla. Jezioro, łowiska, Przystań Rybaka i jej
wóz bez zmian (najbliżej 89 studów od jeziora). Ropuchy łowiska mają dom na wyspie. Wskazówka Wita w `side_venom` prowadzi
teraz przed mokradeł (`meadows.toadHall`), bo tam stoją ropuchy; Król Ropuch z `side_toads` nadal wychodzi graczowi
naprzeciw w dowolnym miejscu łowiska.
2026-12-23: powiększone 1,15 raza (`scale`): na suchej łące obok wejścia stoi kryjówka Elity II „Obóz Wnykarzy” (przedtem (−608, 368)). Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end ropuszy-mokradel) -->

<!-- prepared: debowy-las -->
**Dębowy Las** (`world_old_oakwood_01`, (−205, −560), rot 230, na kąpielisku dzików `wallow` w Starym Lesie). Zastępuje
`BoarWallow`; nowa dróżka od leśnej ścieżki do bramy. Łuk w pniu Dziadka Dębu i nora są otwarte, całą podkowę skałek da
się obejść górą, po hubach wskakuje się pod dziuplę sowy. Wataha dzików łowiska mieszka na polanie zamiast krążyć po
lesie (kontrakty bez zmian). Sągi drwala z zadania leżą poza modelem. Do sprawdzenia w grze: skoki po hubach, wodospad
modelu jest nieruchomy.
2026-12-23: powiększony 1,25 raza (`scale`): stado dzików w bramie, na polanie przed wielkim pniem kryjówka Elity II „Kłusownicza Zagroda” (przedtem (−18, −478)). Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end debowy-las) -->

<!-- prepared: polana-krolikow -->
**Polana Królików** (`world_rabbit_glade_01`, (−625, 190), rot 0, na południe od Kupieckiego Traktu). Nowe miejsce
`rabbitHill`, dróżka od traktu do bramy. Zastępuje `Warren_3`, `Warren_5` i `PastureBasket`. Ścieżką wchodzi się na szczyt
Kopca, do wielkiej nory da się wejść. Pierwsza godzina bez zmian: przybycie (−672, 0), odrodzenie (−700, 30) i truchło
`frost_carcass` stoją jak dotąd. Grupa królików mieszka na polanie; liczba grup i potworów łowiska ta sama, królików jest
teraz mniej więcej tyle, ile wilków, dawniej było ich mniej (dwa kontrakty przeliczone: króliki 4 → 5, wilki 8 → 6). Do sprawdzenia w grze: stoki kopca
(kolizja to kliny co 15 stopni), źródło w modelu jest nieruchome.
2026-12-23: powiększona 1,2 raza (`scale`): Elita (Wilk, bo króliki nie mają Elit) między ogrodem a wzgórzem. Opis: `WIEKSZE-MIEJSCA.md`.
<!-- (end polana-krolikow) -->

<!-- krucze-pole v02 -->
**Krucze Pole v02** (`world_crow_field_01` i `world_crow_field_grain_01`, (6, −16), rot 180, 2026-12-23, ocena 100). Krajobraz
ok. 280 na 225 studów leżący na prawdziwym terenie, bez zmiany wysokości (podstawa Y 7,07). Dwa pliki, bo całość ma 44 835
trójkątów, a jeden plik mieści 32 000: ziemia z budowlami i rośliny (bez kolizji i cienia). Zastępuje `WitheredField_1` i
`WitheredField_3`; młyn, jego kotwica, wóz i pozostałe pola bez zmian. Pod polami, ścieżkami i rowami teren jest pomalowany na
ziemię i błoto (paski w `Data/Terrain/meadows`), żeby trawa terenu nie przebijała. Obszar `meadows_crowfield` sięga teraz do
Z 105, grup jest 9: wrony na głównym placu, trzy stałe miejsca (dziki, bandyci, dziki), pięć grup w polach i Elita na końcu
północnej ścieżki. Stada omijają tylko lite rzeczy (`keep`). Suche drzewo i głaz ze szkicu stały na leśnej ścieżce: w
eksporcie drzewo jest 11 studów na wschód, głaz 10 na zachód. Bez ozdobnych wron. Do sprawdzenia w Studio: trawa na skrajach
pól i widoczność zboża z obu stron (włącza ją `tools/studio/sort_imports.luau`).
**Od v03 (2026-12-26):** spalone gospodarstwo na tarasach zamiast płaskiego pola: wąwóz drogi, plac z klepiskiem, czarny dąb na skale, stodoła,
wiatrak wieżowy, krąg Elity pod ogromnym strachem na wróble. Teren pod nim pochodzi z modelu (`Data/Lands/CrowGround`, pisze go
`art/zespol/swiat/krucze-pole/teren_do_gry.py`). Elita stoi w kręgu (58, −50), dziki na końcach tarasów, zbóje za skałą. Trójkąty 33 299
(44 835 przedtem). Opis: `WPISY.md` modelu.
<!-- (end krucze-pole v02) -->

## Strony ścianek: sprawdzić każdy GLB świata przed wydaniem

Roblox rysuje ściankę tylko z przodu, Blender z obu stron, więc odwróconej ścianki nie widać na zwykłym renderze, a w grze jest
tam dziura. Po każdym eksporcie do `art/zespol/swiat/do_importu/` (także po ponownym: źródła i `build.py` starszych modeli
nadal mają odwrócone ścianki, poprawione są tylko pliki GLB do importu):

1. `python3 art/zespol/swiat/strony/strony.py --list plik.glb`: `closed` i `open` to błędy, pozostałe wiersze trzeba obejrzeć.
2. `--out KATALOG` zapisuje poprawioną kopię, `--take` i `--only` dodają lub wybierają wiersze ocenione na obrazku. Opcje użyte
   dla modeli z 2026-12-25: `art/zespol/swiat/strony/ocenione.txt`.
3. `strony/porown.py KATALOG stary.glb nowy.glb` rysuje przed i po z ukrytymi tyłami (z góry, z boku, z wysokości oczu). Obejrzeć.
4. `art/zespol/miasto/okna/porownaj_glb.py stary.glb nowy.glb`: nazwy, wymiary, trójkąty i materiały bez zmian.

Nie odwracać spodu dachu, który leży tuż pod dachówką, ani wnętrz (gawra, szyb, wydrążony pień): są dobrze.
`okna/sprawdz_belki.py` liczy tylko zamknięte bryły i na modelach świata często się myli, dlatego nie wystarcza.
Pojedyncze kłosy, źdźbła i liście rysuje z obu stron `tools/studio/sort_imports.luau` (`BOTH_SIDES`).
W nowym `build.py` uważać na `strip(m, A, B)`: przód zależy od tego, która krawędź jest pierwsza (udeptane ścieżki Yeti i
Doliny Wilków leżały przodem w dół), oraz na boki płyt układanych w pierścień (Kuźnia Lawy).
