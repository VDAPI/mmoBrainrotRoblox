# postac.kon_zbroja: wpięcie w grę

Wersja: v6. Kosmetyk `mountskin_dragonslayer` („Barwy Pogromcy Smoka”, wierzchowiec `mount_horse`).
Źródło: `tools/mountgear/kon_pogromca.py --variant v6` (wspólna baza siodła: `tools/mountgear/kon_baza.py`). Pliki: `/mnt/project-files/zespol/postac/R11/kon_zbroja/`.
Kod gry się nie zmienia: nazwa modelu, kości i materiał są takie, jakich oczekuje `Util/MountGear`.

## Co importuje właściciel (Studio)
1. Usunąć (albo przenieść na bok) stary model `ReplicatedStorage.Assets.MountGear.gear_mountskin_dragonslayer`.
2. File > Import 3D: `gear_mountskin_dragonslayer.glb`, ustawienia jak przy poprzednich rzędach. Skala bez zmian (1 = stud).
3. Model przenieść do `ReplicatedStorage.Assets.MountGear`, nazwa dokładnie `gear_mountskin_dragonslayer`.
4. Mapy są w pliku GLB. Gdy import ich nie założy, na siatkę dać SurfaceAppearance: ColorMap `v6_atlas.png`,
   NormalMap `v6_normal.png`; `v6_mr.png` ma szorstkość w kanale G i metal w B (rozdzielić na dwa obrazy).
5. Ikona szafy: `v6_ikona.png` w miejsce klucza `kosmetyki/mountskin_dragonslayer`.

## Co robi integrator (repo)
- Skopiować GLB do `art/mounts/gear/gear_mountskin_dragonslayer.glb` (zastępuje stary, 17 893 trójkąty).
- Ikona: `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_dragonslayer`: `color2` z „#9FD8F5” na „#2C4A38” (błękitnej derki
  już nie ma, dominuje butelkowa zieleń łuski). `color` „#8E949C” zostaje. Potem `npm run data` w `wiki/`.
- Opis kosmetyku, jeśli wspomina włócznię albo błękitny kropierz: bez włóczni, z łuską i złamanym rogiem.

## Wersje
- v1a / v1b: płaszcz z łusek albo zad w płytach; wybrany v1a. v2: równy układ łusek.
- v3 (po ocenie 3,8): kryza ze skrzydłami i kolcami, które wystają zza jeźdźca; krótsze, tępe łuski z jasnym brzegiem;
  siodło zakrywa w całości siodło konia; napierśnik z trzech płyt; granatowe, przypalone podszycie; łańcuch z ogniw.
  Wzór konstrukcji dla następnych rzędów: `tools/mountgear/README.md`, „How a set is built”.
- v4 (po cofnięciu v3): miejsce na stopę w napierśniku, strzemiona pod podeszwą przypięte do siodła, skórzany fartuch
  zakrywa oryginalne strzemiona konia, skrzydła kryzy z cienkiej blachy z tulejami pod kolcami, rozpiętość 3,58 studa.
- v5 (po ocenie 4,0): strzemię na szerokość buta; fartuch jako nieruchoma kieszeń pod tybinką (nie gniecie się w galopie);
  kolce grzbietu położone pod peleryną; dwie dolne płyty kryzy podcięte nad udem; tybinka z tłoczonym smokiem, przetarciem
  pod łydką i jaśniejszym brzegiem; siodło, strzemiona, fartuch i popręg wydzielone do `kon_baza.py` dla następnych rzędów.
- v6 (po ocenie 4,2): wewnętrzne ramię strzemienia wygięte o 0,09 studa na zewnątrz (wcześniej tkwiło w łopatce konia) i dochodzi
  do stopki; fartuch przechodzi spod tybinki pod podeszwę łagodnym barkiem, bez kantu; łuski pod peleryną położone; łańcuch
  z ciemnego, matowego żelaza o 0,04 studa bliżej boku; łęki od środka pikowane (sam atlas). Nowa plansza `v6_przebicia.png`.

## Uwagi
- Oryginalna siatka konia zostaje w środku. Widać nadal ogłowie i wodze. Stare strzemiona zakrywa fartuch: widać 0% ich punktów w
  staniu, do 2,1% w kłusie i do 5,4% w galopie (limit 6%), głównie nisko pod brzuchem.
- Pomiar w 18 pozach, dwaj jeźdźcy, `v6_pomiary.json`: koń wychodzi przez rząd najwyżej o 0,04 studa. Rząd: 9890 trójkątów.
- Napierśnik dotyka butów: 0 punktów w staniu i kłusie, 1–2 punkty w galop6 (obaj jeźdźcy) i 1 w galop7 (Tropiciel).
- Peleryna Żelaznego Lorda: kolce 0 ścian; łuski 0–9 ścian w staniu i kłusie (v5: 33–44), 0 w galopie.
- Kryza wchodzi w strój Żelaznego Lorda: 247–395 punktów w szacie i 191–355 w kolczudze, w każdej pozie (szata sięga na kark konia, a kryza tam leży).
  Większość jest schowana pod szatą; z przodu szata wychodzi między płytami. U Tropiciela tego nie ma (tylko uda, do 96 punktów).
- Uda i cholewy jeźdźca nadal wchodzą w siodło i bok kryzy przy szyi (koń jest szerszy niż rozstaw nóg jeźdźca).
- Białe okruchy przy lewej krawędzi peleryny Żelaznego Lorda (kamera zza pleców) to prześwietlony brzeg samej peleryny: są też
  w renderze bez rzędu. Do poprawy w stroju `zelazny_lord`, nie tutaj.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
