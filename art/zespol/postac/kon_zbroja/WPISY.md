# postac.kon_zbroja: wpięcie w grę

Wersja: v10. Kosmetyk `mountskin_dragonslayer` („Barwy Pogromcy Smoka”, wierzchowiec `mount_horse`).
Źródło: `tools/mountgear/kon_pogromca.py --variant v10` (wspólna baza siodła: `tools/mountgear/kon_baza.py`). Pliki: `/mnt/project-files/zespol/postac/R11/kon_zbroja/`.
Kod gry się nie zmienia: nazwa modelu, kości i materiał są takie, jakich oczekuje `Util/MountGear`.

## Co importuje właściciel (Studio)
1. Usunąć (albo przenieść na bok) stary model `ReplicatedStorage.Assets.MountGear.gear_mountskin_dragonslayer`.
2. File > Import 3D: `v10_gear_mountskin_dragonslayer.glb`, ustawienia jak przy poprzednich rzędach. Skala bez zmian (1 = stud).
3. Model przenieść do `ReplicatedStorage.Assets.MountGear`, nazwa dokładnie `gear_mountskin_dragonslayer`.
4. Mapy są w pliku GLB. Gdy import ich nie założy, na siatkę dać SurfaceAppearance: ColorMap `v10_atlas.png`,
   NormalMap `v10_normal.png`; `v10_mr.png` ma szorstkość w kanale G i metal w B (rozdzielić na dwa obrazy).
5. Ikona szafy: `v10_ikona.png` w miejsce klucza `kosmetyki/mountskin_dragonslayer`.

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
- v7 (po ocenie 4,2): popręg obiega brzuch (obie połowy do 184°, zakładka) i leży na skórze także w galopie; fartuch z przetarciem od
  buta, łatą, trzema nitami i ciemniejszym dołem, malowany osobno dla każdego rzędu (`lay_skirt`, README); ogniwa łańcucha z jasną
  krawędzią i ciemnym środkiem, koniec leży na boku; łuski na zadzie bez czarnych drzazg; stopka 0,01 niżej i 0,05 do przodu.

- v8 (po ocenie 4,2): zamiast skórzanego fartucha boczna płyta ze stali z oknem z łuski (jak na napierśniku), wisząca na ciemnej skórze
  i spięta paskiem z popręgiem; pasek strzemienia obejmuje szczyt kabłąka i liczy się od `BALL`; trójkąt za stopką zszedł w cień;
  łęki ze szwem wzdłuż ramy i przetarciem na szczycie (atlas).
- v9 (po ocenie 4,0): boczna płyta i strzemię wyglądały jak wiadro z pałąkiem. Płyta jest teraz tarczą zakończoną szpicem: dół w kształcie V
  (szpic 0,13 niżej, końce 0,08 wyżej) schodzi do boku konia, góra wznosi się ku popręgowi aż pod tybinkę, środkiem biegnie stalowe żebro.
  Stopka 0,03 wyżej i cieńsza, kabłąk 0,04 do przodu. Kształt w stałych `PLATE_*` w `kon_baza.py`.
- v10 (po ocenie 4,0): poprawki wspólnej bazy przed następnymi rzędami. Między stopką a płytą nie ma już ciemnego klocka: płyta sięga
  0,10 wyżej, skóra nad nią to wąskie pasy z jasnym brzegiem i szwem, płyta wisi na dwóch nitowanych paskach. Strzemię idzie za stopą
  jeźdźca (kości Root + Spine_1), kabłąk szerszy o 0,04 na stronę, pasek omija goleń. Tylny górny róg płyty schowany pod tybinkę.
  Kolce na zadzie: na przemian długie i krótkie, każdy pod innym kątem. Wygląd płyty wybiera się jednym wywołaniem `flank_plate`
  (okno, wypełnienie, żebro); przykłady w `v10_warianty_plyty.png`.

## Uwagi
- Oryginalna siatka konia zostaje w środku. Widać nadal ogłowie i wodze. Stare strzemiona zakrywa boczna płyta: widać 0% ich punktów w
  staniu, do 1,5% w kłusie (limit 2%; v9: 0,5%, z jeźdźcem w siodle nadal 0,5%) i do 3,2% w galopie (limit 6%; v9: 3,2%).
- Pomiar w 18 pozach, dwaj jeźdźcy, `v10_pomiary.json`: koń wychodzi przez rząd najwyżej o 0,027 studa. Rząd: 9876 trójkątów (limit 10000; v9: 9852).
- Strzemię przecina but: 352 ściany w sumie po 18 pozach i obu jeźdźcach (v9: 1118); najgorsza klatka 33 (v9: 79), w staniu 0.
- Popręg: w galopie skóra konia nadgryza miejscami jego tylny brzeg pod brzuchem (widać tylko z kamery poniżej konia).
- Napierśnik dotyka butów: 0 punktów w staniu i kłusie, 1–2 punkty w galop6 (obaj jeźdźcy) i 1 w galop7 (Tropiciel).
- Peleryna Żelaznego Lorda: kolce 0 ścian; łuski 0–9 ścian w staniu i kłusie (v5: 33–44), 0 w galopie.
- **Do poprawy po stronie stroju `zelazny_lord`, nie rzędu:** czerwone strzępy przy kryzie to przód szaty tego stroju. Sięga na kark konia
  i wychodzi między płytami kryzy (247–395 punktów kryzy w szacie i 191–355 w kolczudze, w każdej pozie). Szata w siodle powinna się
  rozchodzić na boki albo kończyć nad udami. U Tropiciela strzępów nie ma.
- Uda i cholewy jeźdźca nadal wchodzą w siodło i bok kryzy przy szyi (koń jest szerszy niż rozstaw nóg jeźdźca).
- Białe okruchy przy lewej krawędzi peleryny Żelaznego Lorda (kamera zza pleców) to prześwietlony brzeg samej peleryny: są też
  w renderze bez rzędu. Do poprawy w stroju `zelazny_lord`, nie tutaj.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
