# postac.lew_wojna: wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_lion_war` („Lew Wojenny”, wierzchowiec `mount_azgor`, 700 odłamków).
Źródło: `tools/mountgear/lew_wojna.py --variant v2` na wspólnej bazie lwa `lew_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R19/lew_wojna/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_lion_war` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_lion_war.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v2_ikona.png` w miejsce `kosmetyki/mountskin_lion_war`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian, kolory (#8E1B1B, #B9BEC6) już pasują.

## Wersje
- v1a: dwa proporce lecące do tyłu od mocno wychylonych lanc. v1b: krótkie złamane lance z poprzeczką, sukno wisi przodem do kamery.
  Z kamery gracza v1a to dwa ciemne strzępy i 6,6 studa szerokości, v1b to dwa czytelne czerwone prostokąty ze znakiem: wybrany v1b.
- v1: v1b z większymi chorągwiami (blada pęknięta wieża oblężnicza), lance bliżej siodła, mniejsze i spokojniejsze wgniecenia stali.
  Grzbiet z pięciu zachodzących blach z tępymi kolcami, kolczasta obroża z dziewięciu ogniw wokół grzywy, dwublachowy napierśnik,
  prawy naramiennik z innej zbroi (skośny, zszyty klamrami, z nitowaną łatą), jedna stal w całym zestawie (slot `warsteel`).
- Czerwień jest tylko na suknie, nigdy na stali; brzegi osmalone na czarno (moderacja: nic nie może wyglądać jak krew).

- v2 (po ocenie v1: 3,8):
  - lance: prawdziwe złamanie, 6 i 5 nierównych drzazg (do ok. 0,4 studa), jasne surowe drewno w środku, jedna krótsza o ok. 0,35;
  - mocowanie: kute gniazdo z dwiema opaskami, ramię z czarnego żelaza 1,7 raza grubsze, ukośny zastrzał na blachę zadu (góra jedzie
    z siodłem, dół z zadem). Z 35 studów od tyłu widać ciemne ramię między lwem a chorągwią;
  - czerwień: atlas ok. #702020, w świetle wychodzi matowy karmazyn; spalony brzeg to szarobrązowa sadza z ostrą granicą, bez
    przejść w ciemną czerwień; strzępy pod suknem szare;
  - grzbiet: trzy wgniecenia w siatce i w malunku, odgięty róg czwartej blachy, ułamany kolec, każda blacha inaczej szeroka i krzywa;
  - obroża 0,23 bliżej głowy i ciaśniej, pod nią pikowany skórzany podkład aż na włosy; jeden kolec ułamany, dwa zgięte;
  - naczółek nad brwiami o 28% szerszy, z niego skórzany pasek za okiem w grzywę;
  - drzewce przy wewnętrznej ćwiartce chorągwi: nie zasłania znaku od przodu, poprzeczkę trzyma linka;
  - derka: przednie rogi cofnięte, przebicie 0,224 w `galop4` znikło.

## Zmiany we wspólnych plikach
- `lew_board.py`: część `Choragwie` liczona w odstępie od peleryn. `lew_baza.py`, `lew_pustynny.py`, `lew_slonce.py`: bez zmian, geometria
  obu zestawów identyczna.
- v2 zmienia tylko `lew_wojna.py` i `README.md`; po scaleniu ze słonecznym v3 geometria pustynnego i słonecznego sprawdzona sumą
  kontrolną po dopasowaniu we wszystkich pozach: identyczna.
- `lew_wojna.py` dziedziczy po `SunLion` (popręg, dopasowanie naramiennika, `flap_low`): po zmianie `lew_slonce.py` puścić `--only measure`.

## Uwagi
- 9846 trójkątów w GLB (limit 10 000), rozpiętość 5,77 studa (v1: 5,94). 18 póz, dwaj jeźdźcy: `v2_pomiary.json`.
- Chorągwie, lance i mocowania nie dotykają żadnej z trzech peleryn w żadnej pozie: najbliżej 0,11 (`straznik_lasu`, `wladca_nocy`),
  0,44 (`zelazny_lord`). Bliżej ciała się nie da: `straznik_lasu` sięga |x| 1,8, a `wladca_nocy` zahacza o gniazdo; stąd tylko
  ok. 0,09 studa do środka na stronę zamiast 0,2-0,3.
- Kolce grzbietu wchodzą w płaszcz `straznik_lasu`, jak zad i siodło we wszystkich zestawach lwa.
- Sierść przez blachy: najwyżej 0,045; zostaje mijająca nagolennik druga łapa (`galop3`).
- Pojedyncze kosmyki grzywy wychodzą przez skórzany podkład obroży (włosy, nie błąd siatki).
- Chorągwie są sztywne (jadą z siodłem), nie falują. Dwie strony sukna 0,022 od siebie: w Studio sprawdzić, czy nie migoczą z daleka.
- Plansze galopu, jeźdźca i peleryn renderowane z mniejszą liczbą próbek (`--fast`). Nie sprawdzone w Studio.
