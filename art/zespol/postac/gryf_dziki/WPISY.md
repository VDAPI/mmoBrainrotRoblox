# postac.gryf_dziki: Dziki Gryf, wpięcie w grę

Wersja: v1. Kosmetyk `mountskin_griffin_wild` („Dziki Gryf”, wierzchowiec `mount_royal`, 600 odłamków).
Źródło: `tools/mountgear/gryf_dziki.py --variant v1` na wspólnej bazie `gryf_baza.py` (baza, Złoty Gryf i Gryf Niebios bez zmian w plikach; `gryf_board.py` dostał tylko opcjonalny kadr ikony `icon_at`, `icon_size`).
Pliki: `/mnt/project-files/zespol/postac/R19/gryf_dziki/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_griffin_wild` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_griffin_wild.glb`, jeśli właściciel chce go w publicznym repo.
- Ikona: `v1_ikona.png` w miejsce `kosmetyki/mountskin_griffin_wild`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian, kolory „#B08A5A” / „#C8553D” pasują.

## Wersja v1
- v1a: poroże od grzbietu nad biodra i wachlarz piór przywiązany na biodrze. v1b: niski łuk piór wzdłuż tylnego brzegu futra.
  Wybrany v1a: z kamery gracza (35 studów, 35 stopni) wachlarze i poroże wystają po obu stronach peleryny; v1b ginie pod nią i pod skrzydłami.
- Trzy warstwy futra z kosmyków na zadzie, ciemne poroże z tyłu skrzydeł, po 9 piór na wachlarz, pęczki piór na zgięciu skrzydeł,
  malowany napierśnik ze skóry z pazurami na plecionym sznurze i rzeźbionym krążkiem kości, drewniany łęk z czerwonymi rogami, jeleń na klapie, spirala na osłonie barku,
  futro z rdzawym sznurem na pęcinach. Bez metalu: klamry i kołki z kości, strzemiona z drewna.
- Liść skóry pod osłoną barku jak w Gryfie Niebios, z odciętym tylnym górnym rogiem: najmniejszy odstęp od strzemienia 0,052 (było 0,024).

## Uwagi
- Poroże i pióra trzymają się zadu (`b_frame`), nie skrzydeł. Gra nie rusza dziś skrzydłami; pozy skrzydeł na planszy są próbne.
- Luźny koniec starego paska jest częścią siatki gryfa: ma kolor sierści, jak w Gryfie Niebios.
- Nie sprawdzone w Studio.
