# Ruiny Smoczej Świątyni v01 – wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Co to jest
- Lodowe Szczyty (lvl 80–90), punkt z PLAN.md §9. Pradawne smocze sanktuarium (własna architektura, bez
  symboli religijnych, bez krwi): schody (12 stopni) strzeżone przez dwa zwinięte kamienne smoki na cokołach
  (prawy bez głowy – głowa leży na wpół zasypana przed cokołem), kolumnada z filarów jak ułożone kręgi
  kręgosłupa (2 złamane, przewrócone bębny i złamane nadproże na posadzce), wielka sala ze sklepieniem z żeber
  jak klatka piersiowa smoka (lewa strona i przód kalenicy zawalone, kręgi i odłamek żebra na posadzce),
  tylna ściana = pierś smoka z kamienną głową i skrzydłami (lewe złamane), na środku trzystopniowe podwyższenie
  z brązową kołyską szponów i ogromnym pękniętym kryształowym jajem świecącym bursztynem.
- Światło: ciepły bursztyn jaja, run w kręgu, pęknięć w posadzce i dużego sigilu we wnęce kontra 6 palenisk
  z biało-niebieskim ogniem; wymyślony sigil „zwinięty wyrm” (pierścień, kręgosłup, rogi) lekko świeci lodem.

## Model
- `art/zespol/swiat/smocza-swiatynia/v01.glb` (jeszcze NIE w `do_wgrania`, czeka na ocenę).
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py` → GLB + 3 rendery; `--no-render` tylko GLB;
  `--pct 50 --samples 12` podgląd), montaż `python3 montage.py v01` → `v01_montaz.png`.
- Skala 1 j. = 1 stud, Y w górę. (0,0,0) = śnieg przed schodami; posadzka platformy na Y = 9. Wejście od −Z
  Roblox (−Y Blendera), tylna ściana na +Z. Wysokość 68 (rogi głowy), obrys ok. 76 × 82 (platforma 68 × 52
  + schody i dróżka z drogowskazami do −64).
- 18 865 trójkątów (limit 20 000), 20 siatek = 20 materiałów (największa `zebro` ok. 3,8k tri, < 5k).

## Materiały → Roblox (propozycja)
| siatka | kolor | Roblox |
|---|---|---|
| Swiatynia_kamien / _ciemny / _jasny | #857A6E / #5E554C / #AC9F8A | Slate / Slate / Limestone |
| Swiatynia_posadzka | #6F675E | Slate |
| Swiatynia_zebro / _zebro_ciemne (filary, żebra, kalenica) | #D9CDB4 / #9E9078 | Limestone / SmoothPlastic |
| Swiatynia_posag / _posag_ciemny | #828A8A / #5F6362 | Slate |
| Swiatynia_snieg | #E4EAF2 | Snow |
| Swiatynia_lod (sople) | #8ECDE8 | Glass/Ice, Transparency 0.35 |
| Swiatynia_braz (kołyska, obręcze) / _zloto / _zelazo | #4F8A78 / #B48C46 / #2A292B | Metal |
| Swiatynia_plotno (proporce) | #6E2433 | Fabric |
| Swiatynia_ogien_zimny | #9FD4FF | Neon + PointLight (Range 18, Brightness 1.2, 160,210,255) |
| Swiatynia_sigil_lod | #A8E8FF | Neon, Transparency 0.3 (ma tylko „lekko” świecić) |
| Swiatynia_sigil_bursztyn / _pekniecie | #FFC060 / #FFD27A | Neon |
| Swiatynia_jajo_rdzen | #FFA010 | Neon + PointLight w jaju (Range 40, Brightness 2, 255,150,40) |
| Swiatynia_krysztal (skorupa, odłamki) | #C8700E | Glass, Transparency 0.45 |

## Rozgrywka / kolizja
- Chodliwe: dróżka i schody (szer. 22) → posadzka (Y 9) → aleja płyt do podwyższenia (2 stopnie od frontu,
  górny poziom Y 12.2) → jajo (do ok. Y 24). Pod żebrami wolne min. ~20 studów.
- Kolizja: platforma, schody, cokoły, filary, murki, ściana, podwyższenie → Box/Hull albo niewidzialne Party;
  żebra, kalenica, skrzydła, głowa, sople, ogień, sigile, proporce → CanCollide=false (nad głowami).
- Jajo jako cel (boss/zdarzenie): ProximityPrompt przy podwyższeniu; spawny strażników przy posągach i w kolumnadzie.

## Docs (do PROGRESS / DECYZJE)
- 2026-12-17 swiat.smocza-swiatynia v1: ruiny Smoczej Świątyni (Lodowe Szczyty), 18 865 tri, wys. 68;
  kręgi-filary, żebra-sklepienie, posągi zwiniętych smoków, bursztynowe jajo; sigile własne, bez krwi.
