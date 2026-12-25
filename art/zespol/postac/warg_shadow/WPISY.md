# postac.warg_shadow: wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_warg_shadow` („Cienisty Warg”, wierzchowiec `mount_grimrok`, 900 odłamków).
Źródło: `tools/mountgear/warg_cien.py --variant v2` na bazie `warg_baza.py`. Rendery i pomiary: `/mnt/project-files/zespol/postac/R21/warg_shadow/`.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_warg_shadow` (zastępuje stary model).

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_warg_shadow.glb` jest już nowy na tej gałęzi (stary w historii gita).
- Ikona `v2_ikona.png` (512 px, obok tego pliku) w miejsce `kosmetyki/mountskin_warg_shadow`: nowe pole `_b` w arkuszu sklepu i wpis
  w `REDRAWN` (`Logic/UiArt.luau`), jak przy Kościanym Wargu.
- `src/shared/Data/Cosmetics.luau`: bez zmian. Efekt `wisp` na `tripo::Spine_1` zostaje: kość istnieje w rzędzie; nic nie oglądane w Studio.
- `docs/PROGRESS.md`, `docs/SESJE.md`, `docs/zespol/postac/KARTA.md`: wpis jak dla `postac.warg_kosc`.

## Świecenie
Jak w innych rzędach: jasny kolor w atlasie, bez metalu i bez cienia z wypału; rząd to jedna siatka, więc nie ma w nim części Neon.
`v2_emisja.png` to maska świecących miejsc, gdyby integrator chciał jej użyć w `SurfaceAppearance`. Rendery pokazują wygląd bez niej.

## Wersje
- v1: sam półksiężyc, trzy ostrza na bok, jeden welon, runy.
- odrzucone po drodze: srebrne promienie na grzbiecie księżyca (z kamery wyglądały jak żebra albo kolce).
- v2: szerszy księżyc z jasną wewnętrzną połową i srebrnymi obręczami, postrzępione wstęgi na rogach, dłuższe ostrza odchodzące do tyłu,
  welon z dwóch warstw, skóra pod nimi (zakrywa czerwień za siodłem), zachodzące na siebie naramienniki, wilk na półksiężycu na tybince.

## Uwagi
- 7864 z 10000 trójkątów, rozpiętość 4,46 studa (Kościany Warg 3,99).
- 18 póz (stanie, 6 kłusa, 10 galopu, spoczynek); osobnego stępa narzędzie nie ma. Peleryny Żelaznego Lorda i Władcy Nocy: 0 przecięć.
  Płaszcz Strażnika Lasu przecina siodło, księżyc i ostrza we wszystkich pozach (tak samo jest z rzędem Kościanego Warga).
- Naramiennik od strzemienia najmniej 0,25 studa (Kościany Warg 0,09). But dotyka naramiennika w 1 punkcie w galop3 i galop8.
- Poły kaftana jeźdźca dotykają nasady przedniego ostrza w galop0, 4 i 5. Sierść wchodzi miejscami w zapinki i nasady ostrzy (do 0,30, pod spodem).
- Fałda skóry za sprzączką w galop1 i 6 pochodzi z bazy, bez zmian. Czerwona uprząż: widać 1,2-2,0%.
