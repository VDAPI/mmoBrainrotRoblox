# Obszar: garderoba i stroje postaci (`postac`)

Wątek (Producent): „Przebuduj garderobę i stroje postaci” · start 2026-12-15 · stan: R05 zintegrowane 2026-12-17 (R01–R05 ocenione: wszystko 100), paczka `postac-R03` wgrana, `postac-R04` i `postac-R05` czekają na wgranie
Plan dla właściciela: https://claude.ai/artifact/CyqNLuEkjyBv9atAgJ9338

## Cel
Gracz chce się przebierać: każdy strój jest rozpoznawalny z kamery (ok. 30–40 studów) po jednym „podpisie”, a z bliska
w garderobie pokazuje bogactwo drobiazgów. Sylwetka smuklejsza niż klocek, ale nie realistyczny człowiek.

## Uwagi właściciela (2026-12-15)
- Obecne stroje „za bardzo kwadratowe, boxy”. Ciało nie ludzkie (na Robloxie wygląda źle), ale chudsze.
- Czarodziej z rundy 0 (ocena ~30): „proste kreski, jednokolorowy, mało oryginalności” = wzór, czego NIE robić.
- „Im więcej szczegółów garderoby, tym lepiej”: bransolety, wisiory, pasy, każdy strój czymś się wyróżnia.
- Ozdoby głowy: ostatnie wersje lepsze, dodawać kolejne.
- Każdy element garderoby osobno na stronie odbioru; zrobić dobrze za pierwszym razem.

## Odniesienia (słownie)
- Stylizowane postaci gier fantasy z ręcznie malowaną teksturą (szwy, hafty, przetarcia malowane w kolorze, cień w
  zagłębieniach), proporcje lekko powiększonej głowy, smukłe ręce i nogi, bez mięśni i palców.
- Ubiór warstwowy z XIV–XV w.: przeszywanica, kaftan, płaszcz, kaptur, pasy z sakwami, zapinki, karwasze.
- Kierunek C wzorca stylu (`docs/zespol/styl/WZORZEC.md`): chłodny zmierzch, ciepłe akcenty metalu i światła.

## Biblia stylu stroju
- Paleta stroju: 3 kolory + akcent metalu (mosiądz #B08A4A / stal #8C9298 / srebro #C9CED6). Kolory przygaszone,
  chłodne tło (#2F4652, #1E2A44, #3B2A1F, #5F5242, #CFC7B6), jeden ciepły akcent (#A2442F, #FFB35C).
- Tekstura malowana 1024 px na strój (atlas): kolor bazowy + ciemniejsze zagłębienia (bake AO), jaśniejsze krawędzie,
  szwy, hafty, przetarcia. Zero gołego jednolitego koloru na dużej powierzchni.
- Standard detalu (krytyk odrzuca bez tego): sylwetka wychodzi poza obrys ciała 1+ elementem; min. 3 warstwy;
  3–5 materiałów; min. 5 akcesoriów; nic nie przebija w chodzie.

## Ciało (karta `postac.cialo`)
- Wariant A: klocek R15 z suwakami smukłości na stałe. B (polecany): własne R15 „stylizowane smukłe”: barki ok. 1,65
  (klocek 2,0), talia węższa, kończyny zaokrąglone i lekko zwężone, dłonie mniejsze, nogi +8%. C: heroiczne (trójkąt).
- Głowa zostaje (zestaw twarzy i fryzur), hitboxy R15 zostają. W grze: podmiana części `Humanoid:ReplaceBodyPartR15`.

## Budżety (dyrektor-tech)
| Rzecz / typ | Trójkąty | Tekstury | Uwagi |
|---|---|---|---|
| Ciało (15 części) | ≤ 3000 | brak (kolor skóry) | klatki R15 do strojów warstwowych |
| Strój (wszystkie warstwy + sztywne) | ≤ 12000 | 1 atlas 1024 (+ normal opcjonalnie) | warstwa ≤ 4000 (limit Roblox) |
| Ozdoba głowy | ≤ 1500 | wspólny atlas | |

## Rzeczy
| Id | Rola | Pliki / gałąź | Wersja | Krytyk | Stan |
|---|---|---|---|---|---|
| `postac.cialo` (B smukłe) | modelarz-postaci | `tools/postac/cialo_b.py`, `plansza_cialo.py`; `zespol/postac/cialo_b-v3` | v3 | 3.8 (plansza czytelna) | **zaakceptowane 100** (R01); zintegrowane 2026-12-16 (`roblox_b.py`, `Util/BodyB`), paczka `postac-R02` czeka na wgranie |
| `postac.straznik_bramy` | modelarz-postaci | `tools/postac/stroje/straznik_bramy*.py`; `zespol/postac/straznik_bramy-v3` | v3 | 4.0 | **zaakceptowane 100** (R01); zintegrowane na B v3 2026-12-16 (`outfit_b_straznik_bramy`) |
| `postac.astrolog` | modelarz-postaci | `tools/postac/stroje/astrolog*.py`; `zespol/postac/astrolog-v4` | v4 | 4.0 | **zaakceptowane 100** (R01); zintegrowane na B v3 2026-12-16 (`outfit_b_astrolog`) |
| `postac.kaplan_switu` | modelarz-postaci | `tools/postac/stroje/kaplan_switu*.py`; `zespol/postac/kaplan_switu-v4` | v4 | 3.8 | **zaakceptowane 100** (R02); zintegrowane 2026-12-16 (`outfit_b_kaplan_switu`) |
| `postac.straznik_lasu` | modelarz-postaci | `tools/postac/stroje/straznik_lasu*.py`; `zespol/postac/straznik_lasu-v3` | v3 | – | **zaakceptowane 100** (R02); zintegrowane 2026-12-16 (`outfit_b_straznik_lasu`) |
| `postac.rycerz_zmierzchu` | modelarz-postaci | `tools/postac/stroje/rycerz_zmierzchu*.py`; `zespol/postac/rycerz_zmierzchu-v5` | v5 | 4.0 (v2 4.0, v3 3.8, v4 3.6) | **zaakceptowane 100** (R03); zintegrowane 2026-12-16, paczka `postac-R03` wgrana |
| `postac.mag_szronu` | modelarz-postaci | `tools/postac/stroje/mag_szronu*.py`; `zespol/postac/mag_szronu-v4` | v4 | 4.4 (v3 4.2) | **zaakceptowane 100** (R03); zintegrowane 2026-12-16, paczka `postac-R03` wgrana |
| `postac.zakon_lampy` | modelarz-postaci | `tools/postac/stroje/zakon_lampy*.py`; `zespol/postac/zakon_lampy-v5` | v5 | 4.0 (v3 4.2, v4 3.8) | **zaakceptowane 100** (R03); zintegrowane 2026-12-16, paczka `postac-R03` wgrana; latarnia na drzewcu nad barkiem zamiast przy pasie |
| `postac.lowca_nocy` | modelarz-postaci | `tools/postac/stroje/lowca_nocy*.py`; `zespol/postac/lowca_nocy-v3` | v3 | 4.2 (v2 3.8) | **zaakceptowane 100** (R03); zintegrowane 2026-12-16, paczka `postac-R03` wgrana; chusta = sztywna ozdoba twarzy z kośćmi końców |
| `postac.najemnik_polnocy` | modelarz-postaci | `tools/postac/stroje/najemnik_polnocy*.py`; `zespol/postac/najemnik_polnocy-v6` | v6 | 4.2 (v2–v5 3.8–4.0) | **zaakceptowane 100** (R04); zintegrowane 2026-12-16, paczka `postac-R04` czeka na wgranie; uszy łba wilka blisko głowy (fryzury) |
| `postac.popielny_arcymag` | modelarz-postaci | `tools/postac/stroje/popielny_arcymag*.py`; `zespol/postac/popielny_arcymag-v4` | v4 | 4.0 (v2, v3 3.6) | **zaakceptowane 100** (R04); zintegrowane 2026-12-16, paczka `postac-R04` czeka na wgranie; maska = sztywna ozdoba twarzy, 2 Neony, bez PointLight |
| `postac.wyrocznia` | modelarz-postaci | `tools/postac/stroje/wyrocznia*.py`; `zespol/postac/wyrocznia-v4` | v4 | 4.0 (v2, v3 3.8) | **zaakceptowane 100** (R04); zintegrowane 2026-12-16, paczka `postac-R04` czeka na wgranie; welony na łańcuchu kości Cape→Cape2→Cape3, czepiec chowa włosy |
| `postac.wydmowy_biegacz` | modelarz-postaci | `tools/postac/stroje/wydmowy_biegacz*.py`; `zespol/postac/wydmowy_biegacz-v3` | v3 | 4.0 | **zaakceptowane 100** (R04); zintegrowane 2026-12-16, paczka `postac-R04` czeka na wgranie; zawój chowa włosy, koniec na kości TurbanTailL |
| `postac.zelazny_lord` | modelarz-postaci | `tools/postac/stroje/zelazny_lord*.py`; `zespol/postac/zelazny_lord-v1` (v3) | v3 | 4.0 | **zaakceptowane 100** (R05); zintegrowane 2026-12-17 (`outfit_b_zelazny_lord`, 1500), paczka `postac-R05` czeka na wgranie; hełm sztywny, chowa włosy (bez osobnego zdejmowania) |
| `postac.uczen_akademii` | modelarz-postaci | `tools/postac/stroje/uczen_akademii*.py`; `zespol/postac/uczen_akademii-v1` (v2) | v2 | 4.0 | **zaakceptowane 100** (R05); zintegrowane 2026-12-17 (`outfit_b_uczen_akademii`, 400), paczka `postac-R05` czeka na wgranie; pióro i torba ze zwojami sztywne |
| `postac.tropiciel` | modelarz-postaci | `tools/postac/stroje/tropiciel*.py`; `zespol/postac/tropiciel-v3` | v3 | 4.2 (v2 3.8) | **zaakceptowane 100** (R05); zintegrowane 2026-12-17 (`outfit_b_tropiciel`, 400), paczka `postac-R05` czeka na wgranie; kołczan sztywny |
| `postac.pielgrzym` | modelarz-postaci | `tools/postac/stroje/pielgrzym*.py`; `zespol/postac/pielgrzym-v7` | v7 | 4.0 (v2–v6 3.6–3.8) | **zaakceptowane 100** (R05); zintegrowane 2026-12-17 (`outfit_b_pielgrzym`, 400), paczka `postac-R05` czeka na wgranie; ogon kaptura kołysany (HoodTail+HoodTailEnd jako jedna część), kij sztywny |
| `postac.pet_wilk` (2 wilki) | modelarz-postaci | `tools/pets/spec_wolf.py`; `zespol/postac/pet_wilk-v1` | v4 | 4.0–4.2 | **zaakceptowane 100** (R06); zintegrowane 2026-12-23, paczka `R09-zwierzaki` czeka na import |
| `postac.pet_szczenie` (2 szczenięta) | modelarz-postaci | `tools/pets/spec_pup.py`; `zespol/postac/pet_szczenie-v1` | v4 | 4.0–4.2 | **zaakceptowane 100** (R09); zintegrowane 2026-12-23, paczka `R09-zwierzaki` czeka na import |
| `postac.pet_nocna_sowa` | modelarz-postaci | `tools/pets/spec_nightowl.py`; `zespol/postac/pet_nocna_sowa-v1` | v3 | 4.0–4.2 | **zaakceptowane 100** (R09); zintegrowane 2026-12-23, paczka `R09-zwierzaki` czeka na import |
| `postac.pet_smok` | modelarz-postaci | `tools/pets/spec_dragon.py`; `zespol/postac/pet_smok-v1` | v3 | przeszła | zintegrowane 2026-12-24 (`pet_dragon`, model `pet_drake`), paczka `garderoba/do_importu/R15-zwierzaki` czeka na import; ikona `v3_ikona.png` czeka na następny arkusz sklepu |
| `postac.pet_duszek` | modelarz-postaci | `tools/pets/spec_wisp.py`; `zespol/postac/pet_duszek-v1` | v4 | przeszła | zintegrowane 2026-12-24 (`pet_wisp`, model `pet_wraith`), paczka `garderoba/do_importu/R17-zbroje-duszek` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.kon_zbroja` | modelarz-postaci | `tools/mountgear/kon_*.py`, `lux*.py`; `zespol/postac/kon_zbroja-v1` | v11 | przeszła | zintegrowane 2026-12-24 (`mountskin_dragonslayer`), paczka `garderoba/do_importu/R17-zbroje-duszek` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.lew_pustynny` | modelarz-postaci | `tools/mountgear/lew_*.py`; `zespol/postac/lew_pustynny-v1` | v4 | przeszła | zintegrowane 2026-12-24 (`mountskin_lion_desert`, 500), paczka `garderoba/do_importu/R17-zbroje-duszek` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.gryf_czaprak` | modelarz-postaci | `tools/mountgear/gryf_*.py`; `zespol/postac/gryf_czaprak-v1` | v4 | przeszła | zintegrowane 2026-12-24 (`mountskin_griffin_gold`), paczka `garderoba/do_importu/R18-gryf-kupiec` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.kon_podroz` | modelarz-postaci | `tools/mountgear/kon_kupiec.py`; `zespol/postac/kon_podroz-v1` | v3 | przeszła | zintegrowane 2026-12-24 (`mountskin_dapple`), paczka `garderoba/do_importu/R18-gryf-kupiec` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.konie_laki` | modelarz-postaci | `tools/mountgear/kon_laki.py`; `zespol/postac/konie_laki-v1` | v2 | przeszła | zintegrowane 2026-12-25 (`mountskin_meadow`, nagroda z zadania), paczka `garderoba/do_importu/R19-laki-slonce-niebo` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.lew_slonce` | modelarz-postaci | `tools/mountgear/lew_slonce.py`; `zespol/postac/lew_slonce-v1` | v3 | przeszła | zintegrowane 2026-12-25 (`mountskin_lion_sun`, 900), paczka `garderoba/do_importu/R19-laki-slonce-niebo` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.gryf_niebo` | modelarz-postaci | `tools/mountgear/gryf_niebo.py`; `zespol/postac/gryf_niebo-v1` | v2 | przeszła | zintegrowane 2026-12-25 (`mountskin_griffin_sky`, 800), paczka `garderoba/do_importu/R19-laki-slonce-niebo` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.lew_wojna` | modelarz-postaci | `tools/mountgear/lew_wojna.py`; `zespol/postac/lew_wojna-v1` | v2 | przeszła | zintegrowane 2026-12-25 (`mountskin_lion_war`, 700), paczka `garderoba/do_importu/R20-lew-gryf-warg` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.gryf_dziki` | modelarz-postaci | `tools/mountgear/gryf_dziki.py`; `zespol/postac/gryf_dziki-v1` | v2 | przeszła | zintegrowane 2026-12-25 (`mountskin_griffin_wild`, 600), paczka `garderoba/do_importu/R20-lew-gryf-warg` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.warg_kosc` | modelarz-postaci | `tools/mountgear/warg_*.py`; `zespol/postac/warg_kosc-v1` | v2 | przeszła | zintegrowane 2026-12-25 (`mountskin_warg_bone`, 700), paczka `garderoba/do_importu/R20-lew-gryf-warg` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.warg_raider` | modelarz-postaci | `tools/mountgear/warg_najezdzca.py`; `zespol/postac/warg_raider-v1` | v3 | przeszła | zintegrowane 2026-12-25 (`mountskin_warg_raider`, 600), paczka `garderoba/do_importu/R21-wargi` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.warg_frost` | modelarz-postaci | `tools/mountgear/warg_mroz.py`; `zespol/postac/warg_frost-v1` | v4 | przeszła | zintegrowane 2026-12-25 (`mountskin_warg_frost`, 800), paczka `garderoba/do_importu/R21-wargi` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.warg_shadow` | modelarz-postaci | `tools/mountgear/warg_cien.py`; `zespol/postac/warg_shadow-v1` | v3 | przeszła | zintegrowane 2026-12-25 (`mountskin_warg_shadow`, 900), paczka `garderoba/do_importu/R21-wargi` czeka na import; ikona w `ui_shop_12.png` (jeszcze nie wgrywać) |
| `postac.kon_gladiator` | modelarz-postaci | `tools/mountgear/kon_gladiator.py`; `zespol/postac/kon_gladiator-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`mountskin_gladiator`), paczka `garderoba/do_importu/R23-zbroje-zwierzaki` czeka na import; ikona w osobnym kroku |
| `postac.kon_latarnia` | modelarz-postaci | `tools/mountgear/kon_latarnia.py`; `zespol/postac/kon_latarnia-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`mountskin_lantern`; na koniu od 2026-12-26), paczka `garderoba/do_importu/R23-zbroje-zwierzaki` czeka na import; ikona w osobnym kroku |
| `postac.pet_lis` | modelarz-postaci | `tools/pets/spec_fox.py`; `zespol/postac/pet_lis-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`pet_fox`), paczka `garderoba/do_importu/R23-zbroje-zwierzaki` czeka na import; ikona w osobnym kroku |
| `postac.pet_kot` | modelarz-postaci | `tools/pets/spec_cat.py`; `zespol/postac/pet_kot-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`pet_cat`), paczka `garderoba/do_importu/R23-zbroje-zwierzaki` czeka na import; ikona w osobnym kroku |
| `postac.smok_burza` | modelarz-postaci | `tools/mountgear/smok_burza.py`; `zespol/postac/smok_burza-v1` | v2 | przeszła | zintegrowane 2026-12-26 (`mountskin_drake_storm`), paczka `garderoba/do_importu/R24-smok-wiosna-ogar-sowa` czeka na import; ikona w osobnym kroku |
| `postac.jelen_wiosna` | modelarz-postaci | `tools/mountgear/jelen_wiosna.py`; `zespol/postac/jelen_wiosna-v1` | v2 | przeszła | zintegrowane 2026-12-26 (`mountskin_spring`), paczka `garderoba/do_importu/R24-smok-wiosna-ogar-sowa` czeka na import; ikona w osobnym kroku |
| `postac.pet_ogar` | modelarz-postaci | `tools/pets/spec_hound.py`; `zespol/postac/pet_ogar-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`pet_hound`), paczka `garderoba/do_importu/R24-smok-wiosna-ogar-sowa` czeka na import; ikona w osobnym kroku |
| `postac.pet_sowa` | modelarz-postaci | `tools/pets/spec_owl.py`; `zespol/postac/pet_sowa-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`pet_owl`), paczka `garderoba/do_importu/R24-smok-wiosna-ogar-sowa` czeka na import; ikona w osobnym kroku |
| `postac.smok_szron` | modelarz-postaci | `tools/mountgear/smok_szron.py`; `zespol/postac/smok_szron-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`mountskin_s1_frost`), paczka `garderoba/do_importu/R25-smoki-calun-lis-zaba` czeka na import; ikona w osobnym kroku |
| `postac.smok_jezdziec` | modelarz-postaci | `tools/mountgear/smok_jezdziec.py`; `zespol/postac/smok_jezdziec-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`mountskin_drake_rider`), paczka `garderoba/do_importu/R25-smoki-calun-lis-zaba` czeka na import; ikona w osobnym kroku |
| `postac.jelen_calun` | modelarz-postaci | `tools/mountgear/jelen_calun.py`; `zespol/postac/jelen_calun-v1` | v3 | przeszła | zintegrowane 2026-12-26 (`mountskin_shade`), paczka `garderoba/do_importu/R25-smoki-calun-lis-zaba` czeka na import; ikona w osobnym kroku |
| `postac.smok_obsydian` | modelarz-postaci | `tools/mountgear/smok_obsydian.py`; `zespol/postac/smok_obsydian-v1` | v7 | przeszła | zintegrowane 2026-12-26 (`mountskin_drake_obsidian`), paczka `garderoba/do_importu/R25-smoki-calun-lis-zaba` czeka na import; mapa świecenia czeka na zgodę; ikona w osobnym kroku |
| `postac.pet_sniezny_lis` | modelarz-postaci | `tools/pets/spec_snowfox.py`; `zespol/postac/pet_sniezny_lis-v1` | v4 | przeszła | zintegrowane 2026-12-26 (`pet_s1_snowfox`), paczka `garderoba/do_importu/R25-smoki-calun-lis-zaba` czeka na import; ikona w osobnym kroku |
| `postac.pet_zabka` | modelarz-postaci | `tools/pets/spec_frog.py`; `zespol/postac/pet_zabka-v1` | v4 | przeszła | zintegrowane 2026-12-26 (`pet_frog`), paczka `garderoba/do_importu/R25-smoki-calun-lis-zaba` czeka na import; ikona w osobnym kroku |
| `postac.slady_ladowanie` | vfx-artysta | `src/client/Vfx/TextureLoad.luau`; `zespol/postac/slady_ladowanie-v1` | v1 | – | zintegrowane 2026-12-24 (tekstury efektów po załadowaniu, spokojniejsza Zorza); nieobejrzane w Play |
| `postac.mieszczanin` | modelarz-postaci | `tools/postac/stroje/mieszczanin.py`; `zespol/postac/mieszczanin-v1` (v3) | v3 | – | **zaakceptowane 100** (R06); zintegrowane 2026-12-23 (`outfit_b_mieszczanin`, 1300, każda klasa), paczka `garderoba/do_importu/R06-stroje` czeka na wgranie |
| `postac.szlachcic` | modelarz-postaci | `tools/postac/stroje/szlachcic.py`; `zespol/postac/szlachcic-v1` (v3) | v3 | – | **zaakceptowane 100** (R06); zintegrowane 2026-12-23 (`outfit_b_szlachcic`, 1500, każda klasa), paczka `garderoba/do_importu/R06-stroje` czeka na wgranie |
| `postac.wedrowiec` | modelarz-postaci | `tools/postac/stroje/wedrowiec.py`; `zespol/postac/wedrowiec-v1` (v4) | v4 | – | **zaakceptowane 100** (R06); zintegrowane 2026-12-23 (`outfit_b_wedrowiec`, 1400, każda klasa), paczka `garderoba/do_importu/R06-stroje` czeka na wgranie |
| `postac.zimowe_swieto` | modelarz-postaci | `tools/postac/stroje/zimowe_swieto.py`; `zespol/postac/zimowe_swieto-v1` (v5) | v5 | – | **zaakceptowane 100** (R06); zintegrowane 2026-12-23 (`outfit_b_zimowe_swieto`, 1600, każda klasa), paczka `garderoba/do_importu/R06-stroje` czeka na wgranie |
| `postac.baza_wojownik` | modelarz-postaci | `tools/postac/stroje/baza_wojownik*.py`; `zespol/postac/baza_wojownik-v1` (v5) | v5 | – | **zaakceptowane 100** (R10, v4; v5 = szlif przy integracji); zintegrowane 2026-12-23 jako darmowy strój klasy (`Data/ClassLooks` `bodyB`), paczka `garderoba/do_importu/R10-stroje-klas` czeka na wgranie |
| `postac.baza_mag` | modelarz-postaci | `tools/postac/stroje/baza_mag*.py`; `zespol/postac/baza_mag-v1` (v5) | v5 | – | **zaakceptowane 100** (R10, v4; v5 = szlif przy integracji); zintegrowane 2026-12-23 jako darmowy strój klasy (`Data/ClassLooks` `bodyB`), paczka `garderoba/do_importu/R10-stroje-klas` czeka na wgranie |
| `postac.baza_kaplan` | modelarz-postaci | `tools/postac/stroje/baza_kaplan*.py`; `zespol/postac/baza_kaplan-v1` (v5) | v5 | – | **zaakceptowane 100** (R10, v4; v5 = szlif przy integracji); zintegrowane 2026-12-23 jako darmowy strój klasy (`Data/ClassLooks` `bodyB`), paczka `garderoba/do_importu/R10-stroje-klas` czeka na wgranie |
| `postac.baza_lowca` | modelarz-postaci | `tools/postac/stroje/baza_lowca*.py`; `zespol/postac/baza_lowca-v1` (v3) | v3 | – | **zaakceptowane 100** (R10, v3); zintegrowane 2026-12-23 jako darmowy strój klasy (`Data/ClassLooks` `bodyB`), paczka `garderoba/do_importu/R10-stroje-klas` czeka na wgranie |
| `postac.pan_choragwi` | modelarz-postaci | `tools/postac/stroje/pan_choragwi.py`; `zespol/postac/pan_choragwi-v1` (v3) | v3 | – | **zaakceptowane 100** (R11, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_warrior_bannerlord`, 600), paczka `garderoba/do_importu/R11-stroje` czeka na wgranie |
| `postac.pogromca` | modelarz-postaci | `tools/postac/stroje/pogromca*.py`; `zespol/postac/pogromca-v1` (v3) | v3 | – | **zaakceptowane 100** (R11, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_cleric_inquisitor`, 600), paczka `garderoba/do_importu/R11-stroje` czeka na wgranie |
| `postac.straz_switu` | modelarz-postaci | `tools/postac/stroje/straz_switu*.py`; `zespol/postac/straz_switu-v1` (v4) | v4 | – | **zaakceptowane 100** (R11, v3; v4 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_cleric_dawnguard`, 600), paczka `garderoba/do_importu/R11-stroje` czeka na wgranie |
| `postac.wilcza_skora` | modelarz-postaci | `tools/postac/stroje/wilcza_skora.py`; `zespol/postac/wilcza_skora-v1` (v4) | v4 | – | **zaakceptowane 100** (R11, v3; v4 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_hunter_wolfpelt`, 500), paczka `garderoba/do_importu/R12-stroje` czeka na wgranie |
| `postac.czarnoksieznik` | modelarz-postaci | `tools/postac/stroje/czarnoksieznik*.py`; `zespol/postac/czarnoksieznik-v1` (v3) | v3 | – | **zaakceptowane 100** (R12, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_mage_warlock`, 600), paczka `garderoba/do_importu/R12-stroje` czeka na wgranie |
| `postac.gwiezdny_mag` | modelarz-postaci | `tools/postac/stroje/gwiezdny_mag*.py`; `zespol/postac/gwiezdny_mag-v1` (v3) | v3 | – | **zaakceptowane 100** (R12, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_lc_wizard_star`, 600), paczka `garderoba/do_importu/R12-stroje` czeka na wgranie |
| `postac.druid_jesieni` | modelarz-postaci | `tools/postac/stroje/druid_jesieni*.py`; `zespol/postac/druid_jesieni-v1` (v3) | v3 | – | **zaakceptowane 100** (R13, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_mage_autumn`, 500), paczka `garderoba/do_importu/R13-stroje` czeka na wgranie |
| `postac.cien` | modelarz-postaci | `tools/postac/stroje/cien*.py`; `zespol/postac/cien-v1` (v3) | v3 | – | **zaakceptowane 100** (R13, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_lc_shade_night`, 500), paczka `garderoba/do_importu/R13-stroje` czeka na wgranie |
| `postac.hrabia` | modelarz-postaci | `tools/postac/stroje/hrabia*.py`; `zespol/postac/hrabia-v1` (v3) | v3 | – | **zaakceptowane 100** (R13, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_lc_tailcoat_count`, 500), paczka `garderoba/do_importu/R13-stroje` czeka na wgranie |
| `postac.wladca_nocy` | modelarz-postaci | `tools/postac/stroje/wladca_nocy*.py`; `zespol/postac/wladca_nocy-v1` (v3) | v3 | – | **zaakceptowane 100** (R14, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_lc_nightlord_black`, 600), paczka `garderoba/do_importu/R14-stroje` czeka na wgranie |
| `postac.wedrowiec_zmierzchu` | modelarz-postaci | `tools/postac/stroje/wedrowiec_zmierzchu*.py`; `zespol/postac/wedrowiec_zmierzchu-v1` (v3) | v3 | – | **zaakceptowane 100** (R14, v2; v3 = szlif przy integracji); zintegrowane 2026-12-23 (`outfit_lc_wanderer_indigo`, 500), paczka `garderoba/do_importu/R14-stroje` czeka na wgranie |
| `postac.gwiezdna_suknia` | modelarz-postaci | `tools/postac/stroje/gwiezdna_suknia*.py`; `zespol/postac/gwiezdna_suknia-v1` (v7) | v7 | przeszła | **zaakceptowane** (właściciel); zintegrowane 2026-12-24 (`outfit_lc_rose_starry`, 600), paczka `garderoba/do_importu/R15-stroje` czeka na wgranie |
| `postac.zelazna_pani` | modelarz-postaci | `tools/postac/stroje/zelazna_pani*.py`; `zespol/postac/zelazna_pani-v1` (v3) | v3 | przeszła | zintegrowane 2026-12-26 (`outfit_b_zelazna_pani`, 1800, Wojownik, para Żelaznego Lorda; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.tarczowniczka` | modelarz-postaci | `tools/postac/stroje/tarczowniczka*.py`; `zespol/postac/tarczowniczka-v1` (v4) | v4 | przeszła | zintegrowane 2026-12-26 (`outfit_b_tarczowniczka`, 1500, Wojownik, para Najemnika Północy; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.wiedzma_ksiezyca` | modelarz-postaci | `tools/postac/stroje/wiedzma_ksiezyca*.py`; `zespol/postac/wiedzma_ksiezyca-v1` (v4) | v4 | przeszła | zintegrowane 2026-12-26 (`outfit_b_wiedzma_ksiezyca`, 1500, Mag; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.strazniczka_plomienia` | modelarz-postaci | `tools/postac/stroje/strazniczka_plomienia*.py`; `zespol/postac/strazniczka_plomienia-v1` (v4) | v4 | przeszła | zintegrowane 2026-12-26 (`outfit_b_strazniczka_plomienia`, 1600, Kapłan; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.lowczyni_jelenia` | modelarz-postaci | `tools/postac/stroje/lowczyni_jelenia*.py`; `zespol/postac/lowczyni_jelenia-v1` (v3) | v3 | przeszła | zintegrowane 2026-12-26 (`outfit_b_lowczyni_jelenia`, 1500, Łowca; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.mieszczka` | modelarz-postaci | `tools/postac/stroje/mieszczka*.py`; `zespol/postac/mieszczka-v1` (v3) | v3 | przeszła | zintegrowane 2026-12-26 (`outfit_b_mieszczka`, 1300, każda klasa, para Mieszczanina; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.dama_dworu` | modelarz-postaci | `tools/postac/stroje/dama_dworu*.py`; `zespol/postac/dama_dworu-v1` (v3) | v3 | przeszła | zintegrowane 2026-12-26 (`outfit_b_dama_dworu`, 1500, każda klasa, para Szlachcica; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.pani_nocy` | modelarz-postaci | `tools/postac/stroje/pani_nocy*.py`; `zespol/postac/pani_nocy-v1` (v3) | v3 | przeszła | zintegrowane 2026-12-26 (`outfit_b_pani_nocy`, 600, każda klasa, para Władcy Nocy; tylko dla kobiet), paczka `garderoba/do_importu/K02-kobiece-stroje` czeka na wgranie |
| `postac.bron_podpis` (6 efektów broni) | vfx-artysta | `tools/postac/bron/*`, `Data/WeaponFx`, `Logic/WeaponFxMotion`, `Util/WeaponFxLook`; `zespol/postac/bron_podpis-v1` (v4) | v4 | dopuszczone | Grot i Lodowe Ostrze **zaakceptowane 100** (R14), Święta, Gladiator, Zamarznięta i Lodowcowe po krytyku; zintegrowane 2026-12-24, paczka `garderoba/do_importu/efekty-broni` czeka na wgranie (do tego czasu stary wygląd) |

## Uwagi krytyka (R01; właściciel dał 100, więc to tylko opcjonalny szlif przy integracji)
- Ciało B: ręce grubsze o 20–25%, biodro niżej o 0.15 (nogi ~44% wzrostu), wałek mankietu płaski, pierścienie stawów wygładzić.
- Strażnik: futro bez równego rzędu „zębów”, naramiennik z 3 płytek i mniej połysku, rękawy o 1,5 tonu ciemniejsze, luz poł od uda w biegu.
- Astrolog: rękawy dzwon od łokcia, dół szaty z przodu ~2.8, haft na białej tunice, usunąć postrzępioną ciemną warstwę pod tuniką, jaśniejsza mapa nieba + duży znak na plecach, bez wpieczonych mięśni w AO.
- Wszystkie: budżet 12000 jest wybrany prawie do zera; stroje stoją na ciele B v2 (B v3 ma dłuższe łydki) — przed integracją dopasować do zaakceptowanego ciała.

## Uwagi krytyka R02 (do szlifu, jeśli właściciel da < 80)
- Kapłan v4: tarcza aureoli ~20% mniejsza (wystaje czubek głowy), grubsza krawędź; przebicia nóg w biegu; bransoleta lewej dłoni; rękawy mniej tubowe; końce stuły przez barki na plecy; kolizja aureoli z fryzurami/ozdobami głowy.
- Strażnik Lasu v3: kaptur wyżej i szpiczasty (z kamery ledwo widać), wałek przy szyi -40%; liście na plecach w kępach, mech słabszy normal (w mapach Roblox peleryna prawie czarna); zapinka jak poroże 3–4 odnogi; peleryna w biegu 45°→30°, ciemniejsza podeszwa.

## Integracja (2026-12-16)
- Ciało B + Strażnik Bramy, Astrolog, Kapłan Świtu, Strażnik Lasu w kodzie na main (dd8ad051, poprawka 3f620bb8); właściciel zaimportował paczkę 12-16 ~12:05 UTC; operator sprawdził w Studio (zrzuty /mnt/project-files/zespol/postac/studio-R02/).
- Do ponownego importu: 3 warstwy z /mnt/project-files/zespol/postac/do_wgrania/postac-R02-poprawka/ (peleryny + kołczan).
- Otwarte: inne warstwy mają punkty poza klatką (do 0.28), peleryny nie falują w ruchu, brak ikon/podglądów strojów w garderobie (właściciel prosi o ładne podglądy po skończeniu strojów).
- R03 (2026-12-16): Rycerz Zmierzchu, Mag Szronu, Zakon Lampy, Łowca Nocy w kodzie (`outfit_b_<id>`); paczka
  /mnt/project-files/zespol/postac/do_wgrania/postac-R03/ (`LISTA.md`). Latarnie i końce chusty kołyszą się
  (`OutfitsB.swing`), peleryny nadal bez pochylania, chusta nie jest osobnym slotem.
- R04 (2026-12-16): Najemnik Północy, Popielny Arcymag, Wyrocznia, Wydmowy Biegacz w kodzie (`outfit_b_<id>`); paczka
  /mnt/project-files/zespol/postac/do_wgrania/postac-R04/ (`LISTA.md`, import po jednym stroju). Koniec zawoju się
  kołysze, zawój i czepiec chowają włosy, łeb wilka sztywny; welony Wyroczni bez łańcucha kości (jedna płyta).
- R05 (2026-12-17): Żelazny Lord, Uczeń Akademii, Tropiciel, Pielgrzym w kodzie (`outfit_b_<id>`); paczka
  /mnt/project-files/zespol/postac/do_wgrania/postac-R05/ (`LISTA.md`, import po jednym stroju). Poprawki Studio
  (tylko dane): Neon Maga Szronu #4FB6FF 0,11, maska Arcymaga chowa włosy.

## Decyzje właściciela 2026-12-23
- R06–R09 i okno garderoby (R07): wszystko 100, wchodzi do gry.
- Nowe, dopracowane stroje B są rzadsze i droższe (1200–1800 Odłamków, także dotychczasowe po 400).
- Ze starych zostaje 12 wybranych przez producenta, przerobionych na ciało B jako tańsze (400–600): `outfit_warrior_bannerlord`,
  `outfit_cleric_inquisitor`, `outfit_cleric_dawnguard`, `outfit_hunter_wolfpelt`, `outfit_mage_warlock`,
  `outfit_mage_autumn`, `outfit_lc_wizard_star`, `outfit_lc_shade_night`, `outfit_lc_tailcoat_count`,
  `outfit_lc_nightlord_black`, `outfit_lc_wanderer_indigo`, `outfit_lc_rose_starry`. Reszta znika dopiero, gdy te są gotowe.
- Zwierzaki: nowe lepsze niż stare. Zbroje i rzędy wierzchowców: zrobić coś lepszego (karty STARE-R01 bez ocen).
