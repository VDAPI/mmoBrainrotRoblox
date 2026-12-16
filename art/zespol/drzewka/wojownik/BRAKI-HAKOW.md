# Wojownik, drzewko A: węzły `soon` (haki bez kodu, 2026-12-15)

Węzeł z `soon = true` (`src/shared/Data/Paths/Warrior.luau`) da się kupić, ale nie daje **żadnego** efektu
(`Logic/Paths.activeNodes` go pomija, więc także jego działające części i wada zwornika), a okno pokazuje go jako
nieaktywny z powodem `paths.error.soon` („Wkrótce” / „Coming soon”). Test „every passive hook of a path node has a
receiver in the code” (`tests/paths.spec.luau`) pomija węzły `soon`.

Jak zdjąć `soon`: napisz odbiorcę haka (`WarriorService` / `CombatService` / `Logic/WarriorHooks`, wzór w `HAKI.md`,
stałe w `Data/WarriorRules`), dopisz hak w `tests/SkillModel` (`HOOKS_MODELLED` albo `HOOKS_NONE`), usuń `soon = true`
z węzła i jego wiersz stąd. Opisy „Co ma robić” z `WPISY.md` §3 (PROJEKT A). Zamiana na istniejący hak: tylko Zew Krwi
(`furyAnyDamage` → `furyDamage`, jak w `HAKI.md`).

**19 węzłów**, tylko Berserker (Strażnik i Czempion zrobione 2026-12-16, gałęzie `drzewka/woj-haki-guardian` i `drzewka/woj-haki-champion`) (kolejność: kierunek → podgałąź → rząd). Wartość `a → b` = ranga 1 → ranga maks. (liniowo).

### Berserker → pień (`berserker`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Amok `berserker_amok` | 20 | 3 | `furyDecay` (amok: 1 → 3) |  | Furia zaczyna opadać o tyle s później (HOOK_RULES.fury.decayAfter 4) |
| Krwawa Fala `berserker_bloodWave` | 20 | 3 | `killFury` (bloodWave: 1 → 3) |  | stosy Furii za zabójstwo |

### Berserker → Huragan (`berserker.hurricane`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Szeroki Zamach `berserker_wideSwing` | 40 | 3 | `areaFury` (wideFury: 1) | hak `areaRadius` (wideSwing: 10 → 30) | +Furia, gdy obszarówka trafi 3+ wrogów |
| Odśrodkowa `berserker_centrifugal` | 44 | 3 | `areaPull` (centrifugal: 2 → 4) |  | obszarówki przyciągają o tyle st. |
| Rozcięcie `berserker_laceration` | 44 | 3 | `areaBleed` (laceration: 20 → 50) |  | obszarówki nakładają krwawienie % ataku na 4 s |
| Wir Furii `berserker_furyWhirl` | 52 | 1 | `furyCleave` (furyWhirl: 60) |  | przy pełnej Furii zwykły atak trafia wrogów w 6 st. za % |
| Wieczny Wir `berserker_eternalWhirl` | 60 | 1 | `furyHold` (furyHold: 1); `loneTargetPenalty` (lonePenalty: 20) | hak `damagePerEnemy` (eternalWhirl: 3) | Furia nie opada, póki wróg w 10 st. (premia za wroga: `damagePerEnemy` 3); −% obrażeń, gdy w 10 st. jest 1 wróg |
| Oko Cyklonu `berserker_eyeOfStorm` | 80 | 3 | `loneTargetRelief` (eyeOfStorm: 5 → 10) |  | zmniejsza karę wyżej (pkt proc.) |
| Huragan Stali `berserker_steelHurricane` | 90 | 1 | `furyWave` (furyWave: 60) |  | przy pełnej Furii co 3 s fala % ataku w 8 st. |

### Berserker → Rzeźnik (`berserker.butcher`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Rozdzierające Cięcia `berserker_rendingCuts` | 40 | 3 | `bleedDuration` (rendingCuts: 1 → 3) |  | wszystkie krwawienia gracza dłużej o s |
| Zaraza Krwi `berserker_bloodPlague` | 44 | 3 | `bleedSpread` (bloodPlague: 1 → 2) |  | krwawienie zabitego przeskakuje na tylu wrogów w 8 st. |
| Smak Krwi `berserker_tasteOfBlood` | 48 | 3 | `bleedLifesteal` (tasteOfBlood: 1 → 2) |  | pkt proc. wampiryzmu za krwawiącego wroga w 10 st. (do 5) |
| Krwiożerczy `berserker_bloodthirsty` | 56 | 3 | `bleedBurstHeal` (bloodthirsty: 10 → 30) |  | Wylew leczy % zadanych obrażeń |
| Głęboka Rana `berserker_deepWound` | 56 | 3 | `bleedBurstRebleed` (deepWound: 20 → 50) |  | po Wylewie nowe krwawienie o sile % |
| Krwawa Łaźnia `berserker_bloodbath` | 60 | 1 | `bleedFury` (bloodbathFury: 2); `healTakenPenalty` (bloodbathHeal: 30) | hak `bleedStacks` (bloodbath: 3) | każdy krwawiący wróg: 1 Furia co 2 s; −% leczenia z innych źródeł (wada) |
| Żądza Krwi `berserker_bloodthirst` | 70 | 5 | `bleedStackDamage` (bloodthirst: 1 → 3) |  | % obrażeń w cel za każdy jego stos krwawienia |
| Zakażenie `berserker_infection` | 80 | 3 | `bleedExtraChance` (infection: 33 → 100) |  | szansa na dodatkowy przeskok (Zaraza) albo stos (Łaźnia) |
| Upust `berserker_bloodletting` | 80 | 3 | `healTakenRelief` (bloodletting: 5 → 15) |  | zmniejsza karę wyżej |
| Rzeka Krwi `berserker_riverOfBlood` | 90 | 1 | `bleedBurstStun` (riverOfBlood: 1) |  | Wylew na celu z 3+ stosami ogłusza (nie bossy; gracze 0,5 s) |
