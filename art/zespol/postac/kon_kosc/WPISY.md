# postac.kon_kosc (Kość słoniowa): wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_ivory` („Kość słoniowa”, wierzchowiec `mount_horse`, 700 Odłamków, bez zmian).
Źródło: `tools/mountgear/kon_kosc.py --variant v2` (baza `kon_baza.py`, krój czapraka z `kon_kupiec.py`; obu nie zmieniano).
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

## Uwagi
- W galopie do 5 wierzchołków łabędzich piór wchodzi w pelerynę Strażnika Lasu (4 klatki z 10, do 0,33 studa); w staniu i kłusie 0.
- Władca Nocy: w staniu i kłusie 3 wierzchołki górnego sznura siatki dotykają brzegu peleryny (do 0,07).
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
