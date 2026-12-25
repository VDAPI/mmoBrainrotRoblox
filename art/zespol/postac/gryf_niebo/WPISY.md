# postac.gryf_niebo: Gryf Niebios, wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_griffin_sky` („Gryf Niebios”, wierzchowiec `mount_royal`, 800).
Źródło: `tools/mountgear/gryf_niebo.py --variant v2` na wspólnej bazie gryfa `gryf_baza.py`; plansze i pomiary: `gryf_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R18/gryf_niebo/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_griffin_sky` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_griffin_sky.glb`, jeśli właściciel chce go w publicznym repo.
- Ikona: `v2_ikona.png` w miejsce `kosmetyki/mountskin_griffin_sky`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian, kolory „#2E6DB4” / „#E8EEF5” pasują.
- `gryf_baza.py`: malarze `lay_sheen`, `lay_vane`, `lay_enamel` mają kolor odblasku jako argument (domyślnie złoto), `limb` przeniesione z
  `gryf_zloty.py`. Złoty Gryf wychodzi taki sam, jego GLB nie trzeba wymieniać.

## Wersje
- v1a: proporce z ramion ramy przy biodrach, rozchylone na boki. v1b: proporce z samego łuku, przy ogonie.
  Wybrany v1a: z kamery gracza (35 studów, 35 stopni) oba proporce wystają poza zad i pelerynę; w v1b giną pod nią i na nogach.
- v1: proporce dłuższe (3 warstwy: błękit, biel, wąska wstęga), srebrna rama za siodłem na pikowanej poduszce z gwiazdami, listwa z czterema
  srebrnymi listkami na każdym skrzydle, półksiężyc z kryształem na pasku, pikowane osłony barków na liściu ze skóry, owijki na
  pęcinach, jerzyk na klapie i róża wiatrów na tylnym łęku.
- v2 (uwagi krytyka): pod naramiennikiem jeden sztywny liść skóry sięgający za poduszkę, idzie w połowie za nogą i zakrywa sierść, która w galopie
  składała się w strzępy; granatowa skóra przed siodłem ma spokojniejsze wagi. Tylny łęk niższy o 0,18 i prostszy, mniejsza róża wiatrów. Proporce
  błękitne do końca, biel tylko w lamówce. Jerzyk mniejszy i dalej od strzemienia. Listki skrzydeł większe o 25% i ciemniejsze. Luźny koniec
  starego paska jest częścią siatki gryfa, więc nie da się go skrócić: ma kolor sierści i nie rzuca się w oczy. 9005 trójkątów.
  Plansza `v2_galop_klatki.png`: wszystkie klatki galopu z obu stron.
- v2, `gryf_baza.py`: nowe parametry `GUSSET_K`, `STRAP_CUT`, `CANTLE`, `BOSS` z wartościami domyślnymi jak dotąd. Złoty Gryf: siatka i wagi
  porównane co do bitu, bez zmian.

## Uwagi
- Proporce trzymają się ramy (kości zadu), a ich końce idą w 45% za `Tail_1`: w galopie unoszą się razem z ogonem. Własnej symulacji nie mają.
- Gra nie rusza dziś skrzydłami gryfa; pozy skrzydeł na planszy są próbne.
- Nie sprawdzone w Studio.
