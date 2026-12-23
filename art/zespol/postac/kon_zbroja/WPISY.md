# postac.kon_zbroja: wpięcie w grę

Wersja: v4. Kosmetyk `mountskin_dragonslayer` („Barwy Pogromcy Smoka”, wierzchowiec `mount_horse`).
Źródło: `tools/mountgear/kon_pogromca.py --variant v4`. Pliki: `/mnt/project-files/zespol/postac/R11/kon_zbroja/`.
Kod gry się nie zmienia: nazwa modelu, kości i materiał są takie, jakich oczekuje `Util/MountGear`.

## Co importuje właściciel (Studio)
1. Usunąć (albo przenieść na bok) stary model `ReplicatedStorage.Assets.MountGear.gear_mountskin_dragonslayer`.
2. File > Import 3D: `gear_mountskin_dragonslayer.glb`, ustawienia jak przy poprzednich rzędach. Skala bez zmian (1 = stud).
3. Model przenieść do `ReplicatedStorage.Assets.MountGear`, nazwa dokładnie `gear_mountskin_dragonslayer`.
4. Mapy są w pliku GLB. Gdy import ich nie założy, na siatkę dać SurfaceAppearance: ColorMap `v4_atlas.png`,
   NormalMap `v4_normal.png`; `v4_mr.png` ma szorstkość w kanale G i metal w B (rozdzielić na dwa obrazy).
5. Ikona szafy: `v4_ikona.png` w miejsce klucza `kosmetyki/mountskin_dragonslayer`.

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
- v4 (po cofnięciu v3): miejsce na stopę w napierśniku, strzemiona pod podeszwą przypięte do siodła, skórzany fartuch
  zakrywa oryginalne strzemiona konia, skrzydła kryzy z cienkiej blachy z tulejami pod kolcami, rozpiętość 3,58 studa.

## Uwagi
- Oryginalna siatka konia zostaje w środku. Widać nadal ogłowie i wodze; stare strzemiona zakrywa fartuch, który rusza
  się razem z nimi (z boku i z góry widać 1–2% ich punktów w staniu, do 15% w dwóch klatkach galopu).
- Pomiar w 18 pozach (spoczynek, stanie, 6 klatek kłusa, 10 galopu), dwaj jeźdźcy, `v4_pomiary.json`: koń wychodzi przez rząd najwyżej o 0,03 studa (1 próbka przy szyi).
  Punkty napierśnika w butach: 0 w spoczynku, staniu i kłusie, 0–2 w galopie (v3: 22–132 w każdej pozie). Rząd: 9840 trójkątów.
- Uda i cholewy jeźdźca nadal wchodzą w siodło i bok kryzy przy szyi (koń jest szerszy niż rozstaw nóg jeźdźca).
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
