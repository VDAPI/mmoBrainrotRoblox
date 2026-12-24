# postac.lew_pustynny: wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_lion_desert` („Lew Pustyni”, wierzchowiec `mount_azgor`).
Źródło: `tools/mountgear/lew_pustynny.py --variant v3`; wspólna baza lwa (siodło, popręg, strzemiona, powłoki): `tools/mountgear/lew_baza.py`;
plansze i pomiary: `lew_board.py`. Pliki: `/mnt/project-files/zespol/postac/R16/lew_pustynny/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_desert` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_desert.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v3_ikona.png` w miejsce `kosmetyki/mountskin_lion_desert`: `tools/icons/import_ui.py --only kosmetyki`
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
- v3: żagle wychodzą nisko z końców przedniego dywanu, pod pelerynami, i wstają dopiero obok nich (listwa w rąbku, łaty, spłowiałe
  płótno); popręg jako jedna zamknięta taśma; strzemię na pełnym skórzanym pasie z klamrą spod skrzydła siodła; węższy przedni łęk;
  skóra na szarej uprzęży lwa przy pasie na piersi i za naramiennikiem; nagolenniki bliżej nogi, z podwójnymi pasami z tyłu.

## Uwagi
- 9370 trójkątów (limit 10 000). 18 póz, dwaj jeźdźcy, `v3_pomiary.json` (tam też `peleryny`, `szara_uprzaz_widoczna_proc`,
  `odstep_strzemienia_od_naramiennika`).
- Żagle nie przecinają żadnej z trzech peleryn: `zelazny_lord`, `straznik_lasu` (najszersza w grze), `wladca_nocy` (najdłuższa).
  Peleryna `straznik_lasu` nadal wchodzi w siodło, dywany i zad: to miejsce, gdzie jeździec siedzi, nie żagle.
- `nogi_i_buty` liczy teraz głębokość z liczby obiegu (`lew_board.winding`): cholewa jest u góry otwarta i dawny test zaliczał do
  „wnętrza buta” punkty przed piszczelem. Stara metoda zostaje w `nogi_i_buty_metoda_v2`.
- Popręg: w dwóch pozach galopu przedramię lwa (skóra z z < -1) zachodzi na taśmę od przodu; to ruch lwa, nie szczelina.
- Kolejne zestawy lwa: `LionSet.snug` dopasowuje wagi taśmy leżącej na rwącej się skórze lwa, `LionSet.harness` zakrywa jego szarą uprząż.
- Nie sprawdzone w Studio.
