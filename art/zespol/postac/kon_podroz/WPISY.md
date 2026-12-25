# postac.kon_podroz (Kupiecki juk): wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_dapple` („Kupiecki juk”, wierzchowiec `mount_horse`). Barwy Łąk (`mountskin_meadow`) powstaną osobno.
Źródło: `tools/mountgear/kon_kupiec.py --variant v3` (wspólna baza: `kon_baza.py`). Pliki: `/mnt/project-files/zespol/postac/R17/kon_kupiec/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_dapple`.

## Co robi integrator (repo)
- Skopiować `do_wgrania/gear_mountskin_dapple.glb` do `art/mounts/gear/gear_mountskin_dapple.glb` (zastępuje stary).
- Ikona: `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_dapple`: `color` z „#B8B4AC” na „#B8A27A” (płótno namiotu), `color2` z „#5A3E24” na
  „#6E3226” (derka). Potem `npm run data` w `wiki/`.
- Światło latarni: model nie świeci (szyba jest tylko malowana), ale system to umie. W `OLD_FX` dopisać:
  `mountskin_dapple = { { bone = "tripo::1_Right_Limb_0", kind = "light", color = "#FFBA6E" } },`
  To prawe biodro, najbliższa kość latarni, która nie macha z nogą. Bez wpisu wszystko działa, tylko bez światła. Pamiętać o limicie 2 świateł na gracza.

## Wersje
- v1a / v1b: namiot przewieszony przez zad jak jarzmo albo dwa tobołki wzdłuż boków z żerdziami za ogonem. Wybrany v1a: jeden kształt, który da się
  nazwać z kamery gracza, i widać go z każdą z trzech peleryn; tobołki czytały się jako dwa jasne kłębki, a żerdzi nie było widać.
- v2: rulon spłaszczony pod peleryny, końce szerzej, latarnia o 28% większa z szybami pochylonymi ku górze (płomień widać z kamery), miedziany garnek z
  pokrywką, sakwa pod strzemieniem zamiast pancernej płyty, lina i bukłak, dzwonki na napierśniku, waga tłoczona na tybinkach, runo na siodle, niski
  drewniany łęk z wypalonym kołem.
- v3: derka przy łopatce ułożona od nowa (zgina się tylko w jedną stronę, kolumny co równy krok po tkaninie: pasy pionowe i tej samej szerokości od
  przedniego brzegu do boku), pasy o ok. 30% rzadsze i o ton ciemniejsze; rulon grubszy o 15%, środek wyżej o ok. 0,2 studa, miękki łuk na biodrach;
  latarnia o 17% większa z jaśniejszą szybą; runo z nierównym brzegiem i kosmykami; zasłona od strony brzucha chowa stare strzemię w galopie.

## Zmiany wspólnej bazy (`kon_baza.py`), dotyczą następnych rzędów
- Płyta boczna wisi na dwóch szytych paskach w 20% i 80% szerokości; między stopką a płytą jest prześwit 0,13 studa, za paskami gładka ciemna skóra.
- Pasek strzemienia: prosto w dół, bez skrętu, o 30% szerszy, pętla na oczku kabłąka.
- Podkładka za siodłem nie przecina się już z tylnym brzegiem tybinki.
- Pogromca Smoka zostaje w wersji v11 (GLB sprzed tych zmian). Przebudowany na nowej bazie miałby 10 096 trójkątów przed eksportem (v11: 9960), więc
  przed ponownym eksportem trzeba zdjąć ok. 60.

## Uwagi
- Strażnik Lasu i Władca Nocy: ich peleryny w siodle wchodzą w grzbiet samego konia, także bez rzędu.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
