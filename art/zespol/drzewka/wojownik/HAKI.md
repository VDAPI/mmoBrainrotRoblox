# Wojownik, drzewko A: haki walki (`passive.hooks`)

Dla agenta danych `Data/Paths/Warrior.luau`: węzeł daje liczbę pod nazwą haka (`passive.hooks = { <hak> = "<pole values>" }`,
wartości z kilku węzłów się sumują, jak dziś `block`, `riposte`, `furyMax`). Stałe reguł (nie z węzłów) są w
`src/shared/Data/WarriorRules.luau`, czyste zasady w `src/shared/Logic/WarriorHooks.luau`, serwer w
`src/server/Services/WarriorService.luau` (plus miejsca niżej). Testy: `tests/warriorhooks.spec.luau`.

| Hak | Wartość z węzła (`values`) | Co robi | Gdzie czytany |
|---|---|---|---|
| `parry` | szansa w % (Blok / Parowanie 4 → 10) | Dodaje się do szansy bloku (wspólny limit `Combat.blockCap` 25, PvP ×0,5 po limicie). Z bronią dwuręczną (`sword2h`, `axe2h`, `hammer2h`, `spear2h`) i bez tarczy „blok” jest parowaniem: cios wchodzi za `WarriorRules.parry.mul` (50%). Z tarczą działa jak zwykły blok. Każde parowanie liczy się jako blok (Wyrok, 5 energii) | `CombatService` `guardOf` / `landParry` (ciosy potworów i graczy), `onBlock` |
| `furyAny` | stosy (Zew Krwi 3 → 5) | Furia bez pasywki `rage`: limit = hak (najwyżej `HOOK_RULES.fury.maxStacks`). Z `rage` dalej rządzi `furyMax` (więc „+1 → +3 z Furią” Zewu Krwi dajcie jako `furyMax`). Obrażenia za stos: istniejący hak `furyDamage` (+0,3% za stos Zewu Krwi) | `Logic/Fury.cap(furyMax, rage, max, furyAny)`, `StatusEffectService.FuryMax`, `tests/SkillModel` |
| `challenged` | % (Oko w Oko 3 → 8) | „Wyzwany”: cel Pojedynku, a bez Pojedynku ostatni wróg trafiony umiejętnością jednego celu (pamięć `challenged.memory` 10 s). +X% obrażeń w niego i −X% obrażeń od niego (limit `challenged.cap` 30) | `WarriorService` (`offense`, `reduction`, `onHit`) |
| `bleedBurst` | próg stosów (Wylew: 3) | Gdy krwawienia gracza na celu osiągną próg, cała niezapłacona reszta spada naraz na cel, a `bleedBurst.splash` (50%) na innych wrogów w `bleedBurst.radius` (6 st.); najwyżej raz na `gap` (3 s) na cel | `WarriorService.burst`, `StatusEffectService.DrainDot`, `CombatService.DotBurst` |
| `bleedStacks` | stosy (Krwawa Łaźnia 3, Zakażenie 4) | Krwawienia gracza kumulują się do N stosów zamiast odnawiać (najwyżej `bleedStacks.max` 5; własne stosy umiejętności zostają, jeśli większe) | `StatusEffectService.Apply` |
| `interruptLock` | sekundy (Przerwanie 1 → 3) | Trafienie Uderzeniem Tarczą, Tupnięciem albo Szarżą: gracz traci rzut / kanał / wiązkę, a ta umiejętność jest zablokowana na X s (×0,5 w PvP, czyli najwyżej 1,5 s; limit `interrupt.maxLock`). Potwór (nie boss, nie Elita II): przerwany zamach i czerwona strefa | `WarriorService.interrupt`, `SkillService.InterruptLock`, `Monster.Interrupt` |
| `exposed` | % (Odsłonięcie 30) | Trafienie finiszerem (Egzekucja, Wyrok) zostawia na celu podatność +X% na `exposed.duration` (4 s). Kategoria `enemyWeak`: liczy się najsilniejsza, bez kumulacji | `WarriorService.onHit` (efekt `vulnerability`, klucz `warrior_exposed`) |
| `ward` | % przejmowanych obrażeń (Strażnik Przysięgi 25; Dwaj Podopieczni 10 → 15) | Podopieczny = członek drużyny, którego Wojownik ostatnio zaznaczył (zostaje, dopóki nie zaznaczy innego). Co 1 s dostaje przechwycenie (`intercept`) X% w zasięgu 20 st.: limit 25% maks. HP Wojownika na s jak Mur Tarcz. Wada: Wojownik +10% otrzymywanych obrażeń, śmierć podopiecznego = −30% maks. HP na 10 s | `WarriorService.wardPass` / `wardDied` / `amplify` |
| `soloArena` | % (Prawo Areny 12) | Wrogowie w 15 st. (potwory i gracze, których wolno atakować): dokładnie jeden = +X% obrażeń i −X% otrzymanych; 3 i więcej = +`soloArena.penalty` (20)% otrzymanych | `WarriorService` (`offense`, `reduction`, `amplify`) |
| `stillStance` | % (Kamienna Postawa 4 → 10) | Po 1 s bez kroku (tolerancja 0,5 st.) −X% otrzymanych obrażeń (własny wpis redukcji, jak pancerz); znika przy pierwszym kroku | `WarriorService.stancePass` / `reduction` |
| `lastStandShared` | > 0 (np. 1) | Każdy węzeł „zostaw 1 HP” (Ostatnia Reduta, Ostatnie Słowo, Sztandar Nie Pada, Ostatnia Ofiara) daje ten hak; śmiertelny cios (potwór, gracz, przechwycenie) zostawia 1 HP, potem wszystkie czekają razem `lastStand.lock` (90 s). Filtr po Sercu Feniksa, przed Aniołem Stróżem | `WarriorService.lastStandFilter`, `ResourceService.FilterPriority.lastStand`; sygnał `WarriorService.LastStand` na dodatki węzłów |

## Pojedynek (`duel`, Czempion, poz. 26)

`Data/Skills/Warrior.luau`: `path = "champion"`, `unlock = 26`, typ `debuff`, zasięg 15, koszt 25, odnowienie 30 s.
Efekty na celu: `challenged` (6 s, wartość `duel` 15 → 20%) i `taunt` (potwór nie zmienia celu). Obaj zadają sobie
+duel%, inni wrogowie zadają Wojownikowi −`others` (20 → 25)%, gracz poza kręgiem `circle` (12 st.) jest spowolniony o
`slow` 30% (kontrola na graczu ×0,5). Przełomy: 5A krąg +4 (16 st.), 5B +2 s, 10A inni −10 pkt proc., 10B premia +5 pkt
proc. Ruch `SkillMotions.duel`, efekt `SkillVfx.duel` (`sgwDuel*` w `Vfx/SgWarrior`, czerwień FURY/EMBER, bez kropel),
dźwięk `Sfx.duel`, ikony w `docs/wyglad/BRAKI-GRAFIK.md` A8.

## Czempion: haki węzłów (gałąź `drzewka/woj-haki-champion`, 2026-12-16)

Stałe `WarriorRules.champion`, czyste zasady `Logic/WarriorHooks` (sekcja „Czempion”), serwer `WarriorService` (sekcja
„Czempion”), testy `tests/warrior_champion.spec.luau`. Wyzwanego śledzi każdy hak z `champion.trackHooks` (nie tylko Oko w Oko).

| Hak | Co robi w kodzie | Gdzie |
|---|---|---|
| `challengedCritCharge` | krytyk w Wyzwanego: `SkillService.ReduceCooldown("charge", hak)` | `championCrit` (`CombatService.Crit`) |
| `challengedArmorShred` | krytyk w Wyzwanego (potwór): stos `armorBreak` (klucz `warrior_weakSpot`, 8 s, do 5), **dodawany** do łamania pancerza umiejętności pod limitem `enemyArmor` 50; na graczach nic (S63: umiejętności nie łamią pancerza graczy) | `championCrit`, `CombatService.DealDamage` (gałąź potworów) |
| `bossRamp` | co 10 s walki z tym samym bossem / Elitą +hak %, do 5 %; 10 s bez trafienia = nowa walka | `championOffense`, `championHit` |
| `dodgeZoneStrike` | czerwona strefa celowała w gracza i nie trafiła: `nextShot` +hak % na 8 s | `championZone` (`TelegraphResolved`) |
| `zoneHitDamage` | czerwona strefa trafiła: +hak % obrażeń na 4 s | `championZone`, `championOffense` |
| `finisherReset` | Egzekucja / Wyrok trafia cel poniżej progu kończącego (`finisher.hp` z węzłem Ostatnie Cięcie, bez niego 30 %): odnowienie od razu, raz na hak s | `championShot` (próg przed ciosem), `championHit` |
| `bossCcReduce` | Wyzwany boss / Elita II: ogłuszenia krótsze o hak % i brak odrzutu | `championCc`, `Push.RegisterSteady` |
| `titanRamp` / `titanCap` / `titanInterval` / `titanGrace` | +4 % co (5 − Szybki Rozpęd) s ciągłej walki z Wyzwanym, pułap 40 + Wyższy Pułap; przerwa = 3 s (+ Rytm Pojedynku) bez trafienia albo inny Wyzwany | `championOffense`, `championHit` |
| `offTargetPenalty` | każdy cel poza Wyzwanym ×(1 − hak %); cios umiejętności jednego celu, który właśnie wyzywa, się nie liczy | `championShot` |
| `areaNoFury` | trafienia obszarówek (`Traits.isAreaSkill`) nie dają Furii | `CombatService.DealDamage` |
| `titanCrit` | pełne narastanie: Egzekucja / Wyrok `forceCrit` | `championShot` |
| `ccReflect` | (tarcza) kontrola od gracza (ogłuszenie, unieruchomienie, zamrożenie) nie wchodzi, idzie na rzucającego, raz na hak s | `championCc` (`StatusEffectService.RegisterCcFilter`) |
| `chargeAway` | Szarża na cel bliżej niż 5 st.: cios i odskok 10 st. od celu; po każdej Szarży hak s odporności na kontrolę i odrzut | `Skills/Types/Movement.charge`, `SkillService.Casted` |
| `ccReduce` | kontrola na graczu krótsza o hak %, razem z zasadą PvP ×0,5 najwyżej −60 % | `championCc`, `WarriorHooks.ccDuration` |
| `challengedHealCut` | trafiony Wyzwany gracz: `torment` z `healCut` = hak (najwyżej 40, liczy się najsilniejsze cięcie) na 3 s | `championHit` |
| `counterStun` | kontratak (`DealOptions.counter`) ogłusza na hak s, raz na 8 s | `championHit`, `CombatService` `tryCounter` |
| `ccHeal` | każde ogłuszenie (`StatusEffectService.Stunned`) / przerwanie gracza leczy hak % maks. HP (na graczu ×`Combat.pvp.heal` 0,7), najwyżej raz na 1 s | `ccHealFrom` |
| `soloArenaTwo` / `soloArenaRelief` | Prawo Areny przy 2 wrogach: premie ×hak; kara tłumu −hak pkt proc. (Kapłan bez tych haków: bez zmian) | `WarriorHooks.soloArena` (argumenty opcjonalne) |
| `lastWordImmune` | po ratunku „1 HP” (`WarriorService.LastStand`) hak s odporności na kontrolę i odrzut | `immuneFor` |

Model (`tests/SkillModel`): liczone `bossRamp`, `titanRamp`, `titanCap`, `titanInterval`, `offTargetPenalty`,
`areaNoFury`, `titanCrit` (Wyzwany = cel `alive(state)[1]`); reszta w `HOOKS_NONE` z powodem.

## Uwagi dla danych i silnika

- Węzły wymagające broni: `node.weapon` jak dziś (Parowanie samo sprawdza broń; węzeł może być „dowolna”).
- `challenged` działa dopiero z węzłem (hak > 0); sam Pojedynek daje swoje premie bez węzła.
- Rozbieżność z PROJEKT.md: Wylew jest tu progiem stosów (zlecenie), nie „zużyciem Furii”; Odsłonięcie to podatność po
  finiszerze (zlecenie), nie „następna umiejętność +30%”. Prawo Areny liczy też potwory (PROJEKT §5.3).
- Brak w tej wersji: odporność na odrzut z Kamiennej Postawy, dodatki „1 HP” poszczególnych węzłów (Bastion za darmo,
  odporność na kontrolę) — podpięcie przez `WarriorService.LastStand`; ikonka mieczy nad celem (efekt `challenged` ma
  nazwę `effect.challenged`, ikona w A8).
- `tests/SkillModel` liczy przełomy Pojedynku na buildzie Strażnika (`R4_PATH_BUILDS.champion`), dopóki Czempion nie ma
  własnego buildu wzorcowego.
