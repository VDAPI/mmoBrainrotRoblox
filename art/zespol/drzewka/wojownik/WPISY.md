# Wojownik, drzewko A: dane (gałąź `drzewka/wojownik-dane`, 2026-12-15)

Projekt: `zespol/drzewka/wojownik/A/PROJEKT.md` (wariant A wybrany przez właściciela). Format: `docs/zespol/drzewka/KONTRAKT.md`.
Plik: `src/shared/Data/Paths/Warrior.luau` zwraca `TreeDef` (`version = 1`). Kształt sprawdza `lune run tools/tree_check.luau Warrior`
(działa bez silnika: czyta plik klasy wprost).

## 1. Co jest w danych

- 3 kierunki: `guardian` (Strażnik, tank), `berserker` (Berserker, obrażenia), `champion` (Czempion, obrażenia, nowy, `order = 3`).
- Pień 5 rzędów (10, 15, 20 romb, 26 umiejętność, 33), podgałęzie po 9 rzędów (40, 44 romb, 48, 52, 56 romb, 60 zwornik,
  70, 80, 90), `need` jak PROJEKT §2.1, pierwszy rząd podgałęzi `needScope = "trunk"`.
- Podgałęzie: `guardian.bastion` (Bastion), `guardian.keeper` (Opiekun), `guardian.standard` (Chorągiew),
  `berserker.hurricane` (Huragan), `berserker.butcher` (Rzeźnik), `champion.slayer` (Pogromca), `champion.gladiator` (Gladiator).
- **102 węzły**: 3 pnie × 6 + 7 podgałęzi × 12. Węzły umiejętności: `guardian_lastBastion` (26), `berserker_carnage` (26),
  `champion_duel` (26, tylko odwołanie `skill = "duel"`, umiejętność dodaje agent haków), `guardian_advanceOrder` (52).
- Layout: `{ chooseLevel = 10, directionPick = "firstPoint", branchPick = "firstPoint", side = { max = 1, maxRows = 3 },
  touch = { rows = 2 }, keystoneMax = 1 }`.
- Punkty (tree_check): pień 15, podgałąź do zwornika 14 (na 60.: 29 ≤ 30), pełna główna 23 (pień + główna 38 ≤ 50),
  wszystko dostępne 53 > 50.
- Buildy wzorcowe (`BranchDef.reference`, po 50 pkt, kolejność zakupu, rotacja, `ranks`, `bar`; `bp` przycinane do
  umiejętności buildu):
  `guardian.loner` (Bastion, miecz + tarcza), `guardian.parry` (Bastion, młot dwuręczny), `guardian.defender` (Opiekun),
  `guardian.commander` (Chorągiew, miecz + tarcza), `berserker.fury` (Huragan, topór, **jedyny `damageReference`**),
  `berserker.butcher` (Rzeźnik), `champion.slayer` (Pogromca, miecz dwuręczny), `champion.gladiator` (Gladiator, szabla + tarcza).
- `statPlan` / `itemWeights` / `titleId` Strażnika i Berserkera bez zmian; Czempion: `statPlan { str = 5, vit = 2 }`,
  wagi: obrażenia 1,2, przetrwanie 1,0, krytyk i obrażenia krytyczne ×1,3; ikona `{ sword2h, sword1h, saber1h }`
  (STATY 3 poprawione: Czempion zamiast Chorążego przy mieczu, szabli i tarczy, plus miecz dwuręczny).

## 2. Decyzje

1. **Chorąży = podgałąź Strażnika o id `standard`** (nie nowe `banner`): PROJEKT §9.5 („mniej zmian”), tytuł
   `path_standard` zostaje i od teraz idzie za podgałęzią: `Data/Titles` req `{ kind = "mainPath", path = "guardian",
   branch = "standard" }`, `Logic/Titles` czyta `Paths.branchOf` (gdy silnik go ma; przyjmuje id `standard` albo
   `guardian.standard`), tytuł podgałęzi wygrywa z tytułem kierunku. Nowy tytuł `path_champion` (kolor `#E6C35C`).
   Węzły Chorągwi mają id `guardian_<nazwa>` (kontrakt §0), klucze `path.guardian.<nazwa>.*`.
2. Klucze podgałęzi: `path.<kierunek>.branch.<id>.name/.desc` (bez kolizji z nazwami węzłów). Etykiety broni:
   `path.weapon.shield` („Najlepiej z tarczą”: Bastion, Gladiator), `path.weapon.onehand` (Opiekun).
3. **Rząd 80 to romb w PROJEKCIE, a kontrakt ma jeden `kind` na rząd**: w danych `kind = "polish"` z 2 węzłami.
   Prośba do silnika: rząd `polish` z 2+ węzłami traktować jak romb (tree_check już tak liczy). Bez tego pełna główna
   kosztuje 26, nie 23 (pień + główna 41 ≤ 50, dalej się mieści).
4. Blok i Parowanie (`guardian_block`): bez bazowego haka; `variants`: tarcza → `block`, broń dwuręczna → `parry`
   (agent haków liczy parowanie tylko z dwuręczną bez tarczy). Jednoręczna bez tarczy: nic.
5. Twierdza (`guardian_citadel`, 70.) z dwuręczną: wariant skraca Ostatni Bastion (opis `path.guardian.citadel.desc2h`),
   żeby dwuręczny Bastion nie tracił 5 pkt szlifu (PROJEKT: tylko jednoręczna).
6. Żywa Forteca: `disables = { skills = { "charge" } }`, ruch przez `passive.pct.moveSpeed = -15`.
7. **Chorąży Legionu: Okrzyk +5 s zamiast ×2**: z Heroldem (+5) Okrzyk trwa 30 s = odnowienie z przełomem 5B;
   ×2 (40–49 s) łamało ROZWOJ 7.3 (paths.spec: czas buffu ≤ odnowienie). Rozkaz Natarcia ×2 i +10 st. przez hak `legionOrder`.
   Wada −20% przez `passive.pct.physAtk/magAtk = -20`.
8. Zaciśnięte Zęby: reguła „5. ranga skraca Bastion o 30 s” jako liniowe 6 → 30 s (`gritBastion`), bo `values` są liniowe.
9. Ostatnie Cięcie (`champion_reaper`): dwuręczna → próg Egzekucji 31 → 35%; inaczej Wyrok dostaje premię kończącą
   `{ hp = 31 → 35, mul = 1,5 }` (dziś Wyrok jej nie ma; 1,5 = limit PvP premii kończącej).
10. Rozbrojenie i Kruszenie Pancerza: jednoręczna → Miażdżący Cios, dwuręczna → Rozbicie (`variants`).
11. Rzeź bez wymogu broni (węzeł bez `weapon`), `unlock` 60 → 26; Ostatni Bastion 60 → 26; Rozkaz Natarcia 60 → 52 i
    `path = "guardian"`. Wartości rang umiejętności bez zmian (Ostatni Bastion r1 46,7% już na 26.: do sesji balansu).
12. Kat 5 → 15% i Pogromca Olbrzymów 3 → 9% wg PROJEKTU (dziś 1,5–4,5 i 4–12).
13. Usunięte klucze tekstów (PROJEKT §8.2, nic ich nie czyta): Niezachwiany, Mistrz Uderzenia, Bastion Drużyny,
    Weteran Frontu, Niezłomny Bastion, Blizny, Zahartowany w Boju, Siła Rozmachu, Zajadłość, Szał, Grzmot, Krwawa Rzeź,
    Proporzec, Marsz, Zapał, Hart Chorążego, Szeroki Krąg, Niespożyte Siły, Weteran Kampanii, Przysięga Chorągwi, Rozkaz
    Hetmański; wszystkie `path.standard.*` (przeniesione do `path.guardian.*`) i stare `.short`. Wszystkie nowe opisy
    ≤ 60 znaków, więc bez `.short`.

## 3. Haki (`passive.hooks`, wartość = pole `values`)

Istniejące (mają odbiorcę w kodzie): `guardPerEnemy`, `threat`, `damagePerEnemy`, `riposte`, `lastStand`, `block`,
`interceptMitigation`, `interceptThorns`, `furyMax`, `furySpeed`, `furyGuard`, `furyLifesteal`, `bleedDamage`,
`killHeal`, `areaRadius` (tylko koła), `bossDamage`, `eliteDamage`, `executioner`, `counterDamage`; aury `allyGuard`
(Osłona „behind”, Szeroka Osłona „circle” 10 st., ×0,6); `modify` jak dotąd (taunt, intercept, battleCry, warBanner,
advanceOrder, lastBastion, shieldWall, carnage `extendOnKill`, crushingBlow / sunder `weaken` i `armorBreakDuration`,
execute / vindicate `finisher`).

Z listy agenta haków (wartości):
| Hak | Węzeł | Pole: r1 → rmax | Znaczenie |
|---|---|---|---|
| `parry` | guardian_block (wariant 2h) | block 4 → 10 | szansa parowania (cios ×0,5) |
| `stillStance` | guardian_stance | stillStance 4 → 10 | % mniej obrażeń po 1 s bez ruchu |
| `ward` | guardian_oathKeeper | ward 25 | % obrażeń podopiecznego przejmowane; `wardTaken 10`, `wardLoss 30` tylko do tekstu wady (= WarriorRules.ward) |
| `lastStandShared` | guardian_lastRedoubt / champion_lastWord | redoubtCd 120 / lastWordCd 90 | > 0 = ratunek 1 HP (wspólna blokada); liczba to odnowienie z PROJEKTU (agent ma stałe 90) |
| `furyAny` | berserker_bloodCall | bloodCallAny 3 → 5 | limit Furii bez pasywki Furia |
| `bleedBurst` | berserker_outpour | outpour 1 | PROJEKT: wybuch przy zużyciu Furii; **agent zrobił próg stosów** (1 = wybuch przy każdym krwawieniu, co 3 s) |
| `bleedStacks` | berserker_bloodbath | bloodbath 3 | krwawienia do 3 stosów |
| `challenged` | champion_faceToFace | faceToFace 3 → 8 | % więcej w Wyzwanego i % mniej od niego (jeden hak) |
| `interruptLock` | champion_interrupt | interrupt 1 → 3 | s blokady przerwanej umiejętności |
| `exposed` | champion_exposed | exposed 30 | PROJEKT: Uderzenie Tarczą / Rozbicie znaczą cel; **agent: Egzekucja / Wyrok** (tekst idzie za kodem agenta) |
| `soloArena` | champion_arenaLaw | arenaLaw 12 | sam na sam ±12%; `arenaPenalty 20` tylko do tekstu (= WarriorRules.soloArena.penalty) |

**Nowe haki bez odbiorcy (60; `paths.spec` „every passive hook … has a receiver” padnie, dopóki ich nie ma)**:
| Hak | Węzeł | Pole: wartość | Co ma robić (PROJEKT) |
|---|---|---|---|
| `gritBastion` | guardian_grit | 6 → 30 | pierwszy spadek < 30% HP (raz na 60 s) skraca odnowienie Ostatniego Bastionu o tyle s |
| `ironAnswer` | guardian_ironAnswer | 10 → 30 | po bloku / parowaniu / kontrze następny cios jednego celu +%, zagrożenie ×2 |
| `bastionUnyielding` | guardian_unyielding | 1 | Ostatni Bastion daje odporność na ogłuszenie i odrzut |
| `blockThorns` | guardian_spikedShield | 20 → 60 | % zablokowanego ciosu wraca do atakującego |
| `blockCap` | guardian_livingFortress 10, guardian_ironWall 2 → 5 | pkt proc. | limit bloku / parowania 25 → 35 (+5) |
| `blockZone` | guardian_livingFortress | 50 | blok / parowanie działa na czerwone strefy: −50% zamiast zera |
| `wallStance` | guardian_citadel | 4 | Mur Tarcz włącza Kamienną Postawę na 4 s |
| `fortressCharge` | guardian_mobileFortress | 2 → 1,5 | Szarża wraca mimo Żywej Fortecy (zdjęcie `disables`) z odnowieniem ×wartość |
| `redoubtBastion` | guardian_lastRedoubt | 1 | ratunek 1 HP odpala Ostatni Bastion bez kosztu i odnowienia |
| `guardRegen` | guardian_valor | 0,2 → 1 | % maks. HP na s, gdy przejmujesz obrażenia (Przechwycenie / podopieczny) |
| `wardSecond` | guardian_twoWards | 10 → 15 | drugi podopieczny, po tyle % każdy |
| `wardArmor` | guardian_armorBond | 20 → 50 | podopieczny dostaje % Twojego pancerza |
| `wardSave` | guardian_lastSacrifice | 90 | raz na 90 s cios śmiertelny w podopiecznego bierzesz na siebie |
| `legionOrder` | guardian_legion | 1 | Rozkaz Natarcia: +10 st. zasięgu, czas ×2 |
| `allySave` | guardian_standardSave | 1 | raz na walkę na sojusznika: cios śmiertelny w zasięgu okrzyku zostawia 1 HP |
| `furyAnyDamage` | berserker_bloodCall | 0,3 | % obrażeń za stos Furii bez pasywki (z pasywką liczy `rage`) |
| `furyDecay` | berserker_amok | 1 → 3 | Furia zaczyna opadać o tyle s później (HOOK_RULES.fury.decayAfter 4) |
| `killFury` | berserker_bloodWave | 1 → 3 | stosy Furii za zabójstwo |
| `areaFury` | berserker_wideSwing | 1 | +Furia, gdy obszarówka trafi 3+ wrogów |
| `areaPull` | berserker_centrifugal | 2 → 4 | obszarówki przyciągają o tyle st. |
| `areaBleed` | berserker_laceration | 20 → 50 | obszarówki nakładają krwawienie % ataku na 4 s |
| `furyCleave` | berserker_furyWhirl | 15 | przy pełnej Furii zwykły atak trafia wrogów w 6 st. za % |
| `furyHold` | berserker_eternalWhirl | 1 | Furia nie opada, póki wróg w 10 st. (premia za wroga: `damagePerEnemy` 1) |
| `loneTargetPenalty` | berserker_eternalWhirl | 20 | −% obrażeń, gdy w 10 st. jest 1 wróg |
| `loneTargetRelief` | berserker_eyeOfStorm | 10 → 20 | zmniejsza karę wyżej (pkt proc.) |
| `furyWave` | berserker_steelHurricane | 20 | przy pełnej Furii co 3 s fala % ataku w 8 st. |
| `bleedDuration` | berserker_rendingCuts | 1 (każda ranga) | wszystkie krwawienia gracza dłużej o s |
| `bleedSpread` | berserker_bloodPlague | 1 → 2 | krwawienie zabitego przeskakuje na tylu wrogów w 8 st. |
| `bleedLifesteal` | berserker_tasteOfBlood | 1 → 2 | pkt proc. wampiryzmu za krwawiącego wroga w 10 st. (do 5) |
| `bleedBurstHeal` | berserker_bloodthirsty | 10 → 30 | Wylew leczy % zadanych obrażeń |
| `bleedBurstRebleed` | berserker_deepWound | 20 → 50 | po Wylewie nowe krwawienie o sile % |
| `bleedFury` | berserker_bloodbath | 2 | każdy krwawiący wróg: 1 Furia co 2 s |
| `healTakenPenalty` | berserker_bloodbath | 30 | −% leczenia z innych źródeł (wada) |
| `healTakenRelief` | berserker_bloodletting | 5 → 15 | zmniejsza karę wyżej |
| `bleedStackDamage` | berserker_bloodthirst | 1 → 3 | % obrażeń w cel za każdy jego stos krwawienia |
| `bleedExtraChance` | berserker_infection | 33 → 100 | szansa na dodatkowy przeskok (Zaraza) albo stos (Łaźnia) |
| `bleedBurstStun` | berserker_riverOfBlood | 1 | Wylew na celu z 3+ stosami ogłusza (nie bossy; gracze 0,5 s) |
| `challengedCritCharge` | champion_quickFeet | 1 → 3 | krytyk w Wyzwanego skraca odnowienie Szarży o s |
| `bossRamp` | champion_giantSlayer | 1 | co 10 s walki z tym samym bossem / Elitą +1% (do 5%) |
| `challengedArmorShred` | champion_weakSpot | 1 → 2 | krytyk w Wyzwanego: −% pancerza na 8 s (do 5 stosów) |
| `dodgeZoneStrike` | champion_patience | 25 → 50 | uniknięta czerwona strefa: następny cios +% |
| `finisherReset` | champion_fatesVerdict | 10 | Egzekucja / Wyrok poniżej progu odnawia się od razu, raz na 10 s |
| `bossCcReduce` | champion_unbending | 5 → 15 | przy Wyzwanym bossie: bez odrzutu, ogłuszenia krótsze o % |
| `zoneHitDamage` | champion_vengeance | 10 → 25 | trafiony czerwoną strefą: +% obrażeń na 4 s |
| `titanRamp` / `titanCap` | champion_titanslayer 4 / 40, champion_bigCap +3,3 → +10 | % | +4% co 5 s walki z Wyzwanym, pułap 40 (+10) |
| `offTargetPenalty` | champion_titanslayer | 40 | −% obrażeń w inne cele (wada) |
| `areaNoFury` | champion_titanslayer | 1 | obszarówki nie dają Furii (wada) |
| `titanGrace` | champion_duelRhythm | 2 → 6 | narastanie nie zeruje się przez s przerwy |
| `titanInterval` | champion_quickRamp | 0,33 → 1 | narastanie o s częściej (5 → 4 s) |
| `titanCrit` | champion_finalBlow | 1 | przy pełnym narastaniu Egzekucja / Wyrok zawsze krytyczne |
| `ccReflect` | champion_shieldReflect | 16 → 10 | blok odbija kontrolę na rzucającego, raz na s |
| `chargeAway` | champion_sidestep | 0,5 → 1,5 | Szarża może odskoczyć 10 st. od celu, potem s odporności na kontrolę |
| `ccReduce` | champion_willToFight | 8 → 20 | kontrola na Tobie krótsza o % (razem z PvP ×0,5 najwyżej −60%) |
| `challengedHealCut` | champion_bloodyDuel | 15 → 30 | Wyzwany −% otrzymywanego leczenia (razem najwyżej −40%) |
| `counterStun` | champion_masterCounter | 0,5 | kontratak ogłusza na s (raz na 8 s) |
| `ccHeal` | champion_bloodOnSand | 1 → 5 | Twoje ogłuszenie / przerwanie leczy % maks. HP (PvP ×0,7) |
| `soloArenaTwo` | champion_arenaMaster | 0,6 → 0,8 | Prawo Areny działa do 2 wrogów z premią ×wartość |
| `soloArenaRelief` | champion_loneWolf | 4 → 10 | kara Prawa Areny (+20%) mniejsza o pkt proc. |
| `lastWordImmune` | champion_lastWord | 1,5 | po ratunku 1 HP s odporności na kontrolę |

Wszystkie powyższe wymagają też wpisów w `tests/SkillModel` (`HOOKS_MODELLED` / `HOOKS_NONE`).

## 4. Niepewne / do zrobienia poza tą gałęzią

- **Silnik**: rząd 80 polish z 2 węzłami = romb (punkt 2.3); `paths.spec` ma stare testy Wojownika (S75: 11 rzędów,
  Cover ×1/3, ranks 42, SKILL_ROWS, „every class passes the checks”): do przeniesienia na `TreeDef`.
- **Agent haków**: 60 haków bez odbiorcy (tabela wyżej); rozbieżności `bleedBurst` i `exposed` z PROJEKTEM;
  `HOOK_RULES.carnage.resets` (Data/Paths/init) dalej `charge, bladeWhirl`, PROJEKT chce z jednoręczną `earthquake`.
- **Balans**: `tests/Balance.luau` i `tests/fixtures/balance_paths.json` używają kluczy `standard.commander`,
  `standard.warden` (znika), `guardian.loner`, `guardian.defender`, `berserker.fury`, `berserker.butcher`; teraz są
  `guardian.commander`, `guardian.parry`, `champion.slayer`, `champion.gladiator`. Model trzeba przeliczyć (PROJEKT §10).
  Ostatni Bastion r1 46,7% już od 26. poziomu (PROJEKT mówi 40%).
- **Wiki**: `npm run data` dopiero z silnikiem (stary `Data/Paths/init` nie czyta `TreeDef`).
- `tests/fury.spec`: test Bitewnego Rytmu przepisany na Zew Krwi (limit z pasywką +1 → +3).
- `tools/balance_reasons.luau`: powody `Paths/Warrior:*` i trzech `unlock` (sesja 2026-12-15).

## 5. Integracja (dyrektor-tech, 2026-12-15)

- Haki bez kodu → węzły `soon = true` (55, `BRAKI-HAKOW.md`); zamiana na istniejący hak tylko w Zewie Krwi
  (`furyAnyDamage` → `furyDamage`), plus `furySpeed` 0,3 → 1 (T-SK2 Furii na 20).
- Wylew: `outpour = 3` (próg stosów, jak w HAKI.md); Odsłonięcie: tekst „po Egzekucji / Wyroku, {exposedTime} s”;
  `wardTaken`, `wardLoss`, `arenaPenalty`, `arenaRadius`, `arenaCrowd`, `exposedTime`, `redoubtCd`, `lastWordCd`
  czytane z `Data/WarriorRules` (jedno źródło). Krótkie opisy `.short` dla Zewu Krwi, Wylewu, Odsłonięcia, Prawa Areny.
- Glify bez czcionki Robloxa i krzyże (glyphs.spec) podmienione; en „Block and Parry” → „Block and Deflect” (cecha Parry).
