# bossy.pomysly v1: wpisy do plików wspólnych

Localization, `Data/*`, `tools/balance_reasons.luau`, testy i teksty wiki są już w commitach (jeden punkt = jeden commit). Do wpisania zostaje:

## docs/DECYZJE.md
- 2026-12-23 bossy pomysly: przerywanie zaklęć solo `FEW[1].channel` 1,4 → 0,7 (tylko Requiem i Zero Absolutne); HP i ciosy solo bez zmian.
  Odwraca regułę S134 „w pojedynkę nie do przerwania” (`S134.*.channel.solo`: teraz 3,5–4,5 s).
- Zegar stania w miejscu stoi przy złotym kręgu na ziemi i gdy boss jest zachwiany, skuty albo leży. Kajdany wstrzymują następną fazę i lawę.
- Telegrafy bossów idą do 240 studów (`Combat.bossFxRadius`). Cierń: serwer sprawdza 30 + 8 studów (`BossTuning.thorn`). „Szybki smok” 4,5 min.
- Przelot smoka: `ResolveOpts.sweep` (część linii, każdy gracz raz). Między przelotami `Boss.CastNow("blizzard")`.
- Kosze Vaelgratha: palą się 2 z 4 sąsiednich, co 10 s przejście (`BossTuning.braziers`).
- Grimrok faza 3 bez tarczy: `Summon.drums` i `BossTuning.drums`; bęben milknie, gdy gracz do niego dobiegnie (bez uderzenia, żeby nie
  robić z niego potwora).
- Morvane: Żniwo Dusz od fazy 2 z sarkofagu bliższego celowi (`BossTuning.sarcophagi`), co 20 s zamiast 16.

## docs/SESJE.md
- 2026-12-23 bossy pomysly v1 (gałąź `zespol/bossy/pomysly-v1`): `Entities/Boss` (haki `calls`, `onCast`, `CastNow`, `phaseHeldUntil`), nowy
  `Entities/ArenaSign` (proste znaki sali), `BossScripts/*`, `CombatService` (`sweep`, `bossReach`), `Logic/VaelgrathFight.brazier`,
  `Logic/AzgorFight.runeRing`. Bez Studio.

## docs/PROGRESS.md
- Bębny i sarkofagi Morvane mają proste znaki (`ArenaSign`), do podmiany przy nowych modelach sal.
