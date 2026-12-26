# postac.kon_kosc (Kość słoniowa): wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_ivory` („Kość słoniowa”, wierzchowiec `mount_horse`, 700 Odłamków, bez zmian).
Źródło: `tools/mountgear/kon_kosc.py --variant v3` (baza `kon_baza.py`, krój czapraka z `kon_kupiec.py`; obu nie zmieniano).
Pliki: `/mnt/project-files/zespol/postac/R22/kon_kosc/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_ivory`.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_ivory.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_ivory.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- Kod i dane działają bez zmian: id, cena, nazwa, kolory zostają; rząd nie świeci i nie ma cząsteczek.

## Wersje
- v1a / v1b: siatka ze złotego sznura z rozetami albo wachlarz rzeźbionych piór na zadzie. Wybrany v1a: widać przez niego gniadą sierść i nic
  podobnego nie ma żaden inny rząd; pióra powtarzały sygnaturę Kruczego. Porównanie: `v1_warianty_podpisu.png`.
- v2: większe oczka, grubszy jaśniejszy sznur, mniej rozet, ale większe, szeroki jedwabny brzeg i dłuższe chwosty (z 35 studów v1 była zbiorem
  żółtych kropek); łabędzie niższe o 20%, żeby mieściły się pod pelerynami; siatka odsunięta od ud we wszystkich 18 pozach.
- v3: tybinki i łabędzie kremowe, brąz tylko w rowkach; siatka kończy się dalej od ogona, a tylne rozety są mniejsze (pomiar 0,31 to było wejście
  w kołyszący się ogon, nie w udo); ciemna podszewka nad tylnym brzegiem siatki (w galopie między udami prześwitywało niebo jako biały odprysk);
  łabędzie niższe, szyje pochylone do przodu nad tylnym łękiem.

## Uwagi
- Strażnik Lasu: we wszystkich 18 pozach 0 wierzchołków rzędu nad peleryną; rozety w koniu i ogonie: 0.
- W galopie (klatki 1-5) skrzydła łabędzi dotykają tyłu płaszcza Władcy Nocy, jak w v2; zasłania to jego peleryna.
- Władca Nocy: w staniu i kłusie 3 wierzchołki górnego sznura siatki dotykają brzegu peleryny (do 0,08).
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
