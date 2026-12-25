# postac.lew_wojna: wpięcie w grę

Wersja: v1. Kosmetyk `mountskin_lion_war` („Lew Wojenny”, wierzchowiec `mount_azgor`, 700 odłamków).
Źródło: `tools/mountgear/lew_wojna.py --variant v1` na wspólnej bazie lwa `lew_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R19/lew_wojna/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_war` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_war.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v1_ikona.png` w miejsce `kosmetyki/mountskin_lion_war`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian, kolory (#8E1B1B, #B9BEC6) już pasują.

## Wersje
- v1a: dwa proporce lecące do tyłu od mocno wychylonych lanc. v1b: krótkie złamane lance z poprzeczką, sukno wisi przodem do kamery.
  Z kamery gracza v1a to dwa ciemne strzępy i 6,6 studa szerokości, v1b to dwa czytelne czerwone prostokąty ze znakiem: wybrany v1b.
- v1: v1b z większymi chorągwiami (blada pęknięta wieża oblężnicza), lance bliżej siodła, mniejsze i spokojniejsze wgniecenia stali.
  Grzbiet z pięciu zachodzących blach z tępymi kolcami, kolczasta obroża z dziewięciu ogniw wokół grzywy, dwublachowy napierśnik,
  prawy naramiennik z innej zbroi (skośny, zszyty klamrami, z nitowaną łatą), jedna stal w całym zestawie (slot `warsteel`).
- Czerwień jest tylko na suknie, nigdy na stali; brzegi osmalone na czarno (moderacja: nic nie może wyglądać jak krew).

## Zmiany we wspólnych plikach
- `lew_board.py`: część `Choragwie` liczona w odstępie od peleryn. `lew_baza.py`, `lew_pustynny.py`, `lew_slonce.py`: bez zmian, geometria
  obu zestawów identyczna.
- `lew_wojna.py` dziedziczy po `SunLion` (popręg, dopasowanie naramiennika, `flap_low`): po zmianie `lew_slonce.py` puścić `--only measure`.

## Uwagi
- 8148 trójkątów w GLB (limit 10 000), rozpiętość 5,94 studa (słoneczny 5,47, pustynny 5,13). 18 póz, dwaj jeźdźcy: `v1_pomiary.json`.
- Chorągwie, lance i obroża nie dotykają żadnej z trzech peleryn w żadnej pozie (najbliżej 0,15 studa, `straznik_lasu`). Kolce grzbietu
  wchodzą w płaszcz `straznik_lasu`, jak zad i siodło we wszystkich zestawach lwa. Czubki lanc (ok. 5,9) niżej niż barki jeźdźca (6,3).
- Sierść przez blachy: najwyżej 0,045; zostaje derka 0,224 w `galop4` (2 próbki, jak w słonecznym) i mijająca nagolennik druga łapa.
- Obroża omija czubki grzywy: jej promień (`round_mane`) idzie na zewnątrz zmierzonych kosmyków.
- Chorągwie są sztywne (jadą z siodłem), nie falują. Dwie strony sukna 0,022 od siebie: w Studio sprawdzić, czy nie migoczą z daleka.
- Plansze galopu, jeźdźca i peleryn renderowane z mniejszą liczbą próbek (`--fast`). Nie sprawdzone w Studio.
