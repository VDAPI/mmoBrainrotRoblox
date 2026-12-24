# postac.gryf_czaprak: Złoty Gryf, wpięcie w grę

Wersja: v4. Kosmetyk `mountskin_griffin_gold` („Złoty Gryf”, wierzchowiec `mount_royal`, 1100).
Źródło: `tools/mountgear/gryf_zloty.py --variant v4`; wspólna baza gryfa: `gryf_baza.py`; plansze i pomiary: `gryf_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R16/gryf_zloty/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_griffin_gold` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_griffin_gold.glb`, jeśli właściciel chce go w publicznym repo.
- Ikona: `v4_ikona.png` w miejsce `kosmetyki/mountskin_griffin_gold`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_griffin_gold`: `color` „#9E1B1B” -> „#5E1018”, `color2` „#D4AF37” -> „#C4922F”.
  Potem `npm run data` w `wiki/`.
- Gałąź zawiera scalone `zespol/postac/kon_zbroja-v1` i `zespol/postac/lew_pustynny-v1` (wspólne `lux*.py`, `kon_baza.py`, `lew_baza.py`,
  `lew_board.py`): scalić konia i lwa pierwszych.

## Wersje
- v1a: uzbrojone skrzydła (ostrza na lotkach, okucia na zgięciu). v1b: druga para skrzydeł z blachy na zadzie.
  Wybrany v1a: końce skrzydeł wystają poza każdą pelerynę, wachlarz na zadzie prawie znika pod nią.
- v2: gęste złote pióra na aksamitnym fartuchu, napierśnik z nitami i wgnieceniem, łańcuch z małym rubinem, siodło w rowku między nasadami
  skrzydeł, zakryty granatowy i złoty rząd modelu, obręcze na ogonie, ostrogi na nagolennikach,
  koniec starego paska ubrany w skórę ze złotym okuciem.

- v3: ciemnoczerwony skórzany klin od klapy pod naramiennik i między nasadami skrzydeł (granat: 0% w staniu, najwyżej 0,9% w kłusie i galopie),
  czaprak i klapa przycięte z przodu, proste ostrza wzdłuż osi piór, gładkie zamknięte blachy na zgięciu, strzemiona spod małej klapki na
  siodle i dalej od naramiennika, mniejsza korona na klapie, spokojniejsze złoto. 8726 trójkątów z 10000.
- v4: skóra pod pachą z własnych ścian gryfa (w galopie nie widać już białej sierści za naramiennikiem), cieńszy koniec starego paska bez
  złotego węzła, strzemię szersze i dalej od boku na pionowym pasku spod klapki, medal łańcucha leży na napierśniku, napierśnik z czystymi
  rowkami, siedmioma nitami i jednym wgnieceniem, klapa siodła jaśniejsza. 9298 trójkątów z 10000.

## Uwagi
- Gra nie rusza dziś skrzydłami gryfa (QuadRigs: „the folded wings stay”) i nie ma lotu; pozy skrzydeł na planszy są próbne.
- Uda i golenie jeźdźca przechodzą przez skrzydła w samej grze, bez rzędu (miejsce siodła z `Data/Mounts`); rząd tego nie zmienia.
- Nie sprawdzone w Studio.
