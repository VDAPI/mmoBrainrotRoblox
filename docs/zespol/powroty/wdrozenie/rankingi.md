# Wdrożenie: rankingi poza areną (powroty/rankingi, 2026-12-15)

Gałąź `powroty/rankingi`. Źródło: `docs/zespol/powroty/audyt/rankingi/RAPORT.md` (+ `makieta.png`).

## Decyzje (do przeniesienia do `docs/DECYZJE.md` przy scalaniu)
- **Wynik tygodnia = Punkty Pilności.** 1 pkt = 1 min typowego expienia na poziomie: EXP **przed** premiami (zwierzaki,
  eliksiry, VIP) / `Data/Leaderboards.WEEK_RATE[poziom]` (EXP/min z modelu tempa `tests/Balance.paceAt`, Wojownik,
  rodzaj łowiska poziomu; generuje `lune run tools/week_rate.luau`, `check` = tolerancja 35%). Najwyżej 360 pkt na dobę
  UTC, liczone od 10. poziomu. Przechowywane w dziesiątych (`WEEK_SCALE = 10`). Logika: `Logic/WeekPoints`.
- **Tydzień należy do konta** (`account.weekPts`, wpis mapy `<userId>_w`). Usunięcie i założenie postaci niczego nie
  zeruje. Nowa postać dokłada do tego samego wyniku, ale tylko od 10. poziomu.
- **Płaszcz Przynęty:** potwory ściągnięte przez `LureService` mają `lured = true`, a `CombatService` daje im źródło
  `"lure"`, którego nie ma w `WEEK_SOURCES`. Samodzielne Łowy, admin i zakupy nie liczą się jak dotąd.
- **Progi I–III (120/300/600 pkt = 2/5/10 h)** dla każdego, odbierane w oknie po kolei (`LeaderboardClaim`). Nagrody są
  tylko z gry: I złoto ×(poziom × 50) i mikstury z nagrody logowania, II esencja poziomu ×2, III przedmiot klasy
  Unikat (związany). Przy pełnym plecaku nagroda idzie pocztą. Bez ◆.
- **Miejsca 1–3:** 300/200/100 ◆ i tytuł `weekly_diligent`. **Miejsca 4–10:** po 40 ◆ (pasmo `WEEK_REWARDS.band`).
  ◆ idą pocztą jak dotąd (`once = week_<w>_<userId>`, blokada `paid_<week>` bez zmian). Razem 880 ◆ na tydzień.
- **Top 10% „Czołówka” na 7 dni:** odstępstwo od raportu. Kosmetyki (ramki) nie mają terminu, więc to **tytuł czasowy**
  `weekly_top` (rzadki, nowy blok na końcu `Data/Titles`). Próg top 10% wyznacza pełny skan mapy przy wypłacie
  (`record.cut`). Tytuł (także top 3) nadaje się leniwie przy wejściu do gry albo po wypłacie, przez
  `TitleService.GrantTimed`, a nie pocztą (poczta wymaga postaci). Ważny do końca tygodnia po wypłacie.
- **Rozkład „top N%”:** co `distEvery` = 600 s (±60) jeden serwer (blokada `dist_<week>` w DataStore, przejęcie po
  300 s) skanuje mapę tygodnia po 200 (najwyżej `distPages` = 50 stron, czyli 10 000 kont) i zapisuje mały rekord
  `{ w, n, q[1..100], at }`. Każdy serwer liczy z niego „top N%” i „do top 10% brakuje X pkt”.
- **Limity MemoryStore:** wpis to `{ s, m = { n, c, g, l, t } }` bez userId i cid. Zapis dopiero od 5 pkt
  (`weekMinPoints`). TTL = koniec tygodnia + 1 doba (`weekKeep`), a nie 8 dni od zapisu. Gildie tygodnia są w osobnej
  mapie `guild_week_<w>` z wpisem `{ s, m, p = { userId → pkt } }`, zapisywanym najwyżej co 300 s na gracza
  (`guildWeekGap`) i przy wyjściu.
- **Gildie tygodnia:** wynik = suma punktów 10 najlepszych kont członków w tym tygodniu (`guildWeekScore`). Bez nagród
  dla gildii (raport proponował EXP gildii i brzeg sztandaru: to osobna decyzja właściciela).
- **„Czas w grze” usunięty** z rankingów (tablica, zakładka, scorer, teksty). Pole `character.playtime` zostaje.
- **5 zakładek:** Tydzień (domyślna), Poziom (filtr klas), Gildie (tydzień), Arena (1v1/3v3 przełącznikiem w nagłówku,
  przedziały w pasku filtra; logika areny nietknięta), Sława (Sala Sław + historia 8 ostatnich tygodni).
- **Migracja trwającego tygodnia: start od zera.** Stare „zdobyte poziomy” (`character.expWeek`) nie są przeliczane,
  bo przeliczenie poziomów na punkty premiowałoby właśnie farmę świeżych postaci (błąd nr 2 audytu), a EXP sprzed zmiany
  nie ma podziału na premie i źródła. Przy pierwszym wejściu po wdrożeniu gracz dostaje toast
  `leaderboard.week.newRules` („Ranking tygodnia: nowe Punkty Pilności, liczone od zera.”, `weekPts.seen`). Nowa mapa
  ma inną nazwę (`week_<w>` zamiast `exp_week_<w>`), więc stare wpisy wygasną same.

## Co zrobiono
- Dane i logika: `Data/Leaderboards` (`WEEK_SCALE`, `WEEK_POINTS`, `WEEK_RATE`, `WEEK_TIERS`, `WEEK_REWARDS.band/topPct/
  topTitle`, tablice `week` i `guild_week`, 5 zakładek, panel tygodnia na planszy w mieście), nowy `Logic/WeekPoints`,
  `Logic/Leaderboard` (wpis konta, `mergeWeekly`, `payoutPlan` z pasmem, `weekMe` z procentem, progami i limitem
  dziennym, gildie tygodnia, filtr „Gildia”). Usunięte: `guildScore`, `addWeekly`, `weekScore`, scorer `playtime`.
- Serwer: `LeaderboardService` (punkty z `LevelService.ExpGained` z EXP bazowym, zapis konta, rozkład, wypłata z
  pasmem i progiem top 10%, odbiór progów, filtr gildii, historia tygodni, tytuły leniwie, toast migracji, admin
  `WeekInfo/WeekAdd/WeekClear`). `LevelService.ExpGained` podaje też EXP bazowy. `CombatService` i `LureService` dają
  źródło `lure`. `Stores` ma TTL liczony przy zapisie i `scan`.
- Klient: nowe okno `RankingsWindow` (zakładki u góry, linia z końcem tygodnia i prawdziwym (i), karta „Twój tydzień”
  z punktami na żywo ze `State`, godzinami, miejscem albo „top N%”, paskiem progów, zielonym przyciskiem odbioru i
  zwiniętym „Poprzedni tydzień”; podium z nagrodami, kolumna nagród, linia „próg top 10%”, przypięty wiersz „Ty”,
  przełącznik „Wszyscy / Gildia”). Telefon: bez podium i nagłówka kolumn (1–3 zostają w tabeli), karta też po prawej
  (ekran jest szeroki i niski), wiersze 44 px. `FameBoardController` rysuje panel „Najpilniejsi tygodnia”.
- Teksty: opis pod (i) poprawiony (`leaderboard.week.rules`: punkty, limit, minimalny poziom, Płaszcz, wszystkie
  nagrody). Klucze nowe w bloku `-- powroty/rankingi 2026-12-15`, stare (czas w grze, poziomy tygodnia) usunięte.
- Narzędzia wiki: `tools/Rankings/Build.luau`, `tools/WikiData/Rankings.luau` i `RankingsView.astro` czytają `week` i
  `guild_week` (wartość = punkty ×10).
- Testy: nowy `tests/weekpoints.spec.luau`; przepisane części `leaderboard`, `paywall` (Płaszcz i premie poza tygodniem,
  progi bez ◆), `guild`, `worldlayout`, `rankingsfetch`, `wikidump`.

## Pliki
`src/shared/Data/Leaderboards.luau`, `src/shared/Logic/WeekPoints.luau` (nowy), `src/shared/Logic/Leaderboard.luau`,
`src/shared/Logic/WorldLayout.luau`, `src/shared/Logic/AccountSchema.luau`, `src/shared/Types.luau`,
`src/shared/Config.luau`, `src/shared/Net/Definitions.luau`, `src/shared/Data/Titles.luau`,
`src/shared/Data/Folds/World.luau`, `src/shared/Data/Localization/pl.luau`, `en.luau`,
`src/server/Services/LeaderboardService.luau`, `LevelService.luau`, `CombatService.luau`, `LureService.luau`,
`src/server/Leaderboard/Stores.luau`, `src/server/Admin/Economy.luau`, `src/client/UI/Screens/RankingsWindow.luau`,
`src/client/Controllers/RankingsController.luau`, `FameBoardController.luau`, `tools/week_rate.luau` (nowy),
`tools/balance_reasons.luau`, `tools/Rankings/Build.luau`, `tools/WikiData/Rankings.luau`,
`wiki/src/views/RankingsView.astro`, testy wymienione wyżej.

## Co zostało (dla scalającego i kolejnych sesji)
- **Wiki:** nie regenerowałem danych (`npm run data`). Etykiety kolumn w `RankingsView.astro` („pkt”) i opis strony
  rankingów trzeba dopasować przy scalaniu (komentarz TODO w pliku).
- **`docs/DESIGN.md` §19a** dalej opisuje stare „zdobyte poziomy”. Do poprawy razem z wpisami DECYZJE.
- **Wdrożenie w trakcie tygodnia:** stare serwery (sprzed aktualizacji) mogą jeszcze wypłacić tydzień wdrożenia po
  staremu ze starej mapy `exp_week_<w>`. Blokada `paid_<w>` jest ta sama, więc nie będzie podwójnej wypłaty. Wygrywa
  serwer, który pierwszy weźmie blokadę. Najbezpieczniej wdrożyć z zamknięciem starych serwerów.
- `MailService.SHARD_REASONS` wciąż ma powód analityki `"exp_week"` dla `mail.subject.weeklyRank`. Działa, ale nazwa
  jest historyczna.
- Nagrody gildii tygodnia (EXP gildii, brzeg sztandaru) i filtr „Znajomi” to osobne decyzje właściciela (raport, pytanie 3).
- Test obciążenia MemoryStore (raport, punkt 8) jest możliwy dopiero na żywych serwerach. Skan rozkładu kosztuje
  `n/200` zapytań co 10 min na jeden serwer.

## Scalenie z main (2026-12-15)
- Main wniósł w tym czasie audyt areny (0e68eb4, `arena_ranking_wdr`): jedna zakładka Arena z przełącznikiem
  „1 na 1 | 3 na 3”, kolumna herbów rangi, wiersz „Ty” z herbem i brakującymi meczami (`Me.need`), (i) z zasadami areny.
- Wynik: 5 zakładek powrotów (Tydzień pierwsza, Poziom, Gildie tygodnia, Arena, Sława; bez „Czasu w grze”) + zakładka
  areny z funkcjami z main. Przełącznik trybów to pasek `Tabs` z main (`modesOf`, tryby z `Data/Arena.MODE_ORDER`,
  `Leaderboard.boardFor(..., board)`), a nie przycisk w pasku tytułu z powrotów (przycisk tytułu zostaje tylko dla
  „Wszyscy / Gildia” tygodnia). Stoi po lewej w pasku filtra na każdym urządzeniu (w układzie powrotów telefon też ma
  pasek filtra), więc `WorldLayout.rankings(..., modes)` nie powiększa już wiersza tytułu na telefonie (`TOUCH_ROW` usunięty).
- `Me` ma pola obu stron (`need` + `pct/toTop/got/reach/today/n/cut`). Klucze `leaderboard.arena.mode1/3` z powrotów
  usunięte (dublowały `arena.mode.1v1/3v3`). Linia nagród tygodnia (`REWARDS_LINE`) odpada: zastępuje ją karta tygodnia.
