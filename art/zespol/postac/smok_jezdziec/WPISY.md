# postac.smok_jezdziec (Rząd Smoczego Jeźdźca): wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_drake_rider` („Rząd Smoczego Jeźdźca”, wierzchowiec `mount_vaelgrath`, 700 Odłamków, bez zmian).
Źródło: `tools/mountgear/smok_jezdziec.py --variant v3` na bazie smoka `smok_baza.py` (opis: `tools/mountgear/README.md`, „Drake sets”, punkty 20–22).
Pliki: `/mnt/project-files/zespol/postac/R24/smok_jezdziec/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_drake_rider`.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_drake_rider.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_drake_rider.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- Kod i dane bez zmian: id, cena, nazwa i barwy zostają; rząd nie świeci i nie ma cząsteczek ani świateł.

## Wersje
- v1a: folgi z jednym szpicem pośrodku; v1b: folgi w trzy języki. Wybrany v1a (równe schodki czytają się z daleka jak pancerz ogona, języki zlewają się w falbanę). Plansza: `v1_porownanie.png` (szkic przed dopasowaniem, stąd biały kolec i przerwy w okuciu; w v2 ich nie ma).
- v2: siedem folg z ciemnoczerwonej skóry w nitowanym brązie od siodła po ogon, wysokie oparcie siodła, zrolowany koc, kołczan z trzema krótkimi lancami (prawy bok), sakwa (lewy),
  pasy bezpieczeństwa, wałki kolanowe, półnaczółek z ogłowiem, odznaka zakonu (szpon trzymający pierścień) na piersi, oparciu i tybinkach.
- v3 (po ocenie 4.2): skóra folg jaśniejsza o ok. 17% (najwięcej środek płyty), żeby czerwień trzymała się w nocy; mosiądz ciemniejszy o 23%, okucie węższe o 1/3, pełny połysk tylko na co drugiej foldze, ściegi spokojniejsze;
  groty lanc o 1/3 większe i cały kołczan uniesiony o ok. 17° i odchylony na zewnątrz: z tyłu widać trzy groty obok sylwetki, a peleryna Władcy Nocy już ich nie dotyka (było 5–9 przecięć).

## Uwagi
- Peleryny (trójkąty rzędu, które przecinają pelerynę): Żelazny Lord 0 w każdej pozie. Władca Nocy: stanie i kłus 20–26, same folgi, lance 0, galop 0; stojąc, przy samym rąbku widać skrawek skóry folgi.
  Strażnik Lasu 54–136: jego peleryna wchodzi w sam grzbiet smoka (52–76 bez rzędu); w galopie dotyka też koca.
- Najniższa folga karku wchodzi w bok buta do 0,12 studa w galopie (sam smok: 0,18); wałek kolanowy przebija jeden kolec łokcia w galopie. Z kamery gracza niewidoczne.
- W nocy rząd nie świeci: czerwień folg jest widoczna, ale ciemna; pod peleryną Władcy Nocy widać tylko koniec ogona. Koc widać zza jeźdźca jako jasny pasek, pod peleryną wcale.
- Lance wystają teraz w bok ok. 0,3 studa dalej niż w v2. Patrząc z tyłu pod skosem groty nachodzą na siebie.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
