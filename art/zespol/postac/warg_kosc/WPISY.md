# postac.warg_kosc: wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_warg_bone` („Kościany Warg”, wierzchowiec `mount_grimrok`, 700 odłamków).
Źródło: `tools/mountgear/warg_kosc.py --variant v2` na nowej wspólnej bazie warga `warg_baza.py`; plansze i pomiary: `lew_board.py`.
Pliki: `/mnt/project-files/zespol/postac/R19/warg_kosc/`. Kod gry się nie zmienia.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_warg_bone` (zastępuje stary model).

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_warg_bone.glb` (zastępuje stary), jeśli właściciel chce go w publicznym repo.
- Ikona: `v2_ikona.png` w miejsce `kosmetyki/mountskin_warg_bone`: `tools/icons/import_ui.py --only kosmetyki`
  (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`: bez zmian (kolory #E8DCC0 i #4A3628 pasują).

## Wersje
- v1a: żebra zamknięte w klatkę wokół zadu, końce zagięte do ud. v1b: żebra rozłożone i podniesione. Z kamery gracza v1a czyta się
  jak klatka żebrowa i zajmuje więcej miejsca, v1b jak rogi albo skrzydła: wybrany v1a.
- v1: pięć par żeber (jedno ułamane), kręgi, ścięgna, czaszka rogatego zwierzęcia na czole, trzy rzędy kości na barkach, sznury zębów
  i rzeźbionych krążków. Bez ludzkich czaszek, krwi i ran.

- v2 (poprawki po ocenie v1):
  - strzemię to zamknięty kabłąk z ciemnego rogu z dwoma równymi ramionami, pod przodem stopy; od kości barku co najmniej 0,09 studa
    w każdej z 18 póz (v1: 0,000-0,043);
  - kości barku wiszą na pasie idącym za łukiem barku, końce pasa schowane pod skórą; długości różne o 5-15%, na każdym boku jedna
    kość zgubiona i dwie ułamane; tył rzędu idzie z ciałem, przód z łapą, więc rzędy się rozchylają zamiast obracać jak deska;
  - siedzisko z zawiniętą krawędzią (grubość 0,068) i zaokrąglonym przodem, czaszka na tybince 0,2 dalej do przodu, przed nią
    przeszyty panel wytarty łydką; na skórach ziarno zamiast rozmytych plam;
  - fartuch dłuższy w dół i 0,23 studa dalej pod siodło; popręg szerszy z przodu, z rzędami nad krawędziami starego paska;
  - żebra: końce zawinięte do środka, przednie o 1/3 grubsze.

## Baza warga (dla zestawów: łupieżca, mróz, cień)
- Wspólne: siodło z tybinkami, popręg, strzemiona pod stopy jeźdźca (biodra 22 stopnie), kołnierz i fartuch na barki, pomiary.
  Czerwona uprząż jest namalowana na ciele warga, więc te cztery skóry muszą ją zakrywać w każdym zestawie. Zasady: README, „Warg sets”.
- `lew_board.py`: styl, siodło i kadry można podać w ustawieniach zestawu; domyślne wartości lwa bez zmian.

## Uwagi
- 9612 z 10000 trójkątów. Pomiary (18 póz, dwóch jeźdźców, trzy peleryny): `v2_pomiary.json`. Nie sprawdzone w Studio.
- Peleryny Żelaznego Lorda i Władcy Nocy nie przecinają siodła ani żeber; płaszcz Strażnika Lasu przecina siodło i nasady żeber
  we wszystkich pozach (jak w v1).
- Sierść wychodzi przez popręg najwyżej 0,035 studa (v1: 0,26), poza galop1: złożone przedramię przecina go na 0,275 od wewnątrz łapy,
  widać to tylko od spodu. Owijki żeber wchodzą w sierść do 0,30 (jak w v1).
- W galopie kości barku dotykają buta jeźdźca (do 0,12), a skóra za sprzączką strzemienia marszczy się w galop1 i galop6.
- Czerwona uprząż: widać 1,1-1,8% (v1: 1,3-2,5%). Rozpiętość z żebrami 3,99 studa.
