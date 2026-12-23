# postac.kon_zbroja: wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_dragonslayer` („Barwy Pogromcy Smoka”, wierzchowiec `mount_horse`).
Źródło: `tools/mountgear/kon_pogromca.py --variant v2`. Pliki: `/mnt/project-files/zespol/postac/R11/kon_zbroja/`.
Kod gry się nie zmienia: nazwa modelu, kości i materiał są takie, jakich oczekuje `Util/MountGear`.

## Co importuje właściciel (Studio)
1. Usunąć (albo przenieść na bok) stary model `ReplicatedStorage.Assets.MountGear.gear_mountskin_dragonslayer`.
2. File > Import 3D: `gear_mountskin_dragonslayer.glb`, ustawienia jak przy poprzednich rzędach. Skala bez zmian (1 = stud).
3. Model przenieść do `ReplicatedStorage.Assets.MountGear`, nazwa dokładnie `gear_mountskin_dragonslayer`.
4. Mapy są w pliku GLB. Gdy import ich nie założy, na siatkę dać SurfaceAppearance: ColorMap `v2_atlas.png`,
   NormalMap `v2_normal.png`; `v2_mr.png` ma szorstkość w kanale G i metal w B (rozdzielić na dwa obrazy).
5. Ikona szafy: `v2_ikona.png` w miejsce klucza `kosmetyki/mountskin_dragonslayer`.

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_dragonslayer.glb` (zastępuje stary, 17 893 trójkąty).
- Ikona: `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_dragonslayer`: `color2` z „#9FD8F5” na „#2C4A38” (błękitnej derki
  już nie ma, dominuje butelkowa zieleń łuski). `color` „#8E949C” zostaje. Potem `npm run data` w `wiki/`.
- Opis kosmetyku, jeśli wspomina włócznię albo błękitny kropierz: bez włóczni, z łuską i złamanym rogiem.

## Wybór wariantu
- v1a: płaszcz z osobnych zielonych łusek z kolcami na grzbiecie i brzegu. Wybrany: z 35 studów zza pleców widać od razu
  zieloną łuskę i jasne kolce.
- v1b: zad pod płytami stali z grafitową łuską. Odpadł: z kamery gracza zlewa się w ciemną plamę z ogonem i butami.
- v2 = v1a z równym układem łusek bez dziur, mocniej odstającymi łuskami, głębszym cieniem u nasady, twardym rysunkiem płytek, bez kolców pod jukiem.

## Uwagi
- Siodło, strzemiona i ogłowie z oryginalnej siatki konia zostają w środku; nowe leżą na nich. Małe skrawki starej
  brązowej skóry widać między siedziskiem a tybinką. Usunięcie wymagałoby zmiany siatki konia.
- Długie peleryny strojów zasłaniają górę zadu; widać wtedy dolny rząd łusek i kolce brzegu.
- Przebicia: `v2_przebicia.png` pokazuje sierść na różowo (stanie i trzy klatki galopu z czterech stron); na rzędzie nie
  widać różowych plam. Test liczbowy w `v2_pomiary.json` zostawia 9–17 punktów siatki konia na klatkę, głównie przy
  brzegach napierśnika i pod kryzą. Łydka jeźdźca: 0 punktów we wszystkich 18 pozach (strój Tropiciela).
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
- `v1a_*` i `v1b_*` pochodzą z wcześniejszej wersji malowania; obecny skrypt da im łuskę z v2.
