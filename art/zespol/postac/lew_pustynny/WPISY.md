# postac.lew_pustynny: wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_lion_desert` („Lew Pustyni”, wierzchowiec `mount_azgor`).
Źródło: `tools/mountgear/lew_pustynny.py --variant v2`; wspólna baza lwa (siodło, popręg, strzemiona, powłoki): `tools/mountgear/lew_baza.py`;
plansze i pomiary: `lew_board.py`. Pliki: `/mnt/project-files/zespol/postac/R16/lew_pustynny/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_desert` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_desert.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v2_ikona.png` w miejsce `kosmetyki/mountskin_lion_desert`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_lion_desert`: `color` „#C8553D” -> „#AE8340” (mosiądz), `color2` „#F2C14E” ->
  „#2F7F7A” (turkus); czerwonej derki już nie ma. Potem `npm run data` w `wiki/`.
- Gałąź zawiera scaloną `zespol/postac/kon_zbroja-v1` (wspólne `lux*.py`, `kon_baza.py`, `qa_ride.luau`): scalić konia pierwszego.
  `lew_baza.py` importuje z `kon_baza.py` klamry, ogniwa i malowanie skóry, nie strzemię.

## Wersje
- v1a: niski daszek z żagla za siodłem i pikowany zad. v1b: dwa żagle rozpięte na boki i zad z mosiężnych łusek.
  Wybrany v1b: daszek z kamery gracza znika za plecami jeźdźca, żagle wystają po obu stronach.
- v2: trójżerdziowe żagle z turkusową bordiurą, naramienniki z muszlą i trzema blachami, pas z tarczą słońca, wąska maska zamiast
  czepka, monety na sznurach w grzywie, nagolenniki z dzwonkami, dwa dywany, siodło z łękami, strzemiona pod podeszwą.

## Uwagi
- 8250 trójkątów (limit 10 000). 18 póz, dwaj jeźdźcy, `v2_pomiary.json`.
- Peleryna `zelazny_lord` przecina żagle w staniu i kłusie (84-91 ścian), w galopie 0; jego szata i kolczuga wchodzą w siodło.
- Popręg: w kłusie i galopie skóra brzucha lwa miejscami go nadgryza (do 0,29 studa), widać tylko od dołu.
- Ciemny pas pod brzuchem, który w galopie odstaje, to część siatki lwa, nie rzędu.
- Nie sprawdzone w Studio.
