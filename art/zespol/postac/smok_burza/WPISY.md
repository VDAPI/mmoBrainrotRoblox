# postac.smok_burza (Smok Burzy): wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_drake_storm` („Smok Burzy”, wierzchowiec `mount_vaelgrath`, 900 Odłamków, bez zmian).
Źródło: `tools/mountgear/smok_burza.py --variant v2` na bazie smoka `smok_baza.py` (opis: `tools/mountgear/README.md`, „Drake sets”, punkty 16–17).
Pliki: `/mnt/project-files/zespol/postac/R24/smok_burza/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_drake_storm`.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_drake_storm.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_drake_storm.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_drake_storm`: iskry przenieść z siedziska na zad, między piorunochrony:
  `{ bone = "tripo::Spine_2", kind = "sparkle", ... }` → `{ bone = "tripo::Spine_0", kind = "sparkle", ... }`.
  Spine_2 leży pod jeźdźcem (z -0,21), Spine_0 za siodłem (z 1,09), na wysokości obu prętów. Kolor i rodzaj bez zmian.
  Światło na `tripo::Head_2` zostaje (naczółek z początkiem błyskawicy). Nowych świateł i cząsteczek nie ma.
- Id, cena, nazwa i barwy bez zmian.

## Świecenie
- Mapa `gear_mountskin_drake_storm_swiecenie.png` (kolor × maska, siła 1): błyskawica 0,6, kule na prętach i szkło na piersi 0,85, klosze izolatorów 0,1.
  W dzień błyskawica czyta się też bez niej (jasny cyjan na prawie czarnym). Za słabo w nocy: podnieść tylko `EmissiveStrength`.

## Wersje
- Zad jak ława chmur burzowych: cztery szerokie płyty (łupek i ciemny brąz na zmianę) i cztery na ogonie, w każdej wykute zwoje chmur. Przez całość jedna rozgałęziona błyskawica:
  od naczółka, przez kark i tylny łęk, po koniec ogona, więc widać ją też spod najdłuższej peleryny. Na zadzie dwa mosiężne piorunochrony (izolatory ze szkła, zwój miedzi, kula, kolec).
- Osobnej planszy v1a / v1b nie ma: szkice szły po kolei w jednym kierunku (szeroka błyskawica wyglądała jak postać z nogami, pręty przy samym zadzie wchodziły w peleryny).

## Uwagi
- Peleryny (trójkąty rzędu, które przecinają pelerynę): Żelazny Lord 0 w każdej pozie. Władca Nocy: stanie 38, kłus 18–36, galop 0; w spoczynku od tyłu nic nie wystaje.
  Strażnik Lasu 99–161: jego peleryna wchodzi w sam grzbiet smoka (52–76 bez rzędu), każda osłona zadu ją przecina. Piorunochrony: 0 u Żelaznego Lorda i Władcy Nocy,
  u Strażnika najwyżej 3 trójkąty (drut) w pięciu pozach.
- Na środku zadu widać czubki kolców smoka (do 0,06 studa), w galopie udo wychodzi na chwilę przez podarte płótno; z kamery gracza niewidoczne.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
