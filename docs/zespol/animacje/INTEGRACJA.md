# Animacje umiejętności: co zmienić w kodzie przy wdrożeniu
Lista dla osoby, która wstawia ocenione wersje do `src/shared/Data/SkillMotions.luau`. Punkt dotyczy tylko wybranej wersji.

- **warBanner:** gra stawia sztandar w środku postaci. Przesunąć go względem postaci (x w prawo, z minus = przód), tylko dla `banner`:
  v1a (−0,45; −1,2), v1b (1,45; −0,6). `SkillController.luau` ok. l. 260 i `SkillService.luau` ok. l. 1105.
- **Punkt startu pocisku (`SkillVfx.launch`):** iceShard b `"l"`; fortuneDice `"l"`; elementalBurst a koniec broni, b `"l"`; glacialSpike b `"weapon"`; pyroblast a `"l"` (b zostaje `"both"`).
- **falcon (a i b):** ptaka wypuszcza prawa dłoń. W `src/client/Vfx/SgHunter.luau`: `sghFalconLift` `"l"` → `"r"`, `sghFalconPerch` za prawą dłonią
  (tylko dla sokoła, `handFollow` jest wspólne). **combustion a:** `sgmCombustionCast` w `SgMage.luau` z prawej dłoni na lewą.
- **ballLightning:** `castFx` rysuje kulę między dłońmi; a: na głowicy broni, b: przy lewej dłoni.
- **frozenOrb a:** kulę toczy lewa dłoń: w `sgmFrozenOrbCast` (`SgMage.luau`) `k.at("r")` → lewa (b zostaje).
- **holyNova a:** bez `run`, bo to skok (gra tylko z buławą i cepem: pula `hammer`).
- **frozenOrb b:** kula w `castFx` ok. 1,1 studa nad ziemią. **shieldBash b:** `sgwShieldBashBurst` skierować w górę (a: poziomo, jak dziś).
- **evocation:** warianty w kolejności `{staff, move}`, `{staff}`, `{move}`; `loop.to = 1.7` dałoby dwa równe obiegi w 3 s (zmienia fixtures).
- **disengage:** serwer przenosi postać jednym `PivotTo`, salto gra w miejscu lądowania; obejrzeć w Studio.
- **thunderStrike:** grom spada 0,5 s po trafieniu (`delay`), gdy mag już wstaje; obejrzeć w Studio.
- **windstep:** bez `run`, bo to skok; sprawdzić w Studio przejście w bieg.
- **Kierunek cięcia w efekcie slash:** rend a odwrócony, rend b pchnięcie; execute b pchnięcie; vindicate a pchnięcie.
- **judgement:** klucze związane z `fall = 0.13` w `SgCleric`.
- **miracle:** pętla mogłaby trwać 0,40–0,80 s; **glacialSpike:** 0,18–0,80 s i **pyroblast:** 0,20–0,80 s (żywsze skupienie). Wszystkie zmieniają `tests/fixtures/skill_timing.luau`.
- **counterspell:** usunąć odziedziczone warianty `hits=2`. **arcaneTorrent:** kolejność wariantów `{staff, move}`, `{staff}`, `{move}`.
- **bladeWhirl:** poprawić oczekiwania w `tests/skillmotion.spec.luau` i lokalne WAVES. **sgmVortex:** znak obrotu.
- **hailstorm:** trzecia fala w efekcie. **crushingBlow:** ślad na końcu ostrza. **duel b:** wskazanie blisko `advanceOrder`.
- **titansWrath b, stormArrow b, circleOfLight, bladeWhirl:** kończą obrotem `root` 360° (720°); sprawdzić powrót w Studio.
- Nie wybierać razem (podobne pozy): heal a + lightRay a, brutalStrike b + mightyStrike b, fireball a + iceShard b, lightningBolt b + firebolt a,
  rebuke a + brandOfLight a, tempest b + wovenShields a, sanctuary a + holyChains a, warStomp b + warBanner a, advanceOrder b + titansWrath b,
  meteor b + fireball a, windstep a + stormArrow b, meteorStorm b + tempest b, manaShield a + elementalVortex, shieldBash a + shieldSweep a, blizzard b + tempest a, arcaneDischarge b + meteor b.
- Po wstawieniu: pełny `scripts/check.sh`, `tools/wikidump.luau --check`, przegląd w Studio (także rzucanie w biegu, `run = true`).

## Wstawione 2026-12-23 (decyzja właściciela: ruchy bez rundy ocen)
- `src/shared/Data/SkillKeys/<id>.luau`, jeden plik na umiejętność. Wersja b: aimedShot, ballLightning, bloodlust, camouflage, carnage, consecrate, crushingBlow, deadlyBolt, deepFreeze, doubleShot, drawBead, drive, duel, falcon, falconDive, firebolt, fortuneDice, guardianAngel, heal, holyStrike, lastBastion, lightningBolt, manaShield, meteorStorm, miracle, prayer, purify, rebuke, resurrection, sanctuary, shieldSweep, snarefield, stormArmor, thunderStrike, titansWrath, venomSnare, warBanner, weaveRune, windstep. Reszta: wersja a.
- Zrobione w kodzie: sztandar, punkty startu pocisków (pyroblast, fortuneDice, elementalBurst), sokół, combustion, frozenOrb, ballLightning.
- Zostaje na etap efektów: kierunek cięcia rend i vindicate, bladeWhirl (ostrze jest teraz na wprost ciała, efekt liczy je z prawej), `sgmVortex`,
  trzecia fala hailstorm, ślad crushingBlow, judgement. W Studio: powroty z obrotów 360°, disengage, thunderStrike, rzucanie w biegu.
- Powrót do drugiej wersji: skopiować `art/zespol/animacje/<id>/v1a|b.luau` i dodać typy jak w pozostałych plikach.
