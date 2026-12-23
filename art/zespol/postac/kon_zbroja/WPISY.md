# postac.kon_zbroja: wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_dragonslayer` („Barwy Pogromcy Smoka”, wierzchowiec `mount_horse`).
Źródło: `tools/mountgear/kon_pogromca.py --variant v3`. Pliki: `/mnt/project-files/zespol/postac/R11/kon_zbroja/`.
Kod gry się nie zmienia: nazwa modelu, kości i materiał są takie, jakich oczekuje `Util/MountGear`.

## Co importuje właściciel (Studio)
1. Usunąć (albo przenieść na bok) stary model `ReplicatedStorage.Assets.MountGear.gear_mountskin_dragonslayer`.
2. File > Import 3D: `gear_mountskin_dragonslayer.glb`, ustawienia jak przy poprzednich rzędach. Skala bez zmian (1 = stud).
3. Model przenieść do `ReplicatedStorage.Assets.MountGear`, nazwa dokładnie `gear_mountskin_dragonslayer`.
4. Mapy są w pliku GLB. Gdy import ich nie założy, na siatkę dać SurfaceAppearance: ColorMap `v3_atlas.png`,
   NormalMap `v3_normal.png`; `v3_mr.png` ma szorstkość w kanale G i metal w B (rozdzielić na dwa obrazy).
5. Ikona szafy: `v3_ikona.png` w miejsce klucza `kosmetyki/mountskin_dragonslayer`.

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_dragonslayer.glb` (zastępuje stary, 17 893 trójkąty).
- Ikona: `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_dragonslayer`: `color2` z „#9FD8F5” na „#2C4A38” (błękitnej derki
  już nie ma, dominuje butelkowa zieleń łuski). `color` „#8E949C” zostaje. Potem `npm run data` w `wiki/`.
- Opis kosmetyku, jeśli wspomina włócznię albo błękitny kropierz: bez włóczni, z łuską i złamanym rogiem.

## Wersje
- v1a / v1b: płaszcz z łusek albo zad w płytach; wybrany v1a. v2: równy układ łusek.
- v3 (po ocenie 3,8): kryza ze skrzydłami i kolcami, które wystają zza jeźdźca; krótsze, tępe łuski z jasnym brzegiem;
  siodło zakrywa w całości siodło konia; napierśnik z trzech płyt; granatowe, przypalone podszycie; łańcuch z ogniw.
  Wzór konstrukcji dla następnych rzędów: `tools/mountgear/README.md`, „How a set is built”.

## Uwagi
- Siodło, strzemiona i ogłowie z oryginalnej siatki konia zostają w środku; nowe siodło je zakrywa. Widać nadal
  oryginalne ogłowie, wodze i kabłąki strzemion wewnątrz nowych.
- Rozpiętość kryzy z kolcami to ok. 4,5 studa (koń ok. 2). Bez kolizji (sam wygląd), ale przy ciasnych bramach kolce
  wejdą w ścianę.
- Pomiar w 18 pozach (spoczynek, stanie, 6 klatek kłusa, 10 galopu): skóra i stare siodło konia nie wychodzą przez rząd
  w żadnej (0 próbek); przy zawiniętych brzegach płyt 0–7 trafień, liczonych osobno. Grzywa leży na bokach kryzy
  (do 0,30 studa). Rząd: 9940 trójkątów.
- Czubki butów jeźdźca wchodzą w płyty łopatek, a uda w siodło i brzeg kryzy (`v3_pomiary.json`, `rzad_w_jezdzcu`).
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
