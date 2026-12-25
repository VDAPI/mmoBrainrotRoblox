# postac.lew_slonce: wpięcie w grę

Wersja: v1. Kosmetyk `mountskin_lion_sun` („Grzywa Słońca”, wierzchowiec `mount_azgor`, 900 odłamków).
Źródło: `tools/mountgear/lew_slonce.py --variant v1` na wspólnej bazie lwa `lew_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R18/lew_slonce/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_sun` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_sun.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v1_ikona.png` w miejsce `kosmetyki/mountskin_lion_sun`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian. Kolory (#F3EEDF, #D4AF37) i światło głowy (`tripo::Head_2`, #FFD86A) już pasują.

## Wersje
- v1a: smukłe promienie, proste i płomieniste na przemian, w drugim rzędzie ciemniejsze. v1b: szerokie blachy różnej długości,
  zachodzące na siebie przy nasadzie. Z kamery gracza v1a to kilka cienkich kresek, v1b czyta się jak słońce: wybrany v1b.
- v1: v1b z dłuższymi i szerszymi blachami po bokach (tam są widoczne za ramionami jeźdźca), jedna ułamana; półksiężyc z kości
  słoniowej na grzywie. Tarcza pochylona 13 stopni do przodu: prostopadle do kamery gracza i z dala od rąk jeźdźca.

## Zmiany w bazie lwa (domyślne wartości = zestaw pustynny bez zmian)
- `GIRTH_BUCKLE` (wysokość, rozmiar, wpuszczenie w taśmę), `APRON_SPAN`, `APRON_FRONT`, `CHEST_RISE`. Zestaw pustynny sprawdzony:
  te same punkty i wagi przed i po (suma kontrolna).
- `lew_board.py`: części `Promienie` i `Slonca`, plansza `gaps` (szczeliny w galopie), podpis peleryn z ustawień zestawu.

## Uwagi
- 7410 trójkątów w GLB (limit 10 000), rozpiętość 5,53 studa (lew pustynny 5,13). 18 póz, dwaj jeźdźcy: `v1_pomiary.json`.
- Promienie nie dotykają żadnej z trzech peleryn (najbliżej 0,90 studa, `straznik_lasu`) ani jeźdźca; ich czubki są niżej niż jego głowa.
  Płaszcz `straznik_lasu` wchodzi w siodło i zad (do 48 ścian), jak w zestawie pustynnym: tam jeździec siedzi.
- Klamra popręgu niżej (2,33) i płaska: nie jest już najgłębszym elementem w bucie (pustynny: klamra 0,115; tu najgłębiej sama taśma popręgu, 0,10).
- Szara uprząż lwa: 18% punktów w staniu (pustynny 24,2%); to, co zostaje, wygląda na planszach na ciemny spód grzywy (test łapie po kolorze).
- Naramiennik: jego górna krawędź idzie za skórą, sierść w galopie przebija najwyżej 0,023 (pustynny 0,133).
- Nie sprawdzone w Studio.
