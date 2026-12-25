# postac.gryf_dziki: Dziki Gryf, wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_griffin_wild` („Dziki Gryf”, wierzchowiec `mount_royal`, 600 odłamków).
Źródło: `tools/mountgear/gryf_dziki.py --variant v2` na wspólnej bazie `gryf_baza.py` (baza, Złoty Gryf i Gryf Niebios bez zmian w plikach; `gryf_board.py` dostał tylko opcjonalny kadr ikony `icon_at`, `icon_size`).
Pliki: `/mnt/project-files/zespol/postac/R19/gryf_dziki/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_griffin_wild` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_griffin_wild.glb`, jeśli właściciel chce go w publicznym repo.
- Ikona: `v2_ikona.png` w miejsce `kosmetyki/mountskin_griffin_wild`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian, kolory „#B08A5A” / „#C8553D” pasują (czerwień piór na modelu jest od v2 ciemniejsza, rdzawa).

## Wersja v2 (zmiany względem v1)
- Futro na zadzie: malowane kępy z jaśniejszymi końcami zamiast smug (kontrast smug -40%), kosmyki długie na przemian i krótkie (±30%),
  po 2-3 w kępie, końce opadają wzdłuż uda; trzy krótkie kosmyki zakrywają czarną dziurę nad nasadą ogona.
- Luźny koniec paska w kolorze popręgu; ciemna skóra za barkiem sięga 0,1 dalej do tyłu i jest matowa (blade różowe plamy były jej połyskiem).
- Wachlarze obrócone o 25 stopni do tyłu, pióra co drugie wychylone o 9 stopni; poroże i odnogi grubsze o 30%.
- Dolna płyta barku idzie w 26% za nogą (było 50%) i w środku i z tyłu sięga 0,15 wyżej pod górną.
- Czerwień rdzawa: ciemniejsza i mniej nasycona. Jeleń mniejszy i bliżej zadu, cały widoczny za butem jeźdźca.

## Wersja v1
- v1a: poroże od grzbietu nad biodra i wachlarz piór przywiązany na biodrze. v1b: niski łuk piór wzdłuż tylnego brzegu futra.
  Wybrany v1a: z kamery gracza (35 studów, 35 stopni) wachlarze i poroże wystają po obu stronach peleryny; v1b ginie pod nią i pod skrzydłami.
- Trzy warstwy futra z kosmyków na zadzie, ciemne poroże z tyłu skrzydeł, po 9 piór na wachlarz, pęczki piór na zgięciu skrzydeł,
  malowany napierśnik ze skóry z pazurami na plecionym sznurze i rzeźbionym krążkiem kości, drewniany łęk z czerwonymi rogami, jeleń na klapie, spirala na osłonie barku,
  futro z rdzawym sznurem na pęcinach. Bez metalu: klamry i kołki z kości, strzemiona z drewna.
- Liść skóry pod osłoną barku jak w Gryfie Niebios, z odciętym tylnym górnym rogiem: najmniejszy odstęp od strzemienia 0,052 (było 0,024).

## Uwagi
- Poroże i pióra trzymają się zadu (`b_frame`), nie skrzydeł. Gra nie rusza dziś skrzydłami; pozy skrzydeł na planszy są próbne.
- Luźny koniec starego paska jest częścią siatki gryfa: od v2 ma kolor popręgu i buja się z łokciem; w galop1-4 przy samym węźle widać okruch granatu starego paska.
- Nie sprawdzone w Studio.
