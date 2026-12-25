# postac.lew_slonce: wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_lion_sun` („Grzywa Słońca”, wierzchowiec `mount_azgor`, 900 odłamków).
Źródło: `tools/mountgear/lew_slonce.py --variant v3` na wspólnej bazie lwa `lew_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R18/lew_slonce/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_sun` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_sun.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v3_ikona.png` w miejsce `kosmetyki/mountskin_lion_sun`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian. Kolory (#F3EEDF, #D4AF37) i światło głowy (`tripo::Head_2`, #FFD86A) już pasują.

## Wersje
- v1a: smukłe promienie, proste i płomieniste na przemian, w drugim rzędzie ciemniejsze. v1b: szerokie blachy różnej długości,
  zachodzące na siebie przy nasadzie. Z kamery gracza v1a to kilka cienkich kresek, v1b czyta się jak słońce: wybrany v1b.
- v1: v1b z dłuższymi i szerszymi blachami po bokach (tam są widoczne za ramionami jeźdźca), jedna ułamana; półksiężyc z kości
  słoniowej na grzywie. Tarcza pochylona 13 stopni do przodu: prostopadle do kamery gracza i z dala od rąk jeźdźca.
- v2 (po odesłaniu przez krytyka, kształt bez zmian, 8446 trójkątów):
  - jedno złoto w całym zestawie (promienie, okucia, guzy, strzemiona; `finish` daje złoconym brzegom kości ten sam metal i połysk);
    promienie bez żyłek i słojów: wgniecenia młotka, wytarty brzeg, ciemna nasada, jaśniejsza zewnętrzna połowa;
  - blachy mają brzeg gruby na 0,07, wypukłą grań i odchylają się na przemian o 8-12 stopni: z boku widać wachlarz;
  - naramiennik podniesiony u góry z tyłu i domknięty (`rise_over`: w żadnej z 18 póz skóra nie wychodzi nad blachę);
  - klapka za strzemieniem to był tylny brzeg popręgu: schowany pod tybinkę; róg derki pod nim ścięty;
  - napierśnik niższy przy brodzie grzywy, rogi równe (dopasowanie już go nie rusza), sierść go nie przebija;
  - opaska z kości podniesiona i cofnięta; przednie nagolenniki ze złotym wschodzącym słońcem, 0,045 dalej od łapy (sierść je zakrywała).
- v3 (szlif, 8694 trójkątów):
  - ułamana blacha zastąpiona całą, lustrzanym odbiciem tej z drugiej strony;
  - korony przednich nagolenników wyrastają z samego rantu, 10 stopni do nogi, grube na 0,065, z ciemną linią u nasady;
  - strzemiona: kute złoto jak blachy, boki węższe o 20%, stopka i wnętrze dwa tony ciemniejsze, małe słońce na zewnętrznej ściance;
  - złoto: brązowa patyna u nasady, w rowkach i wgnieceniach, jasna żółć tylko na krawędziach.

## Zmiany w bazie lwa (domyślne wartości = zestaw pustynny bez zmian)
- `GIRTH_BUCKLE` (wysokość, rozmiar, wpuszczenie w taśmę), `APRON_SPAN`, `APRON_FRONT`, `CHEST_RISE`. Zestaw pustynny sprawdzony:
  te same punkty i wagi przed i po (suma kontrolna).
- `lew_board.py`: części `Promienie` i `Slonca`, plansza `gaps` (szczeliny w galopie), podpis peleryn z ustawień zestawu.
- v2: haczyki `fitted` i `finish` (puste w bazie), dopasowanie wydzielone do `fit`, plansza `shoulder`, kadr ikony `icon`. Zestaw pustynny
  po pełnym dopasowaniu: identyczna suma kontrolna punktów i wag.

## Uwagi
- 8694 trójkątów w GLB (limit 10 000), rozpiętość 5,47 studa (lew pustynny 5,13). 18 póz, dwaj jeźdźcy: `v3_pomiary.json`.
- Promienie nie dotykają żadnej z trzech peleryn (najbliżej 0,72 studa, `straznik_lasu`; v1: 0,90) ani jeźdźca; ich czubki (6,10) są niżej niż jego barki (6,3).
  Płaszcz `straznik_lasu` wchodzi w siodło i zad, jak w zestawie pustynnym: tam jeździec siedzi.
- Najniższe promienie a buty: w v2 `nogi_i_buty_metoda_v2` podawał 0,333 / 0,289 (`ray13f`). To był błąd starej metody (but jest otwarty od góry,
  więc punkty przed goleniem liczyły się jako „w środku”). Siatki nie przecinają się w żadnej z 18 póz, promień 13 mija but o 0,147 studa; stara metoda
  usunięta, w jej miejsce `promienie_a_jezdziec` (przecięte trójkąty, odstęp) i plansza `v3_promienie_galop.png` (`--only rays`). Dolna para promieni bez zmian. Dokładny pomiar pokazał za to muśnięcie rękawicy
  żelaznego lorda przez promień 9 w `galop8` (2 trójkąty): ten promień stoi teraz prościej, przecięć 0.
- Sierść przez blachy: najwyżej 0,045 (w v1 napierśnik 0,169). Zostaje jedno wskazanie: derka 0,224 w `galop4`, 2 próbki zakryte popręgiem i strzemieniem.
- „Kolec 0,30” przy klamrze popręgu to był wewnętrzny róg paska lwa, głębiej niż klamra; pominięty w pomiarze, klamra jedzie teraz z popręgiem.
- Szara uprząż lwa: 19,4% punktów w staniu (pustynny 24,2%); to, co zostaje, wygląda na planszach na ciemny spód grzywy (test łapie po kolorze).
- Nie sprawdzone w Studio.
