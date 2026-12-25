# postac.konie_laki (Barwy Łąk): wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_meadow` („Barwy Łąk”, wierzchowiec `mount_horse`, nagroda za `side_stable_ride`).
Źródło: `tools/mountgear/kon_laki.py --variant v2` (wspólna baza `kon_baza.py`, krój derki z `kon_kupiec.py`; obu nie zmieniano).
Pliki: `/mnt/project-files/zespol/postac/R18/kon_laki/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_meadow`.

## Co robi integrator (repo)
- Skopiować `do_wgrania/gear_mountskin_meadow.glb` do `art/mounts/gear/gear_mountskin_meadow.glb` (zastępuje stary).
- Ikona: `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_meadow`: `color2` i `skin.colors.cloth` z „#4E7A34” na „#50633A” (zgaszona zieleń wełny);
  `color` zostaje (gniady koń). Potem `npm run data` w `wiki/`.
- Efektu (`OLD_FX`) nie dodawać: płatki ma już wiosenny wygląd.

## Wersje
- v1a / v1b: szerokie kosze z kopcem kwiatów albo wąskie kosze z wachlarzem lawendy i kłosów. Wybrany v1a: z 35 studów kopiec daje jasną, wielobarwną
  plamę po obu stronach każdej z trzech peleryn; wachlarz z cienkich kłosów był ciemny i znikał na tle ziemi. Porównanie: `v1_warianty_podpisu.png`.
- v1: v1a z większymi kwiatami, jaśniejszą wikliną, kosze niżej i bliżej ogona (dalej spod peleryn), wieniec przed kolanami jeźdźca.
- v2 (uwagi krytyka po v1): kwiatostany z drobnych, nierównych kwiatków w trzech jasnościach zamiast rzędów „ziaren”; wiklina z pionowymi
  prętami i brązowymi zamiast czarnych szczelin; lniany woreczek z fałdami, szwem i brudem; pęczek ziół ze ściętymi łodygami i sznurkiem;
  maki i chabry mniej nasycone, z ciemnym brzegiem płatków; lawenda w koszach wyższa o 20%, gdzie mieści się w 3,6 studa.
  „Szew” dwóch zieleni pod strzemieniem to krawędź cienia stopki: farba łagodzi różnicę, a pęczek wisi teraz przy tej krawędzi.

## Nowe w narzędziach (do użycia w następnych rzędach)
- `ClothMap` + `lay_border` w `kon_laki.py`: haft rysowany raz (`border_tile`) i kładziony w prawdziwych studach wzdłuż brzegu tkaniny, zmierzonych na
  jej siatce. Nie rozciąga się ani nie przechyla przy strzemieniu.
- Główki kwiatów: obrazek z góry (`disc_uv`) zamiast paska owiniętego dookoła; pasek układa kwiatki w rzędy (kolba kukurydzy).

## Uwagi
- Strażnik Lasu i Władca Nocy: ich peleryny w siodle wchodzą w grzbiet samego konia, także bez rzędu.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
