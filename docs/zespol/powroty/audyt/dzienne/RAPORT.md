# Audyt: zadania dzienne i tygodniowe (Vaelthorn)

Autor: projektant systemów (audyt, faza 1). Tylko czytałem repo, nic nie zmieniałem.
Makiety: `makieta.png` (nowe okno i linia HUD), `makieta2.png` (teraz vs po).
Zakres: zestaw dzienny, zestaw tygodniowy, zlecenie na bossa w tygodniu, polowania na jeden gatunek (`prey`),
nagrody, seria dni, reset, panel „Minutniki” w HUD, wpisy w dzienniku i na tablicy.

---

## (a) Jak to działa teraz

1. Każda postać dostaje codziennie o 00:00 UTC (u nas 1:00 w nocy) **4 zlecenia dnia** losowane z 12 rodzajów: jedno
   bojowe (polowanie, polowanie na jeden gatunek, elity, loch, wydarzenie), jedno zbierackie (zioła, ruda, ryby), dwa
   dowolne (też kowal, rozkładanie, oddanie zadań, pojedynki). Raz dziennie można jedno zlecenie zamienić.
2. Zlecenia są aktywne od razu. Postęp liczy się sam, ale **nagrodę odbiera się tylko przy tablicy na placu w mieście**,
   każde zlecenie osobnym przyciskiem „Odbierz”.
3. Nagroda za jedno zlecenie: ok. 9% poziomu EXP, złoto 40 + 20 × poziom, 2 pyły esencji. Ostatnie odebrane zlecenie
   daje dodatkowo **premię za komplet**: 5–11% poziomu EXP (rośnie z serią do 7 dni), 2 błogosławieństwa i 2–3
   Smocze Odłamki (raz na konto dziennie, od 10. poziomu).
4. W poniedziałek o 00:00 UTC przychodzą **3 zlecenia tygodnia** (większe: 120+ zabić, 30 zbiorów, 10 pojedynków itd.)
   z premią 20% poziomu i 8 odłamków, a obok osobne **zlecenie na bossa** (2 wygrane w lochu najwyższego bossa).
5. Gracz widzi zlecenia w 5 miejscach: panel „⌛ Minutniki” w HUD (razem z minutnikami Elit II), tablica na placu
   (zakładki Dzienne / Tygodniowe pod blokiem zleceń łowieckich), dziennik (zakładki Dzienne, Tygodniowe, a zlecenie
   na bossa w zakładce Bossowie), karta na mapie świata i znak „?” nad tablicą. Do tego toast przy każdym wykonanym.
6. Na nowej postaci panel jest domyślnie zwinięty (telefon: cały panel, PC: grupy dnia i tygodnia), więc gracz widzi
   jedną linijkę „Minutniki 0/4 · 7:42” i nikt mu nie mówi, co to jest i gdzie stoi tablica.

Technicznie system jest porządny (testy, seria kontowa, ochrona przed podwójnym odłamkiem), problemem jest
**odczucie gracza**: za dużo miejsc, za dużo klikania, zadania za długie, a po wykonaniu nic nie woła „wróć jutro”.

---

## (b) Problemy

Wagi: **wysoka** = psuje sens pętli albo jest błędem, **średnia** = wyraźnie przeszkadza, **niska** = kosmetyka.

### Ma sens (pętla powrotu, nagrody)

| # | Problem | Gdzie | Waga |
|---|---|---|---|
| S1 | **Po odebraniu kompletu panel znika.** Gracz nie widzi „nowe za 7 h”, serii, ani co dostanie jutro. To jest dokładnie ten moment, w którym gra powinna powiedzieć „wróć jutro po dzień 5 serii”. | `src/client/UI/Screens/Hud/TimerPanel.luau:196` i `:208` (grupa pokazuje się tylko gdy `claimed < total`) | wysoka |
| S2 | **Zadania są za długie jak na „dzienne”.** Polowanie każe zabić 25 + poziom/4 potworów (26 na 5. poziomie, 45 na 80.), przy tempie ok. 50 s na zabicie z odpoczynkiem (tabela tempa w `docs/BALANS.md`) to 20–40 min jedno zlecenie. Cały zestaw to łatwo 1–1,5 h. Dobre gry celują w 15–25 min na cały dzień. | `src/shared/Data/Quests/Daily.luau:33`, `:44`; tygodniowe `src/shared/Data/Quests/Weekly.luau:229` (120 + poziom) | wysoka |
| S3 | **Na 100. poziomie EXP przepada.** Ok. 70% wartości nagrody to EXP; na maksymalnym poziomie gracz dostaje tylko złoto, pył i błogosławieństwa. Właśnie gracze końcówki najbardziej potrzebują powodu, by wracać. Tak samo postać „zamrożona” u Mnicha. | `src/server/Services/LevelService.luau:103-112` (`applyExp` przy maks. poziomie zwraca 0), nagroda `Daily.luau:148-153` | wysoka |
| S4 | **Tygodniowe mogą zablokować komplet.** Tygodniowe nie mają zamiany, a pula zawiera „10 pojedynków” bez znacznika PvP. Gracz PvE nie dostanie 8 odłamków. | `Weekly.luau:277-283`; brak filtra PvP dla tygodnia `src/shared/Logic/QuestLogic.luau:290-292`; zamiana tylko dla dnia `src/shared/Logic/Dailies.luau:102-118` | wysoka |
| S5 | **„Oddaj zadania” może być niewykonalne w końcówce.** Liczą się tylko fabuła, poboczne i zlecenia łowieckie, a tych jest skończona liczba (zlecenia łowieckie 1–99). Gracz 90+ z wszystkim zrobionym nie ma czego oddać. Jedna zamiana dziennie ratuje tylko, jeśli nie trafią się jednocześnie pojedynki. | `Daily.luau:115-123` (`handin`, n = 2), `Weekly.luau:284-291` (n = 8), liczenie `QuestLogic.luau:115-117` | średnia |
| S6 | **Błogosławieństwa z nagród są losowe względem klasy.** Linia zależy od poziomu modulo 5, więc mag na 41. poziomie dostaje „Wojownika”, a na 44. „Fortunę”. Nagroda za logowanie daje linię klasy i nigdy Fortuny, więc dwa systemy mają różne zasady. | `Daily.luau:142`, `:174`; `Weekly.luau:307`, `:314`; zasada logowania `docs/DESIGN.md` §20a | średnia |
| S7 | **Dwie osobne serie 7-dniowe** (logowanie i komplet dnia) z innymi zasadami przerwy. Gracz nie wie, która „seria” to która. | `src/shared/Logic/Dailies.luau:14` (`account.dailies`) obok `account.login` (`docs/DESIGN.md` §20a) | średnia |
| S8 | **Lista na cały dzień liczona z poziomu z rana.** Kto rano miał 5. poziom, a wieczorem 12., dalej ma polowanie na gatunek z łąki 5. poziomu (szare potwory, mało EXP). | `src/server/Services/QuestService.luau:115-118`, wybór łowiska `src/shared/Logic/Prey.luau:206-210` | średnia |
| S9 | Na niskich poziomach nagroda jest symboliczna: 9% poziomu na 5. poziomie to ok. 80 EXP, czyli 2 zabicia, a polowanie wymaga 26. Gracz 1–20 i tak awansuje z fabuły, więc dzienne nic mu nie dają oprócz złota. | `Daily.luau:144-153` | średnia |
| S10 | Samodzielne Łowy (auto) też nabijają zlecenia z zabijaniem, więc część „dziennych” robi się bez gracza. Nie jest to błąd, ale osłabia sens „codziennego rytuału”. | `src/server/Services/AutoGrindService.luau:473` (to samo zdarzenie zabicia co `QuestService.luau:921-932`) | niska |
| S11 | Odłamki z kompletu (2–3 dziennie) wyglądają skromnie obok 15 dziennie z VIP. Bez pay2win to w porządku, ale warto, żeby 7. dzień serii był wyraźnym „szczytem”. | `Daily.luau:159-165`, `src/shared/Config.luau:247` | niska |

### Wygodny

| # | Problem | Gdzie | Waga |
|---|---|---|---|
| W1 | **Odbiór tylko przy tablicy w mieście.** Gracz na łowisku musi wrócić do miasta, otworzyć tablicę i kliknąć. | `QuestService.luau:615-617`, `:670-672`, `:704-706` (`NearService(player, "quests")`) | wysoka |
| W2 | **Każde zlecenie osobno „Odbierz”**, bez „Odbierz wszystkie”. Dzień + tydzień + boss = do 9 kliknięć i zmiana zakładki. | `src/client/UI/Screens/QuestBoard.luau:445-447`, `:495-497`, `:532-534` | średnia |
| W3 | Otwarte zlecenie w dzienniku nie ma „◎ Mapa” do łowiska (jest tylko dla gotowego, do tablicy). Polowanie na gatunek mówi „zabij 9 rysi”, ale nie pokazuje gdzie. | `src/client/UI/Screens/QuestJournal.luau:404-408` | średnia |
| W4 | Na tablicy blok zleceń łowieckich stoi nad zakładkami dziennych i spycha je w dół (na telefonie widać 2 karty). | `QuestBoard.luau:1-19` (opis układu), `src/shared/Logic/WorldLayout.luau` (`questBoard`) | niska |

### Czytelny

| # | Problem | Gdzie | Waga |
|---|---|---|---|
| C1 | **„Minutniki” mieszają zadania z minutnikami Elit II.** Właściciel 2026-12-10 prosił o rozdzielenie questów i minutników, a zlecenia dnia (które są zadaniami) trafiły do minutników. Nazwa nic nie mówi nowemu graczowi. | `TimerPanel.luau:1-8`, tytuł `src/shared/Data/Localization/pl.luau:5139` | wysoka |
| C2 | **Nowy gracz się nie dowiaduje.** Domyślnie zwinięte (telefon: cały panel; PC: grupy dnia i tygodnia), brak pierwszego wprowadzenia, brak questa „idź do tablicy”. | `src/shared/Data/Folds/Hud.luau:14`, `src/shared/Logic/TrackerFold.luau:14-17` | wysoka |
| C3 | Zlecenie na bossa jest w dzienniku w zakładce „Bossowie”, a na tablicy w „Tygodniowe”. | `QuestJournal.luau:731-760` vs `QuestBoard.luau:509-535` | średnia |
| C4 | Jedno słowo na dwie rzeczy: „Zlecenia dnia” i „Zlecenia łowieckie” (zasada UI: jedno słowo na jedną rzecz). Toast „Zlecenie wykonane: Polowanie” nie mówi, czy to dzienne czy łowieckie. | `pl.luau:2110`, `:5141-5143`; `docs/UI-ZASADY.md` §3 | średnia |
| C5 | Wiersz gotowego zlecenia w panelu ma podwójny znaczek „✓ … ✓” (znak przed nazwą i ten sam znak jako postęp). | `TimerPanel.luau:182-183` | niska |
| C6 | Zlecenia na bossa nie ma w panelu HUD wcale (tylko lista tygodnia). | `TimerPanel.luau:205-216` | niska |

### Martwe opisy, niespójności w dokumentacji

| # | Problem | Gdzie | Waga |
|---|---|---|---|
| D1 | Komentarze mówią „3 zlecenia dziennie”, a jest 4. | `QuestService.luau:3-4`, `QuestBoard.luau:2`, `QuestJournal.luau:5` | niska |
| D2 | Zasady UI i DESIGN dalej opisują dzienne w tropicielu „Cele”, a od 2026-12-10 są w Minutnikach. | `docs/UI-ZASADY.md:107`, `docs/DESIGN.md:1440` | niska |
| D3 | Pętla nowego dnia sprawdza co 60 s: zabicia w pierwszej minucie po północy UTC idą jeszcze na wczorajszą listę. | `QuestService.luau:940-950` | niska |

---

## (c) Propozycja przebudowy: „Zlecenia dnia: 3 z 5 + Skrzynia dnia”

### Pomysł w jednym zdaniu
Codziennie **5 krótkich zadań do wyboru, robisz dowolne 3**, każde płaci od razu samo, a po trzecim **jednym
kliknięciem, gdziekolwiek jesteś**, otwierasz **Skrzynię dnia**, która rośnie z serią (drewniana → żelazna → złota
7. dnia). Po odbiorze panel nie znika, tylko pokazuje „Jutro: dzień 5, żelazna skrzynia · za 7:42”.

Skąd to: Genshin (4 krótkie zlecenia + nagroda u jednej osoby, 15 min), WoW (wybór z kilku zadań świata),
Duolingo i gry Roblox (seria z widoczną nagrodą jutro, ochrona serii), Margonem (klimat tablicy w mieście).
Wybór „3 z 5” załatwia od razu PvP, „oddaj zadania”, wydarzenia o złej porze i potrzebę zamiany.

### Co gracz widzi

**HUD (żelazo, jedna linia, osobno od minutników):**
`📜 Zlecenia dnia 2/3 · 7:42` → po trzecim: `📜 Skrzynia dnia gotowa!` (bursztynowy puls) → po odbiorze:
`📜 Jutro: dzień 5 · 7:42`. Klik / dotyk otwiera okno. Rozwinięte (PC, domyślnie): 3 wiersze najbliższych zadań.
„⌛ Minutniki” zostają tylko dla prawdziwych minutników (Elity II, później inne odliczania).

**Okno „Zlecenia dnia” (drewniana deska, zakładki Dzień / Tydzień), otwierane z HUD, z dziennika i z tablicy:**
- Góra: pasek serii 7 pieczęci (dzień 1–7), dzisiejsza podświetlona, pod nim „Nowe za 7:42” i (i) z zasadami.
- Środek: 5 kart w liście. Karta = ikona, nazwa (≤ 20 znaków), pasek postępu „6/9”, nagroda w jednej linii,
  przycisk „◎ Mapa” do łowiska / miejsca. Wykonana: ✓ i wyszarzona, z nagrodą już wypłaconą.
- Dół: karta Skrzyni dnia z nagrodą w ikonach i duży zielony przycisk **„Odbierz”** (aktywny po 3 z 5), obok „2/3”.
- Zakładka Tydzień: to samo w większej skali, „3 z 5” + zlecenie na bossa jako szósta, osobna karta „Wyzwanie
  tygodnia”, premia tygodnia jako „Skrzynia tygodnia”.

**Tablica na placu** zostaje jako miejsce w świecie: otwiera to samo okno (zakładka Dzień) + blok zleceń łowieckich w
osobnej zakładce. Dla klimatu i ruchu w mieście: przy tablicy **„Zamień”** działa 2 razy zamiast 1 (zamiana poza miastem
nadal 1). To powód, żeby czasem zajrzeć do miasta, ale nie przymus.

### Ile zadań i jak długie
- Dzień: 5 do wyboru, liczy się 3. Cel: **5–8 min na zadanie, cały dzień ok. 20 min.**
  - Pula: polowanie (12 + poziom/10 zabić, było 25 + poziom/4), polowanie na gatunek (6–12), elity (3), zioła (8),
    ruda (6), ryby (4), kowal +1 (1), rozkładanie (5), wydarzenie świata (1), loch (1, od 18.), pojedynki (2, tylko jedna
    karta PvP na dzień, nigdy dwie), oddaj zadania (1, tylko gdy postać ma co oddać).
  - Losowanie: zawsze ≥ 2 bojowe, ≥ 1 zbierackie, ≥ 1 „miejskie” (kowal, rozkładanie, oddanie).
  - Łowisko dobierane **w chwili, gdy gracz zaczyna dane zadanie** (pierwsze zabicie / otwarcie okna), z bieżącego
    poziomu, nie z rana.
- Tydzień: 5 do wyboru, liczy się 3, cel ok. 2 h na cały tydzień (polowanie 60 + poziom/2 zamiast 120 + poziom).
  Zlecenie na bossa bez zmian (2 wygrane), ale widoczne w tej samej zakładce.

### Nagrody (liczbowo, propozycja do sprawdzenia przez balansistę)
Udziały EXP liczone od EXP potrzebnego na poziom, jak teraz.

| Co | Teraz | Propozycja |
|---|---|---|
| Jedno zadanie dnia | 9% poz., złoto 40 + 20 L, 2 pyły | **10% poz.**, złoto 50 + 25 L, esencja pasma (pył ×2 do 19., odłamek ×1 od 20., kryształ ×1 od 70.); **wypłata od razu** |
| Skrzynia dnia | 5–11% poz., 2 błog. (linia losowa), 2–3 ◆ | **12% + 2% × dzień serii (do 7) = 14–26% poz.**, 2 błogosławieństwa **linii klasy**, ◆ **2 (dni 1–4), 3 (dni 5–6), 5 (dzień 7)** |
| Cały dzień (pełna seria) | 47% poz., ok. 60–90 min | **56% poz., ok. 20 min** |
| Tydzień: zadanie | 25% poz., złoto 2 × (50 + 30 L) | bez zmian, wypłata od razu |
| Skrzynia tygodnia | 20% poz., esencja, 8 ◆ | bez zmian (20%, 8 ◆) + 1 losowy kosmetyk z puli tygodniowej co 4. tydzień serii |
| Odłamki max / tydzień | 29 | 2×4 + 3×2 + 5 + 8 = **27** (nie więcej niż teraz) |
| Poziom 100 i postać zamrożona | EXP przepada | **EXP zamienia się na złoto ×3 i +1 kryształ esencji**, skrzynia daje dodatkowo 1 Kamień Przemiany |

Przykłady (EXP na poziom: 5. poz. ok. 900, 30. ok. 25 700, 80. ok. 165 700):
- **Lv 5**: zadanie +90 EXP i 175 zł (ok. 1/10 poziomu, ale 6 min, nie 25), skrzynia 1. dnia +130 EXP i 2
  błogosławieństwa. Odłamków jeszcze nie ma: skrzynia pokazuje kłódkę „◆ od Lv 10”, żeby gracz wiedział, na co czeka.
- **Lv 80**: zadanie +16 600 EXP i 2 050 zł, skrzynia 7. dnia +43 000 EXP, 2 błogosławieństwa, 5 ◆. Cały dzień ok.
  0,56 poziomu w 20 min, czyli ok. 2× wydajniej niż zwykłe bicie: warto codziennie, ale nie zastępuje gry.
- **Lv 100**: zadanie 7 650 zł (2 550 × 3) + kryształ, skrzynia złoto + Kamień Przemiany + ◆. Nadal powód do powrotu.

### Seria bez frustracji
- Jedna **„Pieczęć ochronna” na tydzień**: jeden opuszczony dzień nie zeruje serii (seria stoi, nie rośnie).
  Na pasku serii widać ją jako tarczę. Gracz pracujący / szkoła nie traci tygodnia przez jeden wieczór.
- Seria liczona na konto (jak teraz), Skrzynia dnia raz na postać, odłamki raz na konto (jak teraz).
- Do ustalenia z audytem logowania (`/home/user/audyt/logowanie`): **jedna wspólna seria** zamiast dwóch (pytanie 1).

### Telefon
- HUD: jedna linia 52 px (wysokość nagłówka telefonu już tyle ma), dotyk otwiera okno.
- Okno: karty 1 kolumna, każda 64 px wysokości, „◎” i „Zamień” po 44 × 44 px, „Odbierz” pełna szerokość 52 px na dole
  (przyklejony, zawsze widoczny, nie trzeba przewijać).
- Szczegóły zadania (dokładny potwór, łowisko, zasady) pod (i) / przytrzymaniem karty.

---

## (d) Szybkie poprawki vs większa przebudowa

**Szybkie (1 sesja, małe ryzyko):**
1. Panel nie znika po komplecie: linia „Jutro: dzień N · 7:42” (S1). `TimerPanel.luau:196`.
2. Błogosławieństwa linii klasy, bez Fortuny (S6). `Daily.luau:174`, `Weekly.luau:314`.
3. Znacznik PvP dla tygodniowych pojedynków i jedna zamiana tygodniowa (S4).
4. „Odbierz wszystkie” na tablicy (W2) i „◎ Mapa” na otwartych zleceniach w dzienniku (W3).
5. Zlecenie na bossa w tej samej zakładce w dzienniku i na tablicy (C3) oraz w panelu (C6).
6. Podwójny ✓ (C5), stare komentarze i dokumenty (D1, D2).
7. Na 100. poziomie EXP z dziennych zamienia się na złoto (S3, prosta wersja).

**Większa przebudowa (2–3 sesje):**
1. „3 z 5” zamiast „4 obowiązkowe + 1 zamiana” (dzień i tydzień), krótsze zadania (S2, S5).
2. Wypłata zadania od razu + Skrzynia dnia odbierana wszędzie (W1), tablica jako bonus („Zamień” ×2).
3. Osobny panel HUD „📜 Zlecenia dnia”, „Minutniki” tylko dla minutników (C1).
4. Okno „Zlecenia dnia” z paskiem serii i skrzynią (zamiast trzech różnych widoków: tablica, 2 zakładki dziennika).
5. Wprowadzenie dla nowego gracza: na 5. poziomie (koniec samouczka) toast + strzałka do tablicy raz, panel na
   telefonie rozwinięty do pierwszego odbioru skrzyni (C2).
6. Pieczęć ochronna serii, łowisko dobierane z bieżącego poziomu (S8), opcjonalnie wspólna seria z logowaniem (S7).

---

## (e) Pliki do zmiany w fazie 2

Dane i zasady:
- `src/shared/Data/Quests/Daily.luau` (pula, długości, nagrody, skrzynia, linia klasy)
- `src/shared/Data/Quests/Weekly.luau` (PvP, długości, skrzynia tygodnia)
- `src/shared/Logic/Dailies.luau` (3 z 5, pieczęć ochronna, poziom 100)
- `src/shared/Logic/QuestLogic.luau` (`pickTemplates`, `rerollDaily`, filtr PvP i „oddaj zadania”)
- `src/shared/Logic/Prey.luau` (łowisko z bieżącego poziomu)
- `src/shared/Data/Folds/Hud.luau`, `src/shared/Logic/TrackerFold.luau` (domyślne rozwinięcie)
- `src/shared/Logic/AccountSchema.luau`, `src/shared/Types.luau` (nowe pola stanu, migracja bez utraty serii)
- `src/shared/Data/Localization/pl.luau`, `en.luau`
- `tests/dailies.spec.luau`, `tests/Balance.luau` (model dodatków, limit odłamków), `tools/balance_reasons.luau`

Serwer:
- `src/server/Services/QuestService.luau` (wypłata od razu, skrzynia wszędzie, zamiana ×2 przy tablicy, nowy dzień)
- `src/server/Services/LevelService.luau` albo nagroda w QuestService (zamiana EXP na złoto na 100.)
- `src/server/Services/SeasonService.luau` (punkty sezonu: 3 zadania zamiast 4, ta sama suma 240)

Klient:
- `src/client/UI/Screens/Hud/TimerPanel.luau` (tylko minutniki) + nowy panel `Hud/DailyPanel.luau`
- nowe okno `src/client/UI/Screens/DailyWindow.luau` (albo przebudowa części `QuestBoard.luau`)
- `src/client/UI/Screens/QuestBoard.luau`, `QuestJournal.luau` (odesłanie do jednego okna, boss w jednym miejscu)
- `src/client/UI/Screens/WorldMap/Cards.luau`, `src/shared/Logic/NpcMarks.luau` (stan skrzyni)
- `src/client/Controllers/QuestController.luau`, `src/shared/Data/UiWindows.luau` (rejestracja okna)

Dokumenty: `docs/DESIGN.md` §20, `docs/UI-ZASADY.md` §4, `docs/DECYZJE.md`.

---

## (f) Pytania do właściciela

1. **Jedna seria czy dwie?** Dziś osobno liczy się seria logowania i seria kompletu dnia.
   *Rekomendacja:* jedna wspólna seria „dni w Vaelthorn”: pieczęć dnia za logowanie, skrzynia za 3 z 5. Prościej i
   mocniej przyciąga. Do uzgodnienia z audytem logowania.
2. **Czy odbiór ma wymagać tablicy w mieście?**
   *Rekomendacja:* nie. Zadania płacą od razu, skrzynię odbierasz wszędzie. Tablica daje dodatkową zamianę zadania,
   więc miasto dalej żyje, ale nikt nie musi przerywać łowów.
3. **Czy zgoda na „3 z 5” i krótsze zadania (ok. 20 min dziennie zamiast 60–90)?**
   *Rekomendacja:* tak. Krótki, pewny rytuał każdego dnia lepiej trzyma graczy niż długi obowiązek; EXP za cały dzień
   lekko rośnie (47% → 56% poziomu), a odłamków w tygodniu jest tyle samo albo mniej (29 → 27).
