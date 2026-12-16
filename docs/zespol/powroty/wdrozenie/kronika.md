# Wdrożenie: Kronika Czynów (osiągnięcia), 2026-12-15

Gałąź `powroty/kronika`. Raport: `docs/zespol/powroty/audyt/osiagniecia/RAPORT.md` (część o osiągnięciach; tytuły robi
osobny agent). Scalający przenosi decyzje do `docs/DECYZJE.md`, a „co zrobiono” do `docs/SESJE.md`.

## Decyzje

- **Kronika Czynów zamiast 83 osiągnięć S151.** 118 czynów wspólnych dla konta w 4 rangach (Brązowy 10, Srebrny 25,
  Złoty 50, Legendarny 100 Chwały), 5 kategorii: Walka 30, Bestiariusz 5, Wyprawy 34, Rzemiosło 23, Droga i wspólnota
  26. Wśród nich 20 wyczynów i 11 sekretów. Razem 4405 Chwały. Pauza (`Config.Achievements.paused`) zdjęta.
- **Liczniki zostają** (księga statystyk ich używa): licznik postaci liczy się dalej na postaci, a do tego jako suma na
  koncie (`account.ach.c` / `s` pod tą samą nazwą). Poziom i fabuła liczą najlepszą postać (tryb `max`). Wejście do
  świata przelicza sumy ze wszystkich postaci (`Achievements.backfill`, idempotentne, bez migracji).
- **Cele realne:** najwyższy próg zabójstw 25 000 (było 200 000), elity 1500, Elity II 300, bossowie lochów 300, boss
  świata 30, ryby 750. Bez nagród za znajomych, listy, handel i gildię (do nabicia); te liczniki zostają w statystykach.
- **Wyczyny tylko z miernika walki serwera:** `FightLogService.End` wysyła każdemu uczestnikowi zdarzenie `fight`
  (`Logic/FightStats.deedView`: drużyna, śmierci, czas od pojawienia się bossa / pierwszego ciosu w Elitę II, udział w
  obrażeniach, uniki, miejsce przy bossie świata). Liczy się tylko wygrana. Progi w `Data/Achievements.FEATS`
  (Grimrok i Morvane < 3 min, Azgor < 4, Vaelgrath < 5; Elita II < 30 s, sekret < 10 s; solo tylko Grimrok).
- **Sekrety:** upadek w otchłań (śmierć `world`), złotopłetw, pierwsza śmierć, 100 śmierci, 3 śmierci w wygranej walce
  z bossem, ostatni na nogach, bez straty HP, Elita II < 10 s, boss lochu 0:00–4:00 czasu polskiego, 1000 rozłożonych,
  250 przelosowań. Nazwa i cel „???” do zdobycia.
- **Każdy czyn coś daje, bez mocy i bez ◆:** 73 nowe tytuły (blok „Kronika Czynów” na końcu `Data/Titles`, pole `rarity`
  z rangi czynu: Brązowy → common, Srebrny → rare, Złoty → epic, Legendarny → legendary), 11 tytułów S151 i istniejące
  kosmetyki (emotki, farby, ramki, ślady, efekty awansu, aury, efekty broni). Brązowe czyny dają tanie emotki i farby,
  droższe kosmetyki tylko Złote / Legendarne i nagrody za Chwałę. Kosmetyki ze sklepu są przyznawane bez zmiany ich
  danych (dalej są w sklepie; kto ma, ten ma).
- **Chwała co 250:** 15 nagród (250 ramka brązowa … 1000 tytuł „Kronikarz” … 3000 tytuł „Żywa Legenda” … 3750 ramka
  królewska). Kamień milowy zapisuje się jak czyn (`account.ach.done.glory_<n>`), więc tytuł działa przez zwykłe
  `req { kind = "achievement" }`. Bez zakładki magazynu z raportu (wygoda, nie kosmetyk; do decyzji właściciela).
- **Starzy gracze nic nie tracą:** czyny dające nagrody S151 mają stare id (slayer4, elite3, dodge3, bestiary_*,
  boss_*, bossAll, worldBoss1, worldBoss3, maps2, lairs2, upgrade9, gather3), a nowy cel nigdy nie jest wyższy od
  starego. Pozostałe id S151 zostają w zapisach i nikt ich nie czyta; żadne nowe id ich nie powtarza (test). Smocze
  Odłamki wypłacone przed pauzą zostają (`account.ach.paid` nieczytane).
- **Nadrabianie po cichu:** wejście do świata przyznaje zaległe czyny i nagrody za Chwałę bez toastów, bez ogłoszeń i
  bez punktów przepustki; po 4 s jedno powiadomienie „Kronika uzupełniona: N czynów, +X Chwały”.
- **Ogłoszenie:** Złoty i Legendarny czyn zdobyty w grze to jedna linia na czacie serwera (`SystemMessage`
  `ach.announce`), bez złotego banera.
- **Hak dla przepustki:** `AchievementService.DeedEarned (player, id, rank, glory, quiet)`. Dziś jedno połączenie w
  `AchievementService.Start` woła `SeasonService.Add(player, "achievement", 1)` dla czynów zdobytych w grze (nie przy
  nadrabianiu). Jeśli przepustka bierze punkty sama z sygnału, usuń to połączenie (inaczej punkty liczą się dwa razy).
- **HUD:** bez gwiazdki i ręcznego śledzenia (usunięte `AchievementTrack`, `character.ach.track`, podpowiedź o
  gwiazdce). Tracker sam pokazuje jeden czyn licznikowy od 90% celu (`Config.Achievements.hudPct`, nigdy wyczyn ani
  sekret), w grupie „Kronika”, klik otwiera Kronikę.
- **% graczy z czynem pominięty:** gra nie trzyma licznika między serwerami (wymagałoby OrderedDataStore / MemoryStore z
  limitami zapytań). Do zrobienia osobno, jeśli właściciel chce.
- **Profil:** Chwała i czyny X / Y zamiast punktów, 3 „najdumniejsze” czyny (najwyższa ranga, potem najnowsze) w kolorze
  rangi. Wybór gabloty przez gracza nie jest zrobiony (wymaga remote'u i okna wyboru).
- **Premia bestiariusza** (+1% na opanowany gatunek, max 3% na rodzinę) wróciła razem ze zdjęciem pauzy, jak w
  ustaleniach wspólnych; punkty bestiariusza nie liczą się już do Chwały.

## Co zrobiono

- Dane: `src/shared/Data/Achievements.luau` (nowa lista, `RANKS`, `GLORY`, `FEATS`, nowe liczniki `feats`, `fishKinds`,
  `flawlessBoss`, `flawlessElite`).
- Logika: `Logic/Achievements.luau` (sumy konta, `featsOf`, `featArg`, `localHour`, Chwała i kamienie milowe, catch-up
  ze wszystkich postaci; usunięte odłamki, `paid`, śledzenie, model odłamków), `Logic/AchievementView.luau` (podsumowanie,
  `nearest`, `suggestion`, `rows`, `milestones`, `showcase`, `nextFor`), `Logic/FightStats.deedView`.
- Serwer: `Services/AchievementService.luau` (przepisany: konto, nagrody, kamienie milowe, ciche nadrabianie,
  ogłoszenia, sygnał `DeedEarned`), `Services/FightLogService.luau` (zdarzenie `fight`), `Services/ProfileService.luau`,
  `QuestEvents.luau` (opis zdarzenia).
- Klient: nowa zakładka `UI/Screens/AchievementsWindow/Chronicle.luau` (Chwała z paskiem do następnej nagrody, wszystkie
  nagrody pod (i), 3 najbliższe czyny, kategorie, wiersz czynu: ◆ rangi, nazwa, nagroda, pasek, liczby w stałej kolumnie
  wyrównanej do prawej, opis i seria pod (i)); w `AchievementsWindow/init.luau` minimalnie: zakładka „Kronika” przed
  zakładkami księgi, strona statystyk ukryta na Kronice; `Context.luau`: księga otwiera się na Kronice.
  `Controllers/AchievementController.luau` (toasty czynu / Chwały / zbiorcze, bez śledzenia), `Hud/AchievementToast`
  (kolor rangi), `Hud/QuestTracker` (podpowiedź 90%), `ProfileWindow`.
- Wspólne: `Config.luau` (blok `Achievements`), `Net/Definitions.luau` (bez `AchievementTrack`), `Types.luau`
  (`AchBranch`), `Logic/AccountSchema.luau` (szablony `ach`), `Data/Titles.luau` (pole `rarity?` w typie + blok Kroniki
  na końcu), `Data/UiPalette.luau` (`deedRank`), `Logic/UiArt.luau` (`ach_bestiary`), Localization pl/en (blok
  `-- powroty/kronika 2026-12-15` w miejscu starych kluczy `ach.*`; stare klucze `ach.*` usunięte), `docs/JAK-DODAC.md`
  (wpis „Osiągnięcie / czyn Kroniki”), `tools/WikiData/Basics.luau` (argument `{n}` opisu).
- Testy: `tests/achievements.spec.luau` przepisany (dane, sumy konta, wyczyny, sekrety, Chwała, widok, catch-up);
  poprawione `balance.spec` (zamiast złota i odłamków: nagrody tylko tytuł / kosmetyk), `bestiary.spec`,
  `statsbook.spec`, `titles.spec`, `worldlayout.spec`.

## Dla agenta statystyk / bestiariusza

- `AchievementView.nextFor(st, counter)` daje następny czyn licznika (cel, nagroda) do karty „do 25 000 ▸ …”.
- `Achievements.counterValue` = wartość tej postaci, `Achievements.totalValue` = całe konto.
- `StatsBook.DEFAULT` nie jest już używane (księga otwiera się na Kronice).

## Co zostało

- Wiki nie przegenerowana (robi scalający): nowe tytuły, opisy czynów z `{n}`.
- Wybór gabloty w profilu przez gracza, % graczy z czynem, zakładka magazynu za Chwałę.
- `account.settings.achHint` i jego obsługa w `SettingsService` zostały (nieużywane, pole w schemacie).

## Scalenie z main (2026-12-15, gałąź m-kronika)

Scalone na `merge-powroty` (main + tytuły, bestiariusz, logowanie, przepustka). Obie strony zostały:

- **Seria dni (wątek powtarzalne, f588b5f):** kamienie milowe 7/14/30/60 są czynami Kroniki o starych id `streak7`,
  `streak14`, `streak30`, `streak60` (kategoria Droga, licznik konta `dayStreak`, zdarzenie `streak` z QuestService), z
  tymi samymi nagrodami: tytuł `ach_steadfast`, ramka `frame_streak`, efekt awansu `levelup_streak`, tytuł `ach_unbroken`.
  Rangi wg rzadkości tytułów: 7 i 14 Srebrny, 30 Złoty, 60 Legendarny. Nadrabianie czyta `account.dayStreak` (best /
  count) raz na konto w `Achievements.backfill` (nie w dowodach postaci).
- **Wyczyny bossów (wątek lochy, ef2a0be / 5ae5ec5):** `feat_az_coolhead`, `feat_vg_warm`, `feat_vg_zero`,
  `feat_vg_swift` są wyczynami Kroniki (`feat = true`, kategoria Wyprawy, Złoty) na liczniku `bossFeats` (zdarzenie
  `boss` z `feats`, `Logic/BossFeats`), z tytułami `ach_coolhead`, `ach_hearthkeeper`, `ach_frostbreaker`,
  `ach_dragonsbane` (rzadkość epicka bez zmian). `vg_swift` (< 3,5 min) to coś innego niż `swift_vaelgrath` (< 5 min):
  oba zostają. Kronika ma teraz 126 czynów (24 wyczyny, 11 sekretów), 4805 Chwały.
- **Przepustka:** `Data/Seasons.DEED_ACTIVE = true`. Punkty za czyn idą tylko przez jedno połączenie
  `AchievementService.DeedEarned` → `SeasonService.Deed` (czyn zdobyty w grze, nigdy ciche nadrabianie); stare
  bezpośrednie wywołania `SeasonService.Add(…, "achievement")` / `SeasonService.Deed` w `handle` i w bestiariuszu
  usunięte (punkty liczą się raz). Kamienie Chwały nie dają punktów sezonu.
- **Bestiariusz:** zostają `bv`, `rec`, rekordy, „Pokaż na mapie”, nowe teksty `best.*` / `stats.*`. Czyny krain to teraz
  `master_<kraina>` z nagrodą `best_<kraina>` (tytuł bestiariusza, ten sam moment), a `bestiary_all` daje `best_all`
  (tytuł Kroniki `kr_beastsage` wypadł, dublował `best_all`). Stare tytuły `ach_lore_<kraina>` nakładały się z `best_*`:
  nie są już celem (`Data/Titles legacy = true`, źródło „Dawne osiągnięcie”, poza wiki); kto zdobył osiągnięcie S151
  (`character.ach.done.bestiary_<kraina>`), ten je zachowuje, katalog pokazuje je tylko posiadaczom
  (`Logic/Titles.catalog`). Stare id `bestiary_<kraina>` nie wracają jako czyny (test).
- **Księga:** zakładka „Kronika” stoi przed pięcioma zakładkami księgi (Walka, Bestiariusz, Wyprawy, Rzemiosło,
  Społeczność); strona statystyk chowa się na Kronice, Kronika poza nią, bestiariusz z panelem jak dotąd.
- **Tytuły:** blok Kroniki w `Data/Titles` bez własnych kolorów hex (kolor z rzadkości, zasada agenta tytułów), bez
  podwójnego pola `rarity` w typie. Test „jedno słowo raz” (tytuły): `ach_hearthkeeper` → „Opiekun Ogniska” (był
  „Strażnik Ogniska”), z przepustki `s2_nightwarden` → „Wartownik Nocy”, `s2_veteran` → „Bywalec Wilczej Nocy”.
- **Nie ruszone, czeka (padają już na `merge-powroty` b6aef6b, sprawdzone, nie z tego scalenia):** „Balance ledger
  (S83)” (5 liczb walki z main bez powodu: wingBuffet, areaGrace, charge / cleave / leap windup), CosmeticStyles
  (aura_arena_moon ~ aura_s1_starfrost), glyphs (▸ w `bossIntro.skipButton`, ⤒ w `Logic/TelegraphCue`), NoticeQueue /
  TopBand.slots (3), textcaps (`loot.announce*`), uitheme (`Hud/WorldBossPanel` Color3.fromHex), wikidump
  (`WikiData/Bosses` hhmm na nil).

## Scalenie z main: Pety A (2026-12-15, `merge-powroty`)
- Main dodał 2 osiągnięcia w starym formacie (`pet_treasurer` 50 Elit II → Lisek, `pet_duelist` 20 pojedynków → Żaba,
  `Data/PetLevels.FREE`). Przeniesione jako czyny Kroniki (te same id, srebrne, seria po `elite2_10` / `duel_10`) z
  nagrodą-tytułem `kr_foxfriend` „Przyjaciel Lisa” / `kr_marshking` „Król Mokradeł” (rzadkie). Pet nie jest
  `reward.cosmetic` (zostaje w sklepie, `tests/petbonuses.spec`): `AchievementService.grant` daje go przez `PetLevels.FREE`
  (także przy cichym nadrabianiu).

## Scalenie z main: Kocioł Eksperymentów (2026-12-15, `merge-powroty`)
- Main dodał licznik `discoveries` i 3 osiągnięcia `cauldron1..3` (5/15/30 receptur; tytuły + aura `aura_cauldron` na 30).
  Czyn daje jedną nagrodę, więc seria ma 4 kroki: `cauldron1` 5 brąz „Uczeń Kotła”, `cauldron2` 15 srebro „Szalony
  Alchemik”, nowy `cauldron25` 25 złoto „Mistrz Kotła”, `cauldron3` 30 legendarny = aura (jej `obtain.achievement` bez
  zmian). Tytuły dostały `rarity` (zwykły / rzadki / epicki) zamiast własnego `color`.
