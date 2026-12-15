# Audyt: rankingi poza areną (Vaelthorn, faza 1)

Zakres: `LeaderboardService`, `src/server/Leaderboard/*`, `Data/Leaderboards`, `Logic/Leaderboard`,
`UI/Screens/RankingsWindow`, `RankingsController`, `tools/rankings_fetch.luau` + `tools/Rankings/`. Rankingi areny
(zakładki „Arena” i „Arena 3 na 3”) oceniam tylko tam, gdzie dzielą okno. Repo tylko czytane.

Ocena w skrócie (1–5): **CZYTELNY 3 · WYGODNY 2 · ŁADNY 3 · FUNKCJONALNY 3 · MA SENS 2.**
Technika jest solidna (blokady wypłat, brak podwójnych zapisów, tryb „Tylko ten serwer”). Słabe są zasady
rankingu tygodnia i to, że przeciętny gracz nie ma po co tam zaglądać.

---

## (a) Jak działa teraz

1. Okno „Rankingi” (klawisz R, menu HUD, plansza przy ratuszu) ma **7 zakładek**: Poziom (wszyscy + 4 klasy),
   Sala Sław (pierwsze 10 postaci każdej klasy na 100. poziomie, na zawsze), Tydzień, Gildie, Arena, Arena 3 na 3,
   Czas w grze. Domyślnie otwiera się „Poziom”.
2. **Poziom, Gildie, Czas w grze** to `OrderedDataStore` (na zawsze). **Tydzień** to MemoryStore SortedMap
   `exp_week_<tydzień>` z TTL 8 dni. **Sala Sław** to jedna lista w DataStore.
3. Wynik tygodnia to „zdobyte poziomy”: każda porcja EXP dzielona przez `expToNext` poziomu, na którym ją zdobyto,
   suma ułamkowa (np. 3,42). Liczą się potwory, bossowie, questy, zlecenia i wydarzenia świata. Samodzielne Łowy
   i komendy admina się nie liczą.
4. Zapis: najwyżej raz na 60 s na postać i przy wyjściu. Odczyt: każdy serwer czyta top 100 tablicy najwyżej raz na
   5 min, a okno pyta serwer co 60 s.
5. Po końcu tygodnia jeden serwer (blokada `paid_<tydzień>`) wysyła pocztą top 3 **300 / 200 / 100 ◆** (Smoczej
   Waluty) i tytuł „Najpilniejszy Tygodnia” na 7 dni.
6. W oknie: podium (3 karty), pod nim tabela od 4. miejsca, a w stopce jedna linia „Ty: miejsce X” albo
   „Poza pierwszą setką: 3,42 poz.”. Zwycięzcy poprzedniego tygodnia są na samym dole, pod setką wierszy.
7. Gildie: suma poziomów 10 najwyższych członków (najwyżej 1000), przy remisie wyżej jest starsza gildia.
8. Wiki: `tools/rankings_fetch` co godzinę pobiera tablice przez Open Cloud (tylko gdy jest ustawiony klucz).

---

## (b) Problemy (plik:linia, waga)

| # | Waga | Problem | Gdzie |
|---|---|---|---|
| 1 | **KRYTYCZNA** | **„Zdobyte poziomy” bardzo faworyzują niskie poziomy i nowe postacie.** Według BALANS poziomy 1–20 to ok. 1,5 h gry (ok. 13 poz./h), 20–45 to 14 h (1,8 poz./h), a 70–100 to 41 h (0,73 poz./h). Nowa postać robi ok. 19 „poziomów” w 1,5 h, a gracz na 80. poziomie w 40 h robi ok. 29. Do tego (i) w oknie obiecuje: „poziom 20 i 90 mają równe szanse”, a to nieprawda. | `Data/Leaderboards.luau:40-42`, `Localization/pl.luau:8794`, `LevelService.luau:110`, `Logic/Exp.luau:79-101` |
| 2 | **KRYTYCZNA** | **Farmienie nagrody na nowych postaciach.** Tydzień liczy się od 1. poziomu (brak `minLevel` w zapisie tygodnia), a nowa postać na tym samym slocie zastępuje wpis (`cid`). Wystarczy co tydzień usunąć i założyć postać, wbić ok. 40 poziomów i zgarnąć 300 ◆. Ranking tygodnia staje się rankingiem świeżych postaci. | `LeaderboardService.luau:279-305, 347-376`, `Logic/Leaderboard.luau:1043-1052` |
| 3 | **WYSOKA** | **Ranking zależy od zakupu.** Płaszcz Przynęty (kupowany za ◆, czyli Robux) ściąga potwory i przyspiesza farmę, a zabicia idą ze źródłem `monster`, które liczy się do tygodnia. Łamie to twardą zasadę „Rankingi i arena nie mogą zależeć od zakupów”. Mniejsza sprawa: zwierzaki za ◆ dają +2% EXP. | `Data/Leaderboards.luau:58-64`, `CombatService.luau:902`, `Data/Products.luau:158-160`, `docs/DESIGN-17.md:10`, `Data/PetBonuses.luau:12-18` |
| 4 | **WYSOKA** | **Przeciętny gracz nie ma po co patrzeć.** Poza top 100 widzi tylko „Poza pierwszą setką: 3,42 poz.”. Nie widzi miejsca, procentu („top 30%”) ani tego, ile brakuje do nagrody. Nie ma nagród za progi ani porównania z gildią lub znajomymi. Własny wiersz nie jest przypięty (w top 100 trzeba go szukać przewijaniem). Nagrodę dostaje 3 graczy na cały świat. | `Logic/Leaderboard.luau:715-735, 1146-1155`, `pl.luau:8762, 8796`, `RankingsWindow.luau:1043-1110`, `Config.luau:163` |
| 5 | ŚREDNIA | **Tydzień (jedyny ranking z nagrodą) jest dopiero trzecią zakładką.** Okno otwiera się na „Poziom”, który dla 99% graczy się nie zmienia. | `Data/Leaderboards.luau:184-195`, `RankingsWindow.luau:573` |
| 6 | ŚREDNIA | **Zwycięzców poprzedniego tygodnia nikt nie zobaczy:** są dopisani pod 100 wierszami tabeli. Plansza w mieście pokazuje tylko poziom i Salę Sław, a tygodnia nie ma. | `RankingsWindow.luau:911-928`, `Data/Leaderboards.luau:205-208` |
| 7 | ŚREDNIA | **Ranking gildii się nasyca.** Suma 10 najwyższych poziomów ma sufit 1000. Po kilku miesiącach wszystkie duże gildie mają 1000 i o kolejności decyduje data założenia. Ranking zamiera i nie ma nagród. | `Logic/Leaderboard.luau:1166-1194`, `Config.luau:189` |
| 8 | ŚREDNIA | **Ryzyko pamięci MemoryStore.** Każdy wpis tygodnia nosi pełne metadane (imię, klasa, tag, poziom, userId, czas, cid), czyli ok. 150–200 B. Wpisy żyją 8 dni, więc przez dobę są dwa tygodnie naraz. Limit pamięci MemoryStore rośnie z liczbą graczy online (64 KB + 1 KB na gracza), a wpisów jest tyle, ile **wszystkich** postaci grających w tygodniu. Z tego samego limitu korzystają Krwawy Księżyc, rynek i kary areny. Przy 100 graczach online i ok. 3000 postaci w tygodniu łatwo go przekroczyć, a wtedy zapisy tygodnia zaczną po cichu padać. Do sprawdzenia testem obciążenia. | `Data/Leaderboards.luau:112-123`, `Config.luau:183`, `Logic/Leaderboard.luau:1020-1040` |
| 9 | ŚREDNIA | **„Czas w grze” nagradza stanie AFK** i dokłada siódmą zakładkę. Nie mówi nic o grze, a uczy zostawiać postać w świecie. | `Data/Leaderboards.luau:167-177, 194` |
| 10 | NISKA | Ranking poziomu na 100. poziomie dubluje Salę Sław (remis rozstrzyga data dojścia), a w praktyce jest stały. Sala Sław jest osobną zakładką, choć to ta sama oś. | `Data/Leaderboards.luau:68-110`, `Logic/Leaderboard.luau:136-149` |
| 11 | NISKA | Metadane wczytuje najwyżej 40 wpisów na odświeżenie, więc na świeżym serwerze miejsca 41–100 przez 5–10 min mają imię „Nieznany bohater”. | `Leaderboard/Cache.luau:86-110`, `Config.luau:172` |
| 12 | NISKA | Własny wynik tygodnia w stopce pochodzi z odpytania co 60 s. Po zabiciu potwora licznik nie drgnie, choć stan `character.expWeek` jest u klienta. Brak natychmiastowej nagrody wzrokowej. | `RankingsWindow.luau:645-672`, `Logic/Leaderboard.luau:1146-1155` |
| 13 | NISKA | Telefon: 7 zakładek w przewijanym pasku. Filtr klasy to jeden przycisk „Wojownik ›”, który przełącza po kolei (do 4 kliknięć, nie widać listy). Podium (najładniejsza część) jest domyślnie zwinięte. Na PC okno 900x720 z kolumną zakładek 200 px mieści 5 wierszy pod podium. | `RankingsWindow.luau:802-824`, `docs/UI-ZASADY.md:124`, `RankingsController.luau:22-24`, `Logic/WorldLayout.luau:114-128` |
| 14 | NISKA | Tekst: krótka linia nagród „Top 3: tytuł … i Smocza Waluta” nie ma liczb i nie używa ◆ (zasada UI §3). Tytuł tablicy „Tydzień: zdobyte poziomy” ma 24 znaki (limit tytułu 22). `DESIGN.md` §19a dalej opisuje 4 przedziały i „Smocze Odłamki” (rozjazd z decyzją 2026-12-13 i UI). | `pl.luau:2489, 8787`, `docs/UI-ZASADY.md:72`, `docs/DESIGN.md:1274-1281` |
| 15 | NISKA | Przy równym wyniku na miejscach 3 i 4 nagrodę dostaje niższy klucz (userId), czyli w praktyce starsze konto. Mało prawdopodobne przy ułamkach, ale przy limicie dziennym (propozycja) remisy będą częste. | `Logic/Leaderboard.luau:1074-1100` |

---

## (c) Propozycja konkretna

### Tablice (5 zakładek zamiast 7)
1. **Tydzień** (domyślna, pierwsza). Główna pętla powrotu.
2. **Poziom**: wszyscy i filtr klas (lista rozwijana, nie cykl).
3. **Gildie**: **tygodniowy** wynik gildii zamiast sumy poziomów (patrz niżej).
4. **Arena**: 1 na 1 i 3 na 3 w jednej zakładce z przełącznikiem (decyzję podejmuje audytor areny).
5. **Sława**: Sala Sław i zwycięzcy tygodni (historia ostatnich 8 tygodni).
„Czas w grze” wylatuje z rankingów do profilu postaci jako statystyka.

### Wynik tygodnia: „Punkty Pilności” (pkt)
- **1 pkt = 1 minuta typowego expienia na Twoim poziomie.** Wynik = EXP / (EXP na minutę z modelu tempa BALANS dla
  poziomu, na którym go zdobyto). Tabela `WEEK_RATE[poziom]` w `Data/Leaderboards` generowana z `tools/balance_report`.
  Dopiero wtedy poziom 20 i 90 mają naprawdę równe szanse.
- **Limit dzienny: 360 pkt (6 h) na dobę UTC**, czyli najwyżej 2520 pkt w tygodniu. Powyżej limitu EXP leci normalnie,
  tylko ranking stoi. Uczy wracać codziennie, a nie grindować 16 h w weekend. Remis na suficie rozstrzyga, kto doszedł
  pierwszy.
- **Tydzień liczy się od 10. poziomu** (`Config.Leaderboard.weekMinLevel = 10`). Nowa postać na slocie nie zastępuje
  wpisu w trakcie tygodnia, tylko zaczyna od 0 od następnego.
- **Zabicia potworów ściągniętych Płaszczem Przynęty nie liczą się do tygodnia** (źródło `lure`, poza
  `WEEK_SOURCES`), podobnie jak Samodzielne Łowy. Premię EXP zwierzaków liczymy bez niej (wynik z EXP przed `expBonus`
  ze źródła `pet`).

### Nagrody tygodnia (każdy ma cel)
| Kto | Próg | Nagroda |
|---|---|---|
| Każdy | **Próg I: 120 pkt (2 h)** | złoto ×(poziom × 50) i 3 mikstury, odbiór od razu w oknie |
| Każdy | **Próg II: 300 pkt (5 h)** | materiały ulepszeń poziomu postaci, od razu |
| Każdy | **Próg III: 600 pkt (10 h)** | Skrzynia Pilności (losowy przedmiot do klasy, szanse pod (i)), od razu |
| Top 10% | z rozkładu na koniec tygodnia | ramka imienia „Czołówka” na 7 dni (kosmetyka) |
| Miejsca 4–10 | | 40 ◆ i ramka „Czołówka” |
| Miejsca 1–3 | | 300 / 200 / 100 ◆, tytuł „Najpilniejszy Tygodnia” na 7 dni i imię na planszy w mieście |

Razem ◆ tygodniowo: 600 + 7 × 40 = **880 ◆** (dziś 600). Progi I–III dają tylko nagrody z gry, bez ◆.
Progi 2 / 5 / 10 h są osiągalne dla zwykłego gracza (2 h to jeden wieczór). Top 3 ma sufit 42 h dobrego expienia
w tygodniu zamiast „ile wytrzymasz”.

### Własna pozycja zawsze widoczna
- **Karta „Twój tydzień”** po prawej (na telefonie jedna linia nad listą): punkty na żywo z `character.expWeek`
  (bez czekania 60 s), „≈ 6 h 38 min dobrego expienia”, miejsce albo procent, pasek z progami I/II/III i zielony
  przycisk „Odbierz próg II”.
- **Przypięty wiersz „Ty”** na dole listy, zawsze (także poza top 100: „~347 · top 11%”).
- **Miejsce poza top 100 i progi procentowe:** co 10 min jeden serwer (blokada jak przy wypłacie) skanuje całą mapę
  tygodnia (`GetRangeAsync` po 200, przy 5000 postaci to 25 zapytań) i zapisuje mały klucz `dist_<tydzień>`:
  liczbę wpisów i wyniki na progach co 1%. Każdy serwer czyta ten jeden klucz i liczy „top N%” oraz „do top 10%
  brakuje 14 pkt”. Ten sam skan na koniec tygodnia wyznacza próg top 10% do wypłaty.
- **Filtr „Wszyscy / Gildia”**: lista członków gildii z ich wynikiem tygodnia (odczyt kluczy członków z mapy, cache
  5 min na gildię). „Znajomi” dopiero w kolejnej fazie (pytanie 3).

### Gildie tygodnia
Wynik gildii = suma Punktów Pilności 10 najlepszych członków w tym tygodniu. Top 3 gildie dostają EXP gildii
(np. 3000 / 2000 / 1000) i złoty brzeg sztandaru na 7 dni. Nic się nie nasyca, a mała aktywna gildia może wygrać.

### Układ okna (makieta: `makieta.png`)
- Deska drewniana, ciemna tabliczka „Rankingi”, czerwony ×. U góry kamienne zakładki (bez kolumny 200 px po lewej),
  po prawej przełącznik „Wszyscy / Gildia”.
- Linia stanu: „Tydzień 51 · koniec za 2 d 5 h (i)”. Pod (i) zasady punktów, limit dzienny, nagrody i czas
  odświeżenia.
- Lewa część: podium (pod każdą kartą nagroda: „300 ◆ + tytuł”), tabela od 4. miejsca z kolumną „Nagroda”
  (40 ◆ do 10. miejsca), zwinięty wiersz „11.–100. miejsce ▾ · próg top 10%: 412 pkt”, przypięty wiersz „Ty”.
- Prawa karta „Twój tydzień”: punkty, miejsce lub procent, pasek progów, lista 4 celów, zielony przycisk odbioru,
  zwinięte „▸ Poprzedni tydzień”.
- Telefon: zakładki w pasku (5 mieści się bez przewijania), karta „Twój tydzień” jako jedna linia z paskiem,
  podium jako jedna linia „1 Kael · 2 Lirael · 3 Mirren” (rozwija się do kart), wiersze 44 px, przypięty „Ty”.
- Plansza w mieście dostaje panel „Najpilniejsi tygodnia” (zwycięzcy poprzedniego tygodnia), a tytuł zwycięzcy
  widać nad głową.

---

## (d) Szybkie poprawki vs przebudowa

**Szybkie (1 sesja, bez nowych systemów):**
1. `WEEK_SOURCES`: zabicia z aktywnym Płaszczem Przynęty jako źródło `lure` (poza tygodniem). Naprawia #3.
2. `weekMinLevel = 10` w zapisie tygodnia; nowa postać na slocie nie zastępuje wpisu w tym samym tygodniu (#2).
3. Kolejność zakładek: „Tydzień” pierwszy i domyślny; „Czas w grze” usunięty z okna (#5, #9).
4. Zwycięzcy poprzedniego tygodnia w zwiniętej sekcji nad tabelą, nie pod setką (#6).
5. Własny wynik tygodnia na żywo z `State` i stale przypięty wiersz „Ty” (#4 częściowo, #12).
6. Krótka linia nagród z liczbami i ◆: „Top 3: 300 / 200 / 100 ◆ i tytuł” (#14). Usunąć zdanie
   o „równych szansach” z (i). Poprawić `DESIGN.md` §19a.
7. Metadane: wpisy bez imienia nie pokazują się jako „Nieznany bohater”, tylko jako „…” do następnego odczytu (#11).

**Przebudowa (2–3 sesje):**
1. Punkty Pilności z tabelą tempa i limitem dziennym (#1). Migracja: bieżący tydzień kończy się na starych zasadach.
2. Progi I–III z odbiorem w oknie, top 10% i 4–10 z wypłatą pocztą (rozszerzenie `payoutPlan` o pasma).
3. Skan rozkładu `dist_<tydzień>` (miejsce i procent poza setką) oraz filtr „Gildia”.
4. Gildie tygodnia zamiast sumy poziomów (#7).
5. Wpis tygodnia lżejszy (`{ s, cid }`, metadane w `metaStore` jak przy tablicach ordered) albo przeniesienie
   tygodnia do `OrderedDataStore` per tydzień. Do tego test obciążenia pamięci MemoryStore (#8).
6. Nowy układ okna (zakładki u góry, karta „Twój tydzień”, podium z nagrodami, telefon) i panel tygodnia na planszy
   w mieście.

---

## (e) Pliki do zmiany w fazie 2
- `src/shared/Data/Leaderboards.luau`: zakładki, `WEEK_SOURCES`, nagrody w pasmach, progi, `WEEK_RATE`, usunięcie
  `playtime` z zakładek, panel tygodnia w `TOWN`.
- `src/shared/Config.luau` (`Leaderboard`): `weekMinLevel`, `weekDayCap`, `distEvery`.
- `src/shared/Logic/Leaderboard.luau`: wynik punktowy, limit dzienny (`addWeekly`), `weekMe` z procentem i progami,
  `payoutPlan` z pasmami 4–10 i top 10%, rozkład, wynik gildii tygodnia.
- `src/shared/Logic/Exp.luau` (albo nowy `Logic/WeekPoints.luau`): EXP na punkty.
- `src/server/Services/LevelService.luau`: przekazanie EXP przed premią zwierzaka.
- `src/server/Services/CombatService.luau` (+ `LureService`): źródło `lure`.
- `src/server/Services/LeaderboardService.luau`: minimalny poziom, `cid`, skan rozkładu, odbiór progów, filtr
  gildii, wypłaty pasm.
- `src/server/Leaderboard/Stores.luau`, `Cache.luau`: lżejszy wpis tygodnia, klucz `dist_<tydzień>`, metadane.
- `src/server/Leaderboard/TownBoard.luau`: panel „Najpilniejsi tygodnia”.
- `src/client/UI/Screens/RankingsWindow.luau`, `src/client/Controllers/RankingsController.luau`,
  `src/shared/Logic/WorldLayout.luau`: nowy układ.
- `src/shared/Data/Folds/World.luau`: sekcje „Poprzedni tydzień”, podium na telefonie.
- `src/shared/Data/Localization/pl.luau`, `en.luau`: teksty.
- `tools/WikiData/Rankings.luau`, `tools/Rankings/Build.luau`: format punktów.
- `tests/leaderboard.spec.luau`, `tests/paywall.spec.luau` (Płaszcz poza rankingiem), nowy spec punktów i pasm.
- `docs/DESIGN.md` §19a, `docs/DECYZJE.md`, `docs/BALANS.md` (koszt ◆ tygodniowo).

---

## (f) Pytania do właściciela (z rekomendacją)
1. **Czy zmieniamy wynik tygodnia z „zdobytych poziomów” na „Punkty Pilności” (minuty typowego expienia na Twoim
   poziomie) z limitem 6 h dziennie?** Rekomendacja: **tak**. Dziś tydzień wygrywa świeża postać, a limit chroni przed
   grindem 16 h na dobę.
2. **Czy dajemy nagrody każdemu za progi 2 / 5 / 10 h (bez ◆) i 40 ◆ za miejsca 4–10?** Rekomendacja: **tak**. To
   jedyny powód, dla którego przeciętny gracz wróci w tym tygodniu. Koszt ◆ rośnie z 600 do 880 tygodniowo.
3. **Porównanie: tylko „Gildia” czy też „Znajomi Roblox”?** Rekomendacja: **na start tylko Gildia** (tani odczyt,
   pasuje do MMO), a „Znajomi” później, gdy będzie wiadomo, ilu graczy przychodzi z zaproszeń.
