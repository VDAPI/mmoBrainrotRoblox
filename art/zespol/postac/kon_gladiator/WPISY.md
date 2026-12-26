# postac.kon_gladiator (Rząd Gladiatora): wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_gladiator` („Rząd Gladiatora”, sklep areny); id, cena, nazwa i kolory bez zmian.
Źródło: `tools/mountgear/kon_gladiator.py` (baza `kon_baza.py`, krój czapraka z `kon_kupiec.py`; obu nie zmieniano).
Pliki: `/mnt/project-files/zespol/postac/R22/kon_gladiator/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_gladiator`.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_gladiator.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_gladiator.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- Kod i dane działają bez zmian; rząd nie świeci i nie ma cząsteczek.

## Wersje
- v1a / v1b: tarcza z oszczepami nad nasadą ogona albo pionowo za siodłem. Wybrany v1a: pionowa tarcza wchodziła w peleryny wszystkich
  trzech jeźdźców i znikała pod nimi. Porównanie: `v1_warianty_podpisu.png`.
- v2: jaśniejszy znak skrzyżowanych mieczy, grubsze oszczepy, mosiądz mniej żółty, dwa płaskie paski trzymające tarczę, węższy napierśnik,
  bez medalu na tylnym łęku (przebijał płaszcz Strażnika Lasu).
- v3: tarcza 0,15 bliżej zadu i dwa skórzane paski z klamrą od skóry zadu przez rant; groty ciemniejsze, z żebrem, jasnym ostrzem i szczerbami;
  górny rząd pasków i mosiężne końcówki jaśniejsze; naczółek nie przepuszcza grzywki.

## Uwagi
- Sierść przez rząd: najgłębiej 0,042, żaden punkt powyżej 0,05 (18 póz). Głębsze punkty przy paskach to włosy ogona między nimi.
- Oszczepy: w konia najwyżej 0,025 (1 punkt). W pelerynie Władcy Nocy (stanie, kłus) grot lub drzewce wystaje w 1-4 punktach do 0,34.
- Bliższa tarcza dotyka brzegu peleryn w staniu i kłusie: Żelazny Lord 18-26 ścian (w v2 było 0), nad materiał wychodzi 1 punkt do 0,11;
  Władca Nocy 28-34 ściany, 1-8 punktów do 0,10 (widać klamry pasków nad rantem). W galopie u obu 0.
- Strażnik Lasu: płaszcz leży na skórze zadu i paskach (25-94 ściany), w galopie 5-7 dotyka też drewnianego miecza i flaszki.
- Stare strzemię widać w 1 klatce kłusa w 5,2% (norma 2%).
- Broń noszona na plecach nie była osobno mierzona (tylko kołczan Strażnika Lasu).
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
