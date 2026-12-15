# Wojownik, drzewko A: węzły `soon` (haki bez kodu, 2026-12-15)

Węzeł z `soon = true` (`src/shared/Data/Paths/Warrior.luau`) da się kupić, ale nie daje **żadnego** efektu
(`Logic/Paths.activeNodes` go pomija, więc także jego działające części i wada zwornika), a okno pokazuje go jako
nieaktywny z powodem `paths.error.soon` („Wkrótce” / „Coming soon”). Test „every passive hook of a path node has a
receiver in the code” (`tests/paths.spec.luau`) pomija węzły `soon`.

Jak zdjąć `soon`: napisz odbiorcę haka (`WarriorService` / `CombatService` / `Logic/WarriorHooks`, wzór w `HAKI.md`,
stałe w `Data/WarriorRules`), dopisz hak w `tests/SkillModel` (`HOOKS_MODELLED` albo `HOOKS_NONE`), usuń `soon = true`
z węzła i jego wiersz stąd. Opisy „Co ma robić” z `WPISY.md` §3 (PROJEKT A). Zamiana na istniejący hak: tylko Zew Krwi
(`furyAnyDamage` → `furyDamage`, jak w `HAKI.md`).

**55 węzłów** (kolejność: kierunek → podgałąź → rząd). Wartość `a → b` = ranga 1 → ranga maks. (liniowo).

### Strażnik → pień (`guardian`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Zaciśnięte Zęby `guardian_grit` | 33 | 5 | `gritBastion` (gritBastion: 6 → 30) | hak `lastStand` (grit: 4 → 12) | pierwszy spadek < 30% HP (raz na 60 s) skraca odnowienie Ostatniego Bastionu o tyle s |

### Strażnik → Bastion (`guardian.bastion`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Żelazna Odpowiedź `guardian_ironAnswer` | 48 | 3 | `ironAnswer` (ironAnswer: 10 → 30) |  | po bloku / parowaniu / kontrze następny cios jednego celu +%, zagrożenie ×2 |
| Niewzruszony `guardian_unyielding` | 52 | 1 | `bastionUnyielding` (unyielding: 1) |  | Ostatni Bastion daje odporność na ogłuszenie i odrzut |
| Kolczasta Tarcza `guardian_spikedShield` | 56 | 3 | `blockThorns` (spiked: 20 → 60) |  | % zablokowanego ciosu wraca do atakującego |
| Żywa Forteca `guardian_livingFortress` | 60 | 1 | `blockCap` (fortressCap: 10); `blockZone` (fortressZone: 50) | pct `moveSpeed`; disables (wada); values fortressMove: -15 | limit bloku / parowania 25 → 35 (+5); blok / parowanie działa na czerwone strefy: −50% zamiast zera |
| Twierdza `guardian_citadel` | 70 | 5 | `wallStance` (wallStance: 4) | modify `shieldWall`; values citadel: 0.95 → 0.75 | Mur Tarcz włącza Kamienną Postawę na 4 s |
| Mur z Żelaza `guardian_ironWall` | 80 | 3 | `blockCap` (ironWall: 2 → 5) |  | limit bloku / parowania 25 → 35 (+5) |
| Ruchoma Twierdza `guardian_mobileFortress` | 80 | 3 | `fortressCharge` (mobileCharge: 2 → 1.5) | pct `moveSpeed`; values mobileMove: 4 → 10 | Szarża wraca mimo Żywej Fortecy (zdjęcie `disables`) z odnowieniem ×wartość |
| Ostatnia Reduta `guardian_lastRedoubt` | 90 | 1 | `redoubtBastion` (redoubt: 1) | hak `lastStandShared` (redoubtCd: 90) | ratunek 1 HP odpala Ostatni Bastion bez kosztu i odnowienia |

### Strażnik → Opiekun (`guardian.keeper`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Męstwo `guardian_valor` | 70 | 5 | `guardRegen` (valor: 0.2 → 1) |  | % maks. HP na s, gdy przejmujesz obrażenia (Przechwycenie / podopieczny) |
| Dwaj Podopieczni `guardian_twoWards` | 80 | 3 | `wardSecond` (wardSecond: 10 → 15) |  | drugi podopieczny, po tyle % każdy |
| Więź Pancerza `guardian_armorBond` | 80 | 3 | `wardArmor` (wardArmor: 20 → 50) |  | podopieczny dostaje % Twojego pancerza |
| Ostatnia Ofiara `guardian_lastSacrifice` | 90 | 1 | `wardSave` (wardSave: 90) |  | raz na 90 s cios śmiertelny w podopiecznego bierzesz na siebie |

### Strażnik → Chorągiew (`guardian.standard`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Chorąży Legionu `guardian_legion` | 60 | 1 | `legionOrder` (legionOrder: 1) | modify `battleCry`; pct `magAtk`; pct `physAtk`; values legionRadius: 10, legionSelf: -20, legionTime: 5 | Rozkaz Natarcia: +10 st. zasięgu, czas ×2 |
| Sztandar Nie Pada `guardian_standardSave` | 90 | 1 | `allySave` (standardSave: 1) |  | raz na walkę na sojusznika: cios śmiertelny w zasięgu okrzyku zostawia 1 HP |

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

### Czempion → pień (`champion`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Szybkie Nogi `champion_quickFeet` | 20 | 3 | `challengedCritCharge` (quickFeet: 1 → 3) |  | krytyk w Wyzwanego skraca odnowienie Szarży o s |

### Czempion → Pogromca (`champion.slayer`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Pogromca Olbrzymów `champion_giantSlayer` | 40 | 3 | `bossRamp` (bossRamp: 1) | hak `bossDamage` (giantSlayer: 3 → 9); hak `eliteDamage` (giantSlayer: 3 → 9) | co 10 s walki z tym samym bossem / Elitą +1% (do 5%) |
| Słaby Punkt `champion_weakSpot` | 44 | 3 | `challengedArmorShred` (weakSpot: 1 → 2) |  | krytyk w Wyzwanego: −% pancerza na 8 s (do 5 stosów) |
| Cierpliwość `champion_patience` | 44 | 3 | `dodgeZoneStrike` (patience: 25 → 50) |  | uniknięta czerwona strefa: następny cios +% |
| Wyrok Losu `champion_fatesVerdict` | 52 | 1 | `finisherReset` (fatesVerdict: 10) |  | Egzekucja / Wyrok poniżej progu odnawia się od razu, raz na 10 s |
| Nieugięty `champion_unbending` | 56 | 3 | `bossCcReduce` (unbending: 5 → 15) |  | przy Wyzwanym bossie: bez odrzutu, ogłuszenia krótsze o % |
| Zemsta `champion_vengeance` | 56 | 3 | `zoneHitDamage` (vengeance: 10 → 25) |  | trafiony czerwoną strefą: +% obrażeń na 4 s |
| Tytanobójca `champion_titanslayer` | 60 | 1 | `areaNoFury` (areaNoFury: 1); `offTargetPenalty` (offTarget: 40); `titanCap` (titanCap: 40); `titanRamp` (titanRamp: 4) |  | obszarówki nie dają Furii (wada); −% obrażeń w inne cele (wada); ?; +4% co 5 s walki z Wyzwanym, pułap 40 (+10) |
| Rytm Pojedynku `champion_duelRhythm` | 70 | 5 | `titanGrace` (duelRhythm: 2 → 6) |  | narastanie nie zeruje się przez s przerwy |
| Szybki Rozpęd `champion_quickRamp` | 80 | 3 | `titanInterval` (quickRamp: 0.33 → 1) |  | narastanie o s częściej (5 → 4 s) |
| Wyższy Pułap `champion_bigCap` | 80 | 3 | `titanCap` (bigCap: 3.3 → 10) |  | ? |
| Ostateczny Cios `champion_finalBlow` | 90 | 1 | `titanCrit` (finalBlow: 1) |  | przy pełnym narastaniu Egzekucja / Wyrok zawsze krytyczne |

### Czempion → Gladiator (`champion.gladiator`)

| Węzeł | Poz. | Rangi | Haki bez kodu (pole: wartość) | Reszta węzła (już w kodzie, dziś wyłączona przez `soon`) | Co ma robić |
|---|---|---|---|---|---|
| Odbicie Tarczą `champion_shieldReflect` | 44 | 3 | `ccReflect` (shieldReflect: 16 → 10) |  | blok odbija kontrolę na rzucającego, raz na s |
| Unik w Bok `champion_sidestep` | 44 | 3 | `chargeAway` (sidestep: 0.5 → 1.5) |  | Szarża może odskoczyć 10 st. od celu, potem s odporności na kontrolę |
| Wola Walki `champion_willToFight` | 48 | 3 | `ccReduce` (willToFight: 8 → 20) |  | kontrola na Tobie krótsza o % (razem z PvP ×0,5 najwyżej −60%) |
| Krwawy Pojedynek `champion_bloodyDuel` | 56 | 3 | `challengedHealCut` (bloodyDuel: 15 → 30) |  | Wyzwany −% otrzymywanego leczenia (razem najwyżej −40%) |
| Kontra Mistrza `champion_masterCounter` | 56 | 3 | `counterStun` (counterStun: 0.5) | hak `counterDamage` (masterCounter: 20 → 50) | kontratak ogłusza na s (raz na 8 s) |
| Krew na Piasku `champion_bloodOnSand` | 70 | 5 | `ccHeal` (bloodOnSand: 1 → 5) |  | Twoje ogłuszenie / przerwanie leczy % maks. HP (PvP ×0,7) |
| Mistrz Areny `champion_arenaMaster` | 80 | 3 | `soloArenaTwo` (arenaMaster: 0.6 → 0.8) |  | Prawo Areny działa do 2 wrogów z premią ×wartość |
| Samotny Wilk `champion_loneWolf` | 80 | 3 | `soloArenaRelief` (loneWolf: 4 → 10) |  | kara Prawa Areny (+20%) mniejsza o pkt proc. |
| Ostatnie Słowo `champion_lastWord` | 90 | 1 | `lastWordImmune` (lastWord: 1.5) | hak `lastStandShared` (lastWordCd: 90) | po ratunku 1 HP s odporności na kontrolę |
