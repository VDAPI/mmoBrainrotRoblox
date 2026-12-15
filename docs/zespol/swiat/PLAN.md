# Otwarty świat: plan (obszar `swiat`)

> Właściciel 2026-12-15 12:11: gra bardziej „open space”, bez typowego skakania portalami po małych, kwadratowych
> mapach; ścieżki, którymi się idzie, a zejście z nich blokują góry, skały i potwory. „Zróbmy to raz, a porządnie.”
> 12:13 wybrał na karcie: **jeden ciągły świat z przełęczami** (krainy stykają się, przejście pieszo bez wczytywania;
> jaskinie, bossy i arena zostają osobno, kamienie teleportu zostają).
>
> Ten plik to plan, nie kod. Szkic: `img/szkic-swiata-v1.png`, przykład drogi: `img/przyklad-drogi.png`
> (rysowane przez `tools/swiat/*.py`). Każdy etap niżej to osobny wątek-Producent wg `docs/ZESPOL.md`.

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

## 2. Układ świata (szkic v1, do oceny)

Północ u góry. Wymiary przybliżone, w studach (1000 studów ≈ 1 min pieszo przy ~16 st/s, koń 2,0–2,6× szybciej).

| Kraina | Poziomy | Gdzie | Rozmiar (dziś → plan) | Charakter granic |
|---|---|---|---|---|
| Miasto | – | środek doliny Łąk | 800 → 800 (bez zmian w środku) | mury z 4 bramami, z każdej wychodzi prawdziwa droga |
| Szepczące Łąki | 1–20 | dolina wokół miasta, południe | 2016² → ok. 5000 × 3000 (ok. 3× pola) | od północy grzbiet gór i klify z lawą (widać dym wulkanu) |
| Mroczny Bór | 20–45 | północny zachód | 1952² → ok. 3000 × 2500 (ok. 1,6×) | od północy wysokie szczyty (widać śnieg końcówki gry) |
| Spalone Pustkowia | 45–70 | północny wschód | 1952² → ok. 3000 × 2500 (ok. 1,6×) | od Łąk klify i lawa, od Boru rzeka w kanionie |
| Lodowe Szczyty | 70–100 | cała północ, „tylna ściana świata” | 1984² → ok. 7000 × 2000 (ok. 3×) | brzeg świata: lodowiec i szczyty |

**Przełęcze (jedyne przejścia między krainami, każda to scena „wow”):**
1. **Wilczy Wąwóz** (Łąki → Bór, lvl 20): leśny wąwóz ze starą strażnicą na przełęczy.
2. **Spalony Bród** (Bór → Pustkowia, lvl 45): rzeka w kanionie, las przechodzi w spalone kikuty, kamienny bród.
3. **Popielne Schody** (Pustkowia → Szczyty, lvl 70): wspinaczka po zboczu wulkanu, popiół przechodzi w śnieg.

Kolejność krain zostaje taka jak dziś (`docs/SWIAT.md` §1), więc expowiska, potwory, jaskinie i bossy nie zmieniają
poziomów. Granice Łąki–Pustkowia i Bór–Szczyty są zamknięte, ale **widoczne** (wulkan i ośnieżone szczyty widać z
miasta): gracz od pierwszej minuty widzi, dokąd kiedyś dojdzie.

**Co zostaje osobno (portal / tunel):** 12 jaskiń (wejście pieszo tunelem, portal w hali jak dziś,
`Data/CaveTunnels`), 4 komnaty bossów, arena, Plac Czempionów zostaje w mieście. Kamienie teleportu i Kamień Mapy
działają dalej (lista krain i miejsc, `Logic/StonePlaces`).

**Szybka podróż w zamian za portale z bram miasta:** na każdej przełęczy i w 1–2 osadach na krainę jest
**posterunek** (NPC, punkt odrodzenia, wóz/stajnia). Wóz wozi tylko do posterunków, które już odwiedziłeś (za drobne
złoto), więc pierwszy raz zawsze idziesz pieszo, a potem nie tracisz czasu.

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

1. Układ jak na szkicu (Łąki na południu wokół miasta, Bór NW, Pustkowia NE, Szczyty na północy)? *Domyślnie: tak.*
2. Wejście na wyższą krainę: tylko ostrzeżenie i mocne potwory, czy zamknięta brama do danego poziomu?
   *Domyślnie: ostrzeżenie.*
3. Wóz z posterunku do odwiedzonych posterunków za drobne złoto? *Domyślnie: tak.*
4. Wielkość: Łąki i Szczyty ok. 3× większe niż dziś, Bór i Pustkowia ok. 1,6×? *Domyślnie: tak, korekta po S6.*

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
| Lodowe Szczyty | Iglica Wyrmów | ruiny Smoczej Świątyni, Lodowa Strażnica, posągi olbrzymów na przełęczy, chata nad zamarzniętym jeziorem, gniazda harpii, kości mamuta (bez krwi) | ośnieżona sosna, bryła lodu, lodowy kryształ, zaspa, lodowa skała |

**Gotowe paczki:** tylko darmowe CC0 (np. Quaternius, Kenney), tylko jako baza do przeróbki w Blenderze i tylko gdy
po przeróbce pasują do przewodnika stylu; płatnych paczek nie kupujemy (właściciel 2026-10-20). Punkty orientacyjne
i przełęcze zawsze robimy od zera, bo to one mają być niepowtarzalne. Paczka idzie najwyżej na kit powtarzalny
(drzewa, skały, płoty), i też przechodzi przez krytyka i kartę. Nic z krwią ani ranami (`tools/icons/content_block.json`).

Kolejność: elementy danej krainy robimy w S4 tej krainy (po szarym terenie, żeby znać miejsce i skalę), przełęcze i
punkty orientacyjne w S5. Wyjątek: punkty orientacyjne widoczne z miasta (wulkan, szczyty, Iglica w sylwetce) mogą
iść wcześniej, równolegle z budową miasta.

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
