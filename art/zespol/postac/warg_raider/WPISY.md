# postac.warg_raider: wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_warg_raider` („Warg Najeźdźcy”, wierzchowiec `mount_grimrok`, 600 odłamków).
Źródło: `tools/mountgear/warg_najezdzca.py --variant v2` na bazie `warg_baza.py`. Plansze i pomiary: `/mnt/project-files/zespol/postac/R21/warg_raider/`.
Kod gry i `Data/Cosmetics.luau` się nie zmieniają (kolory #7A1414 i #151515 pasują), nazwy kości i modelu te same.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_warg_raider` (zastępuje stary model).

## Co robi integrator (repo)
- GLB leży już w `art/mounts/gear/gear_mountskin_warg_raider.glb` na tej gałęzi (stary: historia gita).
- Ikona: `art/zespol/postac/warg_raider/v2_ikona.png` w miejsce `kosmetyki/mountskin_warg_raider` (`tools/icons/import_ui.py --only kosmetyki`,
  potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `docs/zespol/postac/KARTA.md`: wiersz `postac.warg_raider` | modelarz-postaci | `tools/mountgear/warg_najezdzca.py`; `zespol/postac/warg_raider-v1` | v2.
- `docs/DECYZJE.md`: „Warg Najeźdźcy: podpisem jest łup, inny z każdej strony (tarcza na lewym boku, broń w pochwie na prawym). Czerwień tylko
  na suknie i barwionej skórze, z czarną lamówką: jaskrawe strzępy wyglądały jak ogień albo rany (moderacja).”
- `tools/mountgear/README.md`, „Warg sets”, dopisać: „Taken by the raider set: round shield on a chain, sheath of weapons, two files of rump plates,
  broad war strips. Take from it: `rag` (a cloth band of two real sides, closed at both ends, no `tube_path`: with one half of its faces turned
  inward), `chainrun` (real links along a path), `fc` (the head's surface for a browplate), `rides` (boards with a rider).”

## Wersje
- v1 (próba kształtu, bez dopasowania): pięć wąskich jaskrawych pasów na bok wyglądało jak ogień, broń za mała, zębate naramienniki robiły szum.
- v2: cztery szerokie pasy sukna na bok (czarna lamówka i belki, jasny ścieg, grubość 0,026), tarcza i broń większe, włócznia ponad toporem,
  spokojne naramienniki z jednym szpicem, żelazo czernione, a łup jasny; kolce i miecz odsunięte od peleryn.

## Uwagi
- Nie sprawdzone w Studio. Pomiary (18 póz, dwóch jeźdźców, trzy peleryny): `v2_pomiary.json`.
- Płaszcz Strażnika Lasu przecina siodło, płyty zadu i tarczę (to samo robił z Kościanym Wargiem). Peleryna Żelaznego Lorda dotyka jednego kolca w jednej
  klatce kłusa, Władcy Nocy jelca miecza w dwóch klatkach kłusa; w galopie obie są czyste.
- Marszczenie skóry za sprzączką strzemienia w galop1 i galop6 zostaje z bazy, bez zmian.
