# Wdrożenie: bestiariusz i księga statystyk (powroty, faza 2, 2026-12-15)

Gałąź `powroty/bestiariusz`. Raport audytu: `docs/zespol/powroty/audyt/ksiega/RAPORT.md` (makieta.png, makieta2.png).

## Decyzje (do `docs/DECYZJE.md`)

- **Progi bestiariusza 1/10/50/200, bossowie 1/3/10/25** (Wygląd, Walka, Słabości, Mistrz). Liczone z surowych zabić
  (`character.ach.b`), więc stare zapisy same mają nowe stopnie, bez migracji (test w `bestiary.spec`). Punkty
  1/3/5/10 i 3/5/10/25.
- **Bestiariusz działa przy pauzie osiągnięć:** komunikat przy każdym progu (pierwszy: „Nowy wpis: …”), premia
  +1% obrażeń przeciw rodzinie za Mistrza (max 3%) wróciła. Pauza zabierała ją w `AchievementService.familyHooks`;
  premia jest hakiem `vs_<rodzina>` w `CombatService.RegisterHookProvider` jak linia przedmiotu (to jest jej właściwe
  miejsce, nie `StatService`: `vs_` to mnożnik obrażeń przeciw rodzinie, nie statystyka postaci).
- **Tytuły krainy bez osiągnięć:** nowy rodzaj wymagania `req.kind = "bestiary"` (`region` albo brak = cała księga)
  liczony z bestiariusza postaci (`Logic/Titles`). Blok „Bestiariusz” na końcu `Data/Titles`: Tropiciel Łąk / Boru (rare),
  Pustkowi / Szczytów (epic), Mistrz Bestiariusza (legendary). Stare `ach_lore_*` (za osiągnięcia `bestiary_<kraina>`)
  zostały: do decyzji scalającego / agenta osiągnięć, czy je usunąć (powielają sens).
- **Łupy od pierwszego wypadnięcia,** częstość słowami (często ≥25%, czasem ≥5%, rzadko) od progu Mistrz
  (`Data/Bestiary.FREQ`; nazwane przedmioty bossa liczone jako rzadkie `NAMED_CHANCE`).
- **Odmiany** (Elita, Elita II z imienną nazwą) liczone osobno w `character.ach.bv` (reconcile, bez migracji).
- **Rekordy księgi** w `character.ach.rec` (`Logic/Records`): seria zabić bez śmierci, zabicia dziś, najmocniejszy cios
  (`CombatService.MonsterDamaged`), najszybsza wygrana z bossem lochu (od pojawienia się bossa; DungeonService dokłada
  `seconds` do zdarzenia „boss”), śmierci według stworzenia (ostatni potwór, który zranił w ciągu 15 s) i ostatnia śmierć.
- **Czas w grze** w księdze: serwer co 30 s replikuje `character.playtime` (CharacterService), klient dolicza sekundy.
- **Podglądy 3D w oknach nie kręcą się same** (WorldMap/Preview, także karta mapy świata); obrót przeciągnięciem.

## Co zrobiono

- Dane i logika: `Data/Bestiary` (4 progi, REVEAL look/combat/weak/master, NEAR, FREQ, szanse łupów, zdolność Elity II,
  odmiany, klucz opowieści), `Logic/Bestiary` (filtry, podsumowanie, odmiany, widok z sekcjami, `where` dla mapy,
  `placeLevels`), nowy `Logic/Records`, `Logic/StatsBook` (pasek 4 dużych liczb `hero`, linie kontekstu, Rekordy,
  Śmierci z historią, zwinięte Pojedynki i klasy z podsumowaniem, bez poziomu postaci, czas gry), `Logic/Titles`.
- Serwer: `AchievementService` (progi bez pauzy, hak rodziny bez pauzy, odmiany, rekordy, odświeżenie tytułów po
  opanowaniu krainy), `DungeonService` (czas walki), `CharacterService` (replikacja czasu gry).
- UI: `AchievementsWindow/BestiaryTab` (pasek Poznane/Opanowane + filtry, kafelek z paskiem, kropkami i pełną nazwą,
  złota ramka Mistrza, sylwetka i poziom nieznanego, panel z osią progów, sekcjami i „Pokaż na mapie”, arkusz telefonu
  z podglądem 120 i przyciskami w jednym rzędzie), `Stats` (pasek wizytówki 4/2×2, karty: etykieta z lewej, liczba
  równo przy prawej krawędzi, linia kontekstu; zwijanie przez `Section.state`), `WorldMap/Preview` (przeciąganie,
  sylwetka), `Context` (prop `ShowOnMap`, znak zakładki ◆), `AchievementController` (teksty komunikatów, mapa).
- Teksty pl/en: progi, filtry, sekcje, wskazówki 12 zdolności, opowieści 54 wpisów, rekordy, podsumowania, tytuły;
  usunięte martwe klucze `best.*` i `stats.level`, `stats.pvpDeaths`, stare grupy. „Lochy pełną grupą”.
- Zwinięcia: `Data/Folds/World` (`statsPvp`, `statsClasses`, `best_<kraina>_<open|cave|dungeon>`).
- Testy: `bestiary.spec` (progi, stare zapisy, filtry, odmiany, częstość, tytuły, cel mapy), `statsbook.spec`
  (wizytówka, kontekst, rekordy, zwinięcia), nowy `records.spec`, `worldlayout.spec` (etykiety wizytówki),
  `achievements.spec` (szablon), `textcaps.spec` (wyjątek „obronę”).
- `docs/DESIGN.md` §20c, `docs/JAK-DODAC.md` (wpis bestiariusza).

## Pliki wspólne ruszone

`Data/Localization/pl.luau`, `en.luau` (blok `best.*` w miejscu starego, blok `stats.*` po `stats.classDeaths`, tytuły
po `title.ach_lore_frostpeak`, `title.src.bestiary`), `Data/Titles.luau` (pole `rarity` w typie, rodzaj wymagania,
blok na końcu), `Logic/AccountSchema.luau` (`bv`, `rec` w `ach`), `Logic/Achievements.luau` (typ gałęzi),
`Logic/WorldLayout.luau` (STATS_BOOK), `Data/Folds/World.luau`, `server/QuestEvents.luau` (komentarz).
Bez zmian w `Config`, `Net/Definitions`, `Types`.

## Co zostało

- Ikona słabości przy pasku HP potwora w świecie (raport, przebudowa p. 5) nie zrobiona.
- „Najrzadszy łup” i „Najwięcej złota naraz” z makiety nie mają liczników (wizytówka Walki: czas, zabite, bossowie,
  śmierci).
- Wiki nieregenerowana (zmiana `Data/Bestiary`, nowe tytuły i rodzaj wymagania `bestiary`): `npm run data` przy scalaniu.
