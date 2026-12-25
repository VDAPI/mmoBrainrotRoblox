# postac.warg_raider: wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_warg_raider` („Warg Najeźdźcy”, wierzchowiec `mount_grimrok`, 600 odłamków).
Źródło: `tools/mountgear/warg_najezdzca.py --variant v3` na bazie `warg_baza.py`. Plansze i pomiary: `/mnt/project-files/zespol/postac/R21/warg_raider/`.
Kod gry i `Data/Cosmetics.luau` się nie zmieniają (kolory #7A1414 i #151515 pasują), nazwy kości i modelu te same.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_warg_raider` (zastępuje stary model).

## Co robi integrator (repo)
- GLB leży już w `art/mounts/gear/gear_mountskin_warg_raider.glb` na tej gałęzi (stary: historia gita).
- Ikona: `art/zespol/postac/warg_raider/v3_ikona.png` w miejsce `kosmetyki/mountskin_warg_raider` (`tools/icons/import_ui.py --only kosmetyki`,
  potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `docs/zespol/postac/KARTA.md`: wiersz `postac.warg_raider` | modelarz-postaci | `tools/mountgear/warg_najezdzca.py`; `zespol/postac/warg_raider-v1` | v3.
- `docs/DECYZJE.md`: „Warg Najeźdźcy: podpisem jest łup, inny z każdej strony (tarcza na lewym boku, broń w pochwie na prawym). Czerwień tylko
  na suknie i barwionej skórze, z czarną lamówką: jaskrawe strzępy wyglądały jak ogień albo rany (moderacja).”
- `tools/mountgear/README.md`, „Warg sets”, dopisać: „Taken by the raider set: round shield on a chain, sheath of weapons, two files of rump plates,
  broad war strips. Take from it: `rag` (a cloth band of two real sides, closed at both ends, no `tube_path`: with one half of its faces turned
  inward), `chainrun` (real links along a path), `fc` (the head's surface for a browplate), `rides` (boards with a rider).”

## Wersje
- v1 (próba kształtu, bez dopasowania): pięć wąskich jaskrawych pasów na bok wyglądało jak ogień, broń za mała, zębate naramienniki robiły szum.
- v2: cztery szerokie pasy sukna na bok (czarna lamówka i belki, jasny ścieg, grubość 0,026), tarcza i broń większe, włócznia ponad toporem,
  spokojne naramienniki z jednym szpicem, żelazo czernione, a łup jasny; kolce i miecz odsunięte od peleryn.
- v3 (czytelność z kamery gry, 8554 trójkąty): głowica topora i grot x1,45, topór wychylony o ok. 22 stopnie dalej, oba ostrza zwrócone do kamery i z
  jasnej, prawie niemetalicznej stali (lustrzana brała szarość drogi); tarcza R 0,78, dalej i niżej, żeby nie wchodziła w peleryny; jeden wielki kolec na
  łopatce, końce kolców #A9AFB5; trzy szersze, ciemniejsze pasy na bok, obrócone do widza z boku; dolna płyta łopatki ścięta z tyłu, kółka łańcucha dalej od buta.
  Naprawione dziury w pasach (w v2 jedna strona taśmy przecinała drugą): gęstsze rzędy, każdy rząd na jednych wagach.

## Uwagi
- Nie sprawdzone w Studio. Pomiary (18 póz, dwóch jeźdźców, trzy peleryny): `v3_pomiary.json`.
- Płaszcz Strażnika Lasu przecina siodło, płyty zadu i łańcuch (to samo robił z Kościanym Wargiem). Peleryny Żelaznego Lorda i Władcy Nocy: 0 przecięć w 18 pozach.
- Pazur kolii (`claw65`) wchodzi w nogawkę do 0,09 studa w galop2 i galop7, jak w v2.
- Marszczenie skóry za sprzączką strzemienia w galop1 i galop6 zostaje z bazy, bez zmian.
