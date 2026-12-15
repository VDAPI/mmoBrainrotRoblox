# Wdrożenie: zlecenia dnia i tygodnia („3 z 5 + Skrzynia dnia”), 2026-12-15

Gałąź `powroty/dzienne`. Raport: `docs/zespol/powroty/audyt/dzienne/RAPORT.md` (+ makiety).

## Decyzje (do `docs/DECYZJE.md`)
- Zlecenia dnia: codziennie `Daily.OFFER` = 5 krótkich zleceń (5–8 min), płaci dowolne `Daily.PER_DAY` = 3, każde od
  razu po wykonaniu (bez tablicy). Po trzecim reszta listy stoi, a Skrzynia dnia czeka na jedno kliknięcie gdziekolwiek
  (`DailyChest`). Pełny plecak: zlecenie czeka w oknie, „Odbierz” działa wszędzie (`DailyClaim`).
- Skrzynia dnia: EXP 0,12 + 0,02 × dzień cyklu 7 dni wspólnej serii (`Logic/DayStreak` przez `Dailies.chestDay`),
  2 błogosławieństwa linii klasy, ◆ 2/2/2/2/3/3/5 (raz na konto dziennie, od 10. poz.). Wygląd: drewniana 1–4, żelazna
  5–6, złota 7. Stara seria pełnych dni (`account.dailies.streak/last`) nie jest czytana (pole zostaje).
- Odbiór skrzyni liczy też dzień serii (`DayStreak.touch`, idempotentne), gdy gracz nie wchodził ponownie po północy.
- Zadanie: 0,10 poziomu EXP, złoto 50 + 25 L, esencja pasma (pył ×2 / odłamek od 20 / kryształ od 70). Na 100. poziomie
  i u postaci zamrożonej przez Mnicha EXP zamienia się na złoto ×3 + kryształ; skrzynia: złoto + Kamień Przemiany Bonusu.
- Losowanie dnia: najpierw 2 bojowe, 1 zbierackie, 1 „miejskie” (kowal, rozkładanie, oddanie), nigdy PvP w tych
  miejscach, najwyżej 1 karta PvP; „Oddaj zadania” tylko gdy postać ma co oddać (`QuestLogic.DrawContext.handin`).
- Zamiana: 1 dziennie wszędzie, 2 przy Tablicy Zleceń (`Daily.REROLLS_BOARD`); tydzień: 1 zamiana (`WeeklyReroll`).
- Po awansie niezaczęte zlecenia przeliczają się na nowy poziom (`QuestLogic.relevel`; łowisko z bieżącego poziomu).
- Tydzień: 5 do wyboru, płacą 3 od razu, potem Skrzynia tygodnia (`WeeklyChest`, nagroda jak S159 bonus, 8 ◆).
  Polowanie 60 + L/2, ofiara 45 + L/2 (min 15), elity 10. Pojedynki są PvP (najwyżej jedna karta). Błogosławieństwa
  wg klasy, też w zleceniu na bossa (nigdy Fortuna). Zlecenie na bossa płaci od razu po 2. wygranej.
- Odłamki max 27 / tydzień (było 29). Tydzień cyklu = ok. 4,95 poziomu (było 4,74); dzień ok. 20 min zamiast 60–90.
- Przepustka: 60 pkt za każde z 3 zleceń + 60 za skrzynię = 240 dziennie jak przed (bez zmian w `Data/Seasons`).
- HUD: osobny panel `Hud/DailyPanel` (slot `dailies` nad Minutnikami): „📜 Zlecenia dnia 2/3 · 7:42” → „Skrzynia dnia!
  Odbierz” (pulsuje) → „Jutro: dzień N 7:42”; nie znika, na PC do 3 otwartych zleceń pod linią, na telefonie jedna
  linia; klik otwiera okno. Minutniki mają już tylko Elity II i uczty gildii.
- Okno „Zlecenia dnia” (`UI/Screens/DailyWindow`, zakładki Dzień / Tydzień, pasek serii 7 pieczęci z ochroną, 5 wierszy
  ze stałą siatką, skrzynia przypięta na dole). To samo ciało jest pod blokiem łowieckim na tablicy i w zakładce
  „Dzienne” dziennika; zakładka „Tygodniowe” dziennika i karta zlecenia na bossa w „Bossowie” zniknęły (jedno miejsce).
- Znacznik tablicy: „?” gdy czeka skrzynia albo niezapłacone zlecenie, szary „?” gdy zestaw otwarty.

## Co zrobiono, pliki
- Dane: `src/shared/Data/Quests/Daily.luau` (pula, nagrody, skrzynia, `capped`, `tier`, `lineOf`), `Weekly.luau`,
  `Data/Quests/Types.luau` (`slot` town, `needsHandin`).
- Logika: `src/shared/Logic/Dailies.luau` (przepisany: `progress(list, need)`, `locked`, `canPay`, `bonusDue(period,
  need)`, `waiting`, `canReroll(period, i, limit, need)`, `swapsLeft`, `payout`, `chestDay`, `tomorrowDay`,
  `weekShardCap`; usunięte `fullDay/streakNow/nextStreak`), `Logic/QuestLogic.luau` (kontekst losowania, limit PvP,
  `rerollWeekly`, `relevel`, `daySeed/weekSeed`, `weeklyOpen` przez `Dailies.waiting`), `Logic/NpcMarks.luau`.
- Serwer: `src/server/Services/QuestService.luau` (wypłata od razu, skrzynie, zamiany, relevel, nowy dzień w `handle`).
- Sieć: `Net/Definitions.luau` (`DailyChest`, `WeeklyChest`, `WeeklyReroll`), `Types.luau` (`weekly.swaps`).
- Klient: nowe `UI/Screens/DailyWindow.luau`, `UI/Screens/Hud/DailyPanel.luau`; `Hud/TimerPanel.luau` (bez zleceń),
  `QuestBoard.luau` (blok łowiecki + ciało okna), `QuestJournal.luau`, `WorldMap/Cards.luau`,
  `Controllers/QuestController.luau` (okno `dailies`, `OpenDailies`), `Data/UiWindows.luau`, `Logic/HudStack.luau`,
  `Logic/HudLayout.luau`.
- Teksty: blok `-- powroty/dzienne 2026-12-15` w `pl.luau` i `en.luau`; usunięte martwe klucze starego systemu
  (`quest.set.daily/bonus/streak*`, `quest.dailyBonus*`, `quest.weeklyBonus*`, `quest.dailyDone`, `quest.tracker.*` itd.).
- Testy: `tests/dailies.spec.luau` (przepisany), `npcmarks.spec`, `questcategories.spec`, `quest.spec`.
- Księga: `tools/balance_reasons.luau` (wpisy sesji „2026-12-15”, bo `Balance.sessionNumber` czyta tylko S<n> albo datę),
  `tools/WikiData/Quests.luau` (`streakShardsFrom` z tablicy odłamków). Wiki nie regenerowana.
- `docs/JAK-DODAC.md`: wpis „Zlecenie dzienne / tygodniowe”.

## Co zostało
- Kosmetyk co 4. tydzień serii w Skrzyni tygodnia (raport) – brak serii tygodni, nie zrobione.
- Wprowadzenie nowego gracza (toast + strzałka do tablicy na 5. poziomie) – nie zrobione; linia HUD jest widoczna od
  końca samouczka (`HudReveal`).
- `WorldLayout.questBoard` (tabsWidth, setTop, list) i `WorldLayout.BOARD_CARD` zostały tylko dla `tests/worldlayout.spec`;
  tablica używa już tylko `hunt`. Klucze `quest.board.*`, `quest.reroll.hint`, `quest.set.shards*`, `quest.set.bonusHint`,
  `tracker.group.daily/weekly` zostały, bo czytają je testy tekstów (shorttext3, worldlayout).
- `docs/DESIGN.md` §20 i `docs/UI-ZASADY.md` (dzienne w „Celach”) do przepisania przy scalaniu.
- Po scaleniu: `npm run data` w `wiki/` (zmienione `Data/Quests/*`).
