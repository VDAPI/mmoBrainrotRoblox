# postac.kon_latarnia (Czaprak straży latarń): wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_lantern` (wierzchowiec `mount_horse`, nagroda za `side_lastLight`); id, nazwa, kolory i sposób zdobycia bez zmian.
Źródło: `tools/mountgear/kon_latarnia.py --variant v2` (baza `kon_baza.py`, krój derki z `kon_kupiec.py`, nić z `kon_herold.py`; nie zmieniano ich).
Pliki: `/mnt/project-files/zespol/postac/R22/kon_latarnia/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_lantern`.
Po imporcie sprawdzić mapę emisji (`EmissiveMaskContent`).

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_lantern.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_lantern.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- `Data/Cosmetics`, `OLD_FX.mountskin_lantern`: stary efekt `light` na `tripo::Head_1` ma ciepły kolor `#FFC24A`. Nowy rząd ma w tym miejscu
  lampkę z zimnym szkłem, więc proponuję `color = "#7FB8FF"` (ten sam efekt, bez nowego światła), potem `lune run tools/wikidump.luau`.
- Do decyzji: **koń w grze jest gniady, nie popielaty.** `Mounts.coatTint` tylko przyciemnia, a `#8A8884` jest jaśniejsze od gniadej tekstury,
  więc nic nie robi (tak było też przed tą zmianą). Sprawdziłem ciemniejszą bazę `#3E3A34`: wychodzi brąz i niebieskie kopyta, nie popiel.
  Popielata maść wymaga jasnej tekstury konia, tak samo jak biała u Herolda.

## Wersje
- v1a / v1b (`v1_warianty_podpisu.png`): pastorały z latarniami przy barkach jeźdźca albo niskie haki przy zadzie. Wybrany v1a: latarnie stoją na tle
  drogi nad peleryną, a v1b powtarzał nisko wiszącą latarnię Kupieckiego juku.
- v2: większe latarnie, szyby pochylone do góry (widać je z kamery gracza), czystszy zawijas pastorału, pręt trzymający latarnię; pięć dużych haftowanych
  latarni zamiast siedmiu, ostatnia świeci; granat ciemniejszy; szal ciemniejszy i dalej od brzucha jeźdźca; juki odsunięte od grzbietu.

## Uwagi
- Rząd ma 4,43 studa szerokości (inne do 3,6): latarnie muszą wyjść poza pelerynę Strażnika Lasu (3,84).
- Latarnie są sztywne, nie kołyszą się.
- Strażnik Lasu i Władca Nocy: ich peleryny w siodle wchodzą w grzbiet samego konia, także bez rzędu; u Strażnika przecinają też szczebelki i linę
  za siodłem (nic nie wystaje nad pelerynę).
- Broń na plecach nie była mierzona osobno; za jeźdźcem między pastorałami jest 2,9 studa wolnego miejsca powyżej łokci.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
