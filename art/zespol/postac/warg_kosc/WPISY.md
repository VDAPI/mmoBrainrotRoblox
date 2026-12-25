# postac.warg_kosc: wpięcie w grę

Wersja: v1. Kosmetyk `mountskin_warg_bone` („Kościany Warg”, wierzchowiec `mount_grimrok`, 700 odłamków).
Źródło: `tools/mountgear/warg_kosc.py --variant v1` na nowej wspólnej bazie warga `warg_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R19/warg_kosc/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_warg_bone` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_warg_bone.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v1_ikona.png` w miejsce `kosmetyki/mountskin_warg_bone`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian (kolory #E8DCC0 i #4A3628 pasują).

## Wersje
- v1a: żebra zamknięte w klatkę wokół zadu, końce zagięte do ud. v1b: żebra rozłożone i podniesione. Z kamery gracza v1a czyta się
  jak klatka żebrowa i zajmuje więcej miejsca, v1b jak rogi albo skrzydła: wybrany v1a.
- v1: pięć par żeber (jedno ułamane), kręgi, ścięgna, czaszka rogatego zwierzęcia na czole, trzy rzędy kości na barkach, sznury zębów
  i rzeźbionych krążków. Bez ludzkich czaszek, krwi i ran.

## Baza warga (dla zestawów: łupieżca, mróz, cień)
- Wspólne: siodło z tybinkami, popręg, strzemiona pod stopy jeźdźca (biodra 22 stopnie), kołnierz i fartuch na barki, pomiary.
  Czerwona uprząż jest namalowana na ciele warga, więc te cztery skóry muszą ją zakrywać w każdym zestawie. Zasady: README, „Warg sets”.
- `lew_board.py`: styl, siodło i kadry można podać w ustawieniach zestawu; domyślne wartości lwa bez zmian.

## Uwagi
- 9550 trójkątów w GLB (limit 10 000). 18 póz, dwaj jeźdźcy, trzy peleryny: `v1_pomiary.json`.
- Peleryny `zelazny_lord` i `wladca_nocy`: żadnego przecięcia w 18 pozach. `straznik_lasu` wchodzi w siodło, nasady żeber i sam zad
  zwierzęcia (jak u lwa); w galopie widać przez niego tylny łęk.
- Sierść: do 0,26 studa pod popręgiem (koniec czerwonego paska, zakryty tybinką) i pod owijkami żeber; dwie próbki na łuskach barku 0,19.
- W skrajnych klatkach galopu kości barku dotykają strzemienia i buta (do 0,12 studa).
- Czerwień starej uprzęży: 1,3-2,5% punktów widocznych.
- Nie sprawdzone w Studio.
