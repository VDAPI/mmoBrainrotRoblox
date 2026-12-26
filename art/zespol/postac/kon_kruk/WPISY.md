# postac.kon_kruk (Kruczy): wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_raven` („Kruczy”, wierzchowiec `mount_horse`, 500 Odłamków, bez zmian).
Źródło: `tools/mountgear/kon_kruk.py --variant v2` (baza `kon_baza.py`, krój derki z `kon_kupiec.py`; obu nie zmieniano).
Pliki: `/mnt/project-files/zespol/postac/R22/kon_kruk/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_raven`.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_raven.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_raven.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- Kod i dane działają bez zmian: id, cena, nazwa, kolory zostają; rząd nie świeci i nie ma cząsteczek.
- Do decyzji (nie jest potrzebne do wgrania): barwa sierści `#24222A` daje mnożnik `#5675F9`, więc kopyta, pysk, wodze i grzywa konia wychodzą
  granatowe. Baza `#24221E` da mnożnik `#5675B2`: spokojniejszy błękit, sierść o ton cieplejsza. Rendery pokazują stan dzisiejszy.

## Wersje
- v1a / v1b: wachlarz kruczego ogona rozłożony na boki albo złożone skrzydła wzdłuż boków. Wybrany v1a: jego pióra stoją licem do kamery
  zza pleców i wychodzą poza każdą z trzech peleryn; złożone skrzydła widać z tyłu tylko od krawędzi. Porównanie: `v1_warianty_podpisu.png`.
- v2: pióra czarne zamiast stalowoniebieskich, srebro tylko na dutce, brzegu i końcu; kruk na łęku siedzi nad grzywą; pióra odsunięte od ud
  we wszystkich 18 pozach; półksiężyce na biodrach, drugi rząd piór na derce, listy i tuba kurierska odsłonięte.

## Uwagi
- Władca Nocy i Strażnik Lasu: ich peleryny w siodle wchodzą w grzbiet samego konia, także bez rzędu.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
