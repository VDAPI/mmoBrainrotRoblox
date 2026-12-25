# postac.warg_frost: wpięcie w grę

Wersja: v4. Kosmetyk `mountskin_warg_frost` („Mroźny Warg”, wierzchowiec `mount_grimrok`, 800 odłamków).
Źródło: `tools/mountgear/warg_mroz.py --variant v4` na wspólnej bazie `warg_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R21/warg_frost/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`art/mounts/gear/gear_mountskin_warg_frost.glb` do `ReplicatedStorage.Assets.MountGear` (ta sama nazwa, zastępuje stary model).
Gotowy zestaw z instrukcją: `/mnt/project-files/zespol/postac/R21/warg_frost/do_wgrania/` (`IMPORT.txt`).

## Co robi integrator (repo)
- GLB leży już w `art/mounts/gear/` na tej gałęzi (zastępuje stary plik).
- Ikona: `art/zespol/postac/warg_frost/ikona.png` w miejsce `kosmetyki/mountskin_warg_frost`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian. Kolory #DCEBF5 i #6FA8DC pasują. Efekt `frost` na `tripo::Spine_1` zostaje: kość ma tę samą
  nazwę, a efekt wychodzi z kłębu, gdzie leży białe futro.

## Wersje
- v1: siedem cienkich kryształów na bok, prawie poziomo. Z kamery gracza czytały się jak pióra; przebijały peleryny.
- v2: grube kryształy, które wyrastają z niskich i idą w górę obok peleryny; grzebień na ogonie; futro cofnięte od kolan jeźdźca.
- v3: pas na szwie derki (w v2 widać było przez niego czerwień), końce kryształów schowane w sobie, zamrożone kolce na zadzie,
  dopasowanie do peleryny Władcy Nocy.
- v4: futro z węższych, rozdwojonych kosmyków w nierównych rzędach, białe tylko na końcach; największe kryształy różne po lewej i prawej,
  jeden z ułamanym czubkiem, ich dolne końce schowane; lód mniej nasycony, jaśniejszy u góry; na barku jeden naramiennik (czapa z gwiazdą
  i dwie wąskie blachy pod nią), krótszy, żeby czubek buta w galop2 i galop7 w niego nie wchodził.

## Uwagi
- 9443 z 10000 trójkątów; zmierzone liczby i 18 póz: `v4_pomiary.json`. Nie sprawdzone w Studio.
- Płaszcz Strażnika Lasu przecina siodło, derkę i nasady kryształów (tak samo jak przy Kościanym Wargu: jego brzeg tnie też samego warga).
- Kryształ dotyka brzegu peleryny Władcy Nocy w czterech klatkach kłusa (do 3 trójkątów); Żelazny Lord czysty we wszystkich pozach.
- Strzemię przecina podeszwę w galop2 i galop7 (182 trójkąty, w staniu 39): to wspólna baza, tak samo u Warga Najeźdźcy; na oko but stoi
  w strzemieniu. Naramiennik i sople w bucie Tropiciela: 0 (w v3 było 33 i 22).
- Skóra za sprzączką strzemienia w galop1 i galop6: baza bez zmian, marszczy się tak samo jak u Kościanego Warga.
- Rozpiętość kryształów 4,5 studa (Kościany Warg: 3,99).
