# postac.lew_pustynny: wpięcie w grę

Wersja: v4. Kosmetyk `mountskin_lion_desert` („Lew Pustyni”, wierzchowiec `mount_azgor`).
Źródło: `tools/mountgear/lew_pustynny.py --variant v4`; wspólna baza lwa (siodło, popręg, strzemiona, powłoki): `tools/mountgear/lew_baza.py`;
plansze i pomiary: `lew_board.py`. Pliki: `/mnt/project-files/zespol/postac/R16/lew_pustynny/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_desert` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_desert.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v4_ikona.png` w miejsce `kosmetyki/mountskin_lion_desert`: `tools/icons/import_ui.py --only kosmetyki`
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
- v4: dolny dywan niżej (0,24) i dalej za zadem, o 15% cieńszy, wygięty nad nasadą ogona: wisi pod rąbkiem peleryny, nie przebija jej;
  fartuch siodła (`apron`) od łęku po naramienniki i popręg, na nim leżą przednie klapy; popręg nisko na bokach odchodzi 0,2 za pas lwa,
  poza łokieć; nagolenniki i blachy barków z zawiniętym rantem; mosiądz młotkowany (`lay_beaten`, `lay_worn_rim`) zamiast smug jak
  słoje drewna; żagle z jasnego płótna z jednym turkusowym pasem; boczna blacha strzemienia o ok. 16% węższa.

## Uwagi
- 9748 trójkątów w GLB (limit 10 000). 18 póz, dwaj jeźdźcy, `v4_pomiary.json` (tam też `peleryny`, `szara_uprzaz_widoczna_proc`,
  `odstep_strzemienia_od_naramiennika`).
- Żagle nie przecinają żadnej z trzech peleryn: `zelazny_lord`, `straznik_lasu` (najszersza w grze), `wladca_nocy` (najdłuższa).
  Dywany też nie, w żadnej z 18 póz (v3: 1073 ściany razem). Peleryna `straznik_lasu` nadal wchodzi w siodło i zad: tam jeździec siedzi.
- `nogi_i_buty` liczy teraz głębokość z liczby obiegu (`lew_board.winding`): cholewa jest u góry otwarta i dawny test zaliczał do
  „wnętrza buta” punkty przed piszczelem. Stara metoda zostaje w `nogi_i_buty_metoda_v2`.
- Popręg nie styka się już z łokciem w galop5/6 (v3: 0,294). Cena: nisko na bokach widać kawałek ciemnego pasa lwa przed taśmą
  (wygląda jak drugi popręg). Ten odsłonięty kawałek nie liczy się do `siersc_wg_elementu` (`LionSet.bare`).
- Kolejne zestawy lwa: `LionSet.snug` dopasowuje wagi taśmy leżącej na rwącej się skórze lwa, `LionSet.harness` zakrywa jego szarą uprząż, `LionSet.apron` zamyka przód
  siodła (część `Fartuch` w pomiarach); ranty blach robi `lew_baza.beaded` z farbą `lay_bead`.
- Nie sprawdzone w Studio.
