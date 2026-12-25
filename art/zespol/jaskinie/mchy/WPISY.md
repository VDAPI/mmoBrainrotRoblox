# jaskinie.mchy v2: wpisy do integracji

## Zmiany v2 (po krytyku)
- Własne znaki szamanów (kieł, oko, spirala, romb w rombie) zamiast run; kokony bez nóg; stojaki z poprzeczką usunięte (włócznie oparte
  o palisadę); wodospad z jednej ciągłej, wygiętej wstęgi z pianą i mgłą; ogień z postrzępionych języków; trzy kształty grzybów; nierówne
  zęby totemów; poszarpane zasłony mchu.
- Ciepłe punkty: `scouts` (obóz zwiadowców przy jeziorze), `lantern` (porzucona latarnia: sale 1, 2, 5, 6), `bowls` (kaganki przy kręgu).
- Bez odbić lustrzanych (0 ujemnych skal); drugi układ grzybów `shrooms_02` zamiast odbitego.
- 420 ustawionych siatek (było 770), z tego 99 w ozdobach `"lod": "fine"`; najwyżej 7 siatek na model.

## Pliki
- `build.py` (bpy) → 18 GLB `cave_moss_<co>_01.glb` (i `shrooms_02`); `place.py <view.json>` → `place.json`; `light.json`.
- `place.json`: skały mają `paint` (paleta `mech` z `skaly/palety.json`, zestaw v2); podgląd wymaga `caveview.py` z polem `paint`
  (gałąź skał, tu nie commitowany).
- `"lod": "fine"` (`stars`, `carpet`, `wall`): niska grafika nie stawia ich wcale.
- Modele wiszące (`curtain`, `stars`, `cocoons`, `cave_rock_hang_*`) mają początek **na stropie** (`p.y` = najwyższy punkt stropu pod
  nasadą; `stars` = strop w środku). Korzenie mchu zaczynają się 1,6 st. nad tym punktem.

## Teren: `CaveShapes.byMap.meadows_cave` (zmienione w tej gałęzi)
- podłoga `Ground`, ściany `Slate`, bez mchu z szumu; mech = 12 krętych pasów `paint` + model `carpet` (poszarpany, 0,4 st. wysokości);
- większe jezioro i nisza, 5 półek skalnych (`terrace`) przy ścianach sal 2, 6, 7, wyższe stropy sal 3–7. Nowe cechy są na końcu listy, bo
  numer niszy w liście jest jej ziarnem szumu.
- **Trzeba odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (plik spoza briefu, więc nie ruszany).
  Do tego czasu pada jeden test („matches the frozen shapes”). Sprawdzone na kopii: po odświeżeniu zmienia się tylko wpis `meadows_cave` i 59/59 przechodzi.

## Światło
`light.json` → nowe wartości `LIGHT.caveMoss` i kolory terenu mapy (Slate, Rock, Ground, LeafyGrass, Salt). Mieści się w granicach testu.

## Co zastępuje które buildy (`CaveDress/Moss`)
| Nowe | Zamiast |
|---|---|
| waterfall, shrooms, shrooms_02, shroomlets | GrottoShore (kolumna wody, grzyby) |
| scouts | GrottoFire |
| avenue (sala 2, 4, 8) | GoblinTent_*, BarracksDrum, BannerAvenue |
| bearden | BearDen |
| camp | Barracks_1–4 |
| web, cocoons | QueenWeb, QueenAltar, QueenThreads, SpiderHall, GoblinBarricade |
| shrine | ShamanShrine, ShrineMarks |
| wall, curtain, stars, carpet | MossGlow_*, TunnelMarks, MossWarningTotem |

Zostają: MossEntrance (wodna zasłona wyjścia), GoblinMaw i brama, OreVeins, RoomTorch, życie (`Kit.life`: świetliki, krople, nietoperze, pająki).
Sekret W21 z QueenAltar (mroźny amulet, `laki.md` 4.5) ma nowy model `amulet` pod siecią w sali 5 (201,5; −261); część `frost`: tag `glow`.

## Kolizje
- Pełne (Hull/Box): skały, trzony grzybów, pień, palisada, namioty, bębny, kamienie kręgu, totemy, cokół.
- Bez kolizji: kapelusze, `wall`, `curtain`, `stars`, `carpet`, `cocoons`, `web`, woda, sztandary, płomienie, paprocie.
- Woda (`water`, `fall`, `foam`, `mist`): bez kolizji, tag `waterfall` tylko na `fall`, `foam` na pianie; sztandary (`red`): tag `flag`.

## Ryzyka
- 420 MeshPart w jaskini, 321 bez ozdób `fine`: limit `lowParts` 290 dla `meadows_cave` w `tests/PerfBudgets` trzeba podnieść albo na
  niskiej grafice schować też `cocoons` i część skał.
- Podgląd nie rysuje bramy bossa ani jej ramy: aleję w sali 8 (x 247–352) obejrzeć razem z bramą.

## Po zrzutach z gry (R05, gałąź `mchy-gra`)
- **Sala 6**: nowy model `elder` (grzyb 35 st. wysokości z korzeniami, półkami huby i młodymi grzybami) przy prawej ścianie, dwa światła,
  oraz `verge` ×3 (kamienie, paprocie, drobne grzyby u stóp ścian). Zdjęty jeden `wall`.
- **Sala 8**: aleja z z = ±25/27/29 na ±35/38/41, chorągwie z 22–23,5 na 16,4–17,4 st.; tkanina `red` / `red_d` z fałdami, dziurami,
  strzępami i błotem u dołu, bęben i kosz mniejsze.
- **Sala 2**: woda szersza o ok. 40 %, 7 st. bliżej, trzy jasne pasy (`foam`); model obrócony ku wejściu; `shrooms` przesunięte, `shrooms_02` z linii wzroku zdjęte.
- **Sala 4**: jeden obóz naprzeciw wejścia (skala 1,5, było 1,15), ognisko ok. 6 st. przed namiotami, bez kolizji. Pod wieżą przejście do
  żyły rudy, która stoi za palisadą. Drugi obóz zastąpiony przez `scouts`.
- **Sala 3**: karpa pnia jako bryła ziemi z grubymi, rozwidlonymi korzeniami.
- Grzyby: ciemny kapelusz z jaśniejszym, postrzępionym brzegiem, brodawki, blaszki na świecącym pasie, rowkowany trzon z mchem. `carpet`: pole
  szumu z postrzępionym, ciemnym brzegiem. `wall`: brązowe korzenie zamiast turkusowych rur.
- Wiszące modele 1,5 st. głębiej w stropie (`DEEP` w `place.py`).
- `CaveShapes.byMap.meadows_cave`: trzy nisze na końcu listy (wysoka zatoka nad `elder`, zatoka obozu); `tests/fixtures/caveShapes.luau` odświeżone.
- `DecorController`: pod ziemią czerwone kapelusze drobnicy są brązowe (`brownCap`); działa **we wszystkich jaskiniach**.
- Liczby: 428 siatek (333 bez `fine`), 58,4 tys. trójkątów, światła do 40 st.
- **Do importu**: `do_importu/cave_pack_moss_01.glb` od nowa (nowe `elder`, `verge`).

## Druga poprawka po krytyku (sale 2, 3, 4, 6)
- **Sala 2**: `waterfall` od nowa: skalna ściana 114 × 62 st. zamyka zatokę, woda ze szczeliny pod stropem trzema strumieniami (ok. 1 : 2 : 3)
  między żebrami skał, progi na różnych wysokościach; tony wody bliżej siebie. Tag `waterfall` ma tylko cienka struga `fall` z boku
  (`'moss:fall'` w `cave_models.py`). Poprzednio żadna część nie miała tagu. Strop nad jeziorem podniesiony dwiema niszami, jezioro bliżej wejścia.
- **Sala 3**: `bearden` naprzeciw wejścia, cały w kadrze (skala 1,25 / 1,5 / 1,55), ciemniejsze plastry; druga nisza przeniesiona za legowisko.
- **Pomarańczowe listwy to żyły rudy** (`OreVeins`, silnik, miejsca zbierania): zostają, oparte o głaz przy legowisku, przy `rock_boulders`
  i przy jeziorze w sali 2. Teren zmienił miejsca pięciu żył (sala 2, dwie w 3, 4, 5).
- **Sala 4**: zdjęta zasłona z świetlikami; `scouts` bliżej wejścia (żyła). **Sala 6**: stalaktyty terenu w promieniu 50 (było 64), żaden nad `elder`.
- Liczby: 425 siatek (330 bez `fine`), 58,9 tys. trójkątów, światła do 40 st. `tests/fixtures/caveShapes.luau` odświeżone.
- **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb` (zmienione `waterfall`, `bearden`).

## Trzecia poprawka po zrzutach (R06, gałąź `mchy-gra3`)
- **Tył siatki jest w grze niewidoczny** (Roblox rysuje jedną stronę trójkąta, Blender obie). Dlatego trzy strugi `waterfall`, piana i welon
  `web` nigdy nie były widać w grze (patrzyły w skałę), a płachty tylko od tyłu: eksport wyrzuca drugą ścianę na tych samych punktach.
  Poprawione tutaj; `sheet(..., flip=True)` odwraca, druga strona musi mieć własne punkty.
- **Totemy** (`avenue`): gruby pal, duża czaszka, rogi wygięte w górę, płachta związana trzema sznurami wzdłuż pala; bez belki. Bęben mniejszy.
  Znak kłów (też w `camp`) bez poziomej kreski.
- **Sala 8**: sześć stanowisk przy ścianach, od tunelu do bramy (z = 0) nic nie stoi; zasłona mchu zdjęta z osi.
- **Sala 2**: szerokie strugi, `fall` (tag `waterfall`) to teraz ostatni próg głównej strugi (6–11 st. zamiast 1), nowa siatka `sheen` (smugi
  światła na jeziorze, Neon), większa mgła i światło u podstawy.
- **Sala 6**: jedna wielka sieć (ok. 94 × 45 st.) naprzeciw wejścia, nisza z wyższym stropem (`CaveShapes`, ostatnia na liście); mniejsza sieć z boku.
- **Lampa sal** (`FILL` w `cave_models.py`) to jedna liczba na jaskinię: 1,1 → 0,66 dla sali 6; pozostałe sale dostają różnicę własnymi światłami
  (wpisy bez `glb` w `place.json`, zasięg 40).
- **`carpet`**: ok. 300 osobnych poduszek mchu z postrzępionym brzegiem (0,15–0,35 st.) zamiast jednej płyty.
- Liczby: 423 siatki (328 bez `fine`), 59,2 tys. trójkątów, światła do 40 st. (wypełnienie sal 60). `tests/fixtures/caveShapes.luau` odświeżone (tylko `meadows_cave`), żyły rudy bez zmian.
- **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb` (zmienione `avenue`, `camp`, `carpet`, `waterfall`, `web`).

### Po krytyku trzeciej poprawki (wieża w sali 4, sieci w salach 5 i 6)
- **`camp`**: wieża ma stromy dach dwuspadowy z deskowanym szczytem od frontu na dwóch słupach, jedną tarczę z lewej i postrzępioną płachtę bez
  znaku kłów z prawej; bez lampy i bez lampek girlandy przy dachu. Zdjęta też czerwona tarcza przy prawej nodze wieży.
- **`web`** (sale 5 i 6, ten sam model): zamiast czarnej elipsy postrzępiony lej wciągnięty w głąb, na lewo i powyżej środka, ze strzępami i nitkami
  w poprzek; w środku nie ma jasnego pierścienia. Turkusowe światła za siecią o połowę słabsze i przesunięte od leja (jedno boczne w sali 6: 1,1 → 0,8),
  połowa świecącego mchu zdjęta. Skrajne nici idą skosem w skałę i w ziemię, kokony wiszą na nitkach sieci, nie na pionowych sznurach.
- Liczby: 423 siatki (328 bez `fine`), 58,1 tys. trójkątów. **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb` (zmienione `camp`, `web`).

## Czwarta poprawka po zrzutach (R07, gałąź `mchy-r07`), tylko sala 2
- **Lampa przy totemach**: 2,2 → 1,4 i ok. 6 st. dalej od ściany (stała przy pochodni i wypalała na skale tarczę z twardym brzegiem).
- **`waterfall`**: ciemny trzon (`water`), średnie smugi `run` (nowa siatka), piana prawie tylko u stóp, brzegi postrzępione szumem, lampy ok. 15 % słabsze.
  Biały prostokąt u dołu to były wiązki `TownFx` na całym pudełku siatki `fall`: struga ma teraz ok. 3 st. szerokości zamiast 11,6.
- **`rock_hang` ×2**: własne kolory (`PAINT_HANG` w `place.py`, jak strop w grze) i 2 st. głębiej.
- **Podłoga**: trzy lampki sali stoją teraz między lampami wypełnienia gry (nie pod nimi), 5 st. niżej, 0,5 → 0,6. `Ground` w `light.json` #59564A
  (w grze było #504D3F) i ciemna darń `turf_d` #2C4227: te dwa kolory działają **w całej jaskini**.
- Liczby: 424 siatki (329 bez `fine`), 58,3 tys. trójkątów, światła do 40 st. **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb` (zmienione `waterfall`, `carpet`).
- R07, po drugiej ocenie: lampa przy totemach w Omszałej Grocie 1,4 → 1,8 (w pierwszej wersji 2,2), żeby obóz znów był ciepłym punktem sali.

## Piąta poprawka (R08, gałąź `mchy-r08`), tylko sala 2, strona naprzeciw wodospadu
- **Nowy model `home`** („Stary Kapelusz”): dom goblinów w grzybie 55 st. wysokości: drzwi pod hubą, galeria z drabiną i oświetlonym wejściem, okna, komin,
  obok mały dom. Stoi na (−126; −42) zamiast filara `rock_column_02`. Lampa domu to dawna miękka lampa tej strony sali (przestawiona, ciepła), świateł jest tyle samo.
  Kolizja z ręki (`BOXES`), dym z komina (`LIFE`), z tyłu brak ścian patrzących prosto w skałę (`lean_on_rock`).
- **`wall`** (wszystkie sale): 6 hub zamiast 9, każda wyrasta z korzenia, z grubym rantem (`cap2`, nowa siatka) i świecącym paskiem pod spodem. Mech i paprocie zwrócone do sali.
- Zdjęty model `shroomlets`; `shrooms`, `rock_hang` i jedna zasłona odsunięte od domu.
- `CaveShapes.byMap.meadows_cave`: dwie nisze na końcu listy (zatoka domu i wyższy strop przed nią); fixture odświeżony, żyły rudy i miejsca potworów bez zmian.
- Liczby: 436 siatek (329 bez `fine`), niecałe 60 tys. trójkątów (limit na styk), światła do 40 st. **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb`
  (nowe `home`, zmienione `wall`, brak `shroomlets`).

### Po krytyku piątej poprawki (sala 2)
- **`waterfall`**: trzy strumienie wyraźnie różnej szerokości (ok. 1 : 2 : 5), woda w trzech tonach wzdłuż spadku (`water` → nowa siatka `mid` → `run`)
  z długimi palcami zamiast prostych granic, gładsze brzegi, kilka cienkich nitek. Bez białych skrawków na progach; piana w nierównych kupkach u stóp,
  smug światła na jeziorze o dwie trzecie mniej i ciemniejszych.
- **`carpet`** (wszystkie sale): cztery zwarte kępy z jednej, nierównej skóry (najwyżej 0,45 st.) i ok. 30 luźnych kępek zamiast 300. W sali 2 cztery sztuki
  zamiast pięciu, 58–60 st. od środka; środek wolny.
- **`home`**: okna mają same pionowe pręty; słupki balustrady stoją obok drzwi balkonu (poręcz ze słupkiem dawała krzyż na świetle);
  drzwi małego domu bez poprzeczki. Blaszki kapelusza zaczynają się na jego brzegu (była szczelina).
- **`scouts`** (sale 2 i 4): włócznie leżą skosem na szałasie; stojąc, łączyły się z płytą kamiennej bramy w szubienicę.
- Oba `rock_hang` zdjęte z sali (odstawały od stropu), `shrooms` przy domu niższe (0,86), nie wchodzą w stożki stropu.
- Liczby: 428 siatek (324 bez `fine`), 58 274 trójkąty, światła do 40 st. **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb`
  (zmienione `waterfall`, `carpet`, `home`, `scouts`).

## Szósta poprawka (R09, gałąź `mchy-r09`): druga strona sal 1, 4, 5 i drobne w 8
- **Sala 1, nowy model `mouth`** za portalem wyjścia (−393; 0): dwa stare korzenie splecione w łuk, omszałe głazy, woda w nierównych strugach i wielki
  grzyb z rodziny „Starego Kapelusza”. Światło łuku 27 × 19 st. wolne. Siedem jasnych desek to było `MossEntrance` (płaskie tafle zasłony wodnej z
  silnika): zdjęte, pył i mgła przeszły na nowy model (`LIFE`). Łuk stoi za portalem, więc portal i jego napis zostają z przodu.
- **Sala 4, nowy model `watch`** (kierunek 207°): strażnica goblinów z bali (oświetlone drzwi, galeria wartownicza pod dachem ze skór, drabina), palisada
  wzdłuż ściany z lampionami na sznurze, tarcza strzelecka, skóra rozpięta do suszenia, ognisko. Zastępuje drugi szałas `scouts`; ten został tylko w sali 2.
- **Sala 5, nowy model `lair`** (kierunek 203°): spiżarnia pająka: jedwabny tunel przy ziemi, płachty rozpięte do stropu i ścian, owinięte zdobycze i
  jaja. Celowo nie jest to kolejna kopia `web` (byłaby czwarta). Kępa `wall` z tej ściany zdjęta, bez przenoszenia.
- **Sala 8**: siedem jasnych płytek to kły `GoblinMaw` nad bramą bossa (podgląd nie rysuje bramy, więc wyglądały na wiszące). Zostały po starej bramie,
  dzisiejsza ma własne kły i tarczę: zdjęte.
- **Czerwień**: `red` #64261F → #80602E (ochra), `red_d` #3A1C18 → #4C321E (rdzawy brąz). Dotyczy wszystkich modeli z tą tkaniną: `avenue` (sale 2, 4, 8),
  łaty i tarcze w `camp`, koc w `scouts`.
- **Trójkąty**: końce rur i bryły obrotowe cieńsze niż 0,13 st. kończą się punktem zamiast pierścienia z denkiem (`tube`, `lathe`), znaki trzech tylnych kamieni
  `shrine` tylko od strony sali, drobne grzybki w `verge` uproszczone. Dzięki temu trzy nowe modele zmieściły się bez zdejmowania czegoś dużego.
  Kształt modeli sali 2 bez widocznej zmiany.
- `CaveShapes.byMap.meadows_cave`: dwie nisze na końcu listy (zatoka strażnicy, zatoka spiżarni). Fixture i suma w `terrainprint` odświeżone. Jedna żyła żelaza w sali 4
  odsunęła się z terenem o 4 st. (−260 → −264; 188), pozostałe bez zmian.
- Liczby: 431 siatek (332 bez `fine`), 58 683 trójkąty, światła do 40 st., liczba świateł w salach 4 i 5 bez zmian lub mniejsza.
- **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb` (nowe `mouth`, `watch`, `lair`; zmienione prawie wszystkie pozostałe, więc cała paczka) i nowy
  `tools/studio/sort_imports.luau` (dwie siatki `mouth` rysowane z obu stron).

### Po zrzucie z gry (sala 2, czarne smugi) i drugiej ocenie
- **Przyczyna**: `wall` miał sześć cienkich pionowych korzeni w kolorze `bark_d` #2E251D, a `curtain` pnącza 0,2 st. i brody mchu w `moss_d` #294B30.
  `CaveModels.tone` jasności nie zabiera (przycina dopiero powyżej 0,48), więc zmienione są tylko modele i kolory.
- **`wall`** (sale 2, 3, 4, 5, 6, 7, 8): pięć korzeni zamiast sześciu, trzy główne ok. dwa razy grubsze, nowy kolor `root` #87693F. Wychodzą ze skały nad mchem, krzyżują się
  i kończą palcami na ziemi, całe przed mchem; huby z boku korzenia. Mech w dwóch jaśniejszych zieleniach (bez `moss_d`).
- **`curtain`** (sale 1, 2, 3, 7, 8): cztery pnącza zamiast sześciu, 0,5 → 0,1 st., oliwka `vine` #74803F; mech `moss_l`; nitki świetlików 0,06 st.
- **Kora w całej jaskini**: `bark` #4E3D2E → #654E36, `bark_d` #2E251D → #4C3B29. W `bearden` 10 grubszych korzeni zamiast 18 cienkich, wnęka ma własny ciemny kolor (`hole`),
  plastry idą razem ze słomą.
- **`mouth`** (sala 1): ziemia rośnie tam w lewo i chowała dół lewych strug; stoją bliżej, każda kończy się w ziemi rozbryzgiem na jej wysokości.
- **`cocoons`, `web`**: jeden ciągły oplot spiralą, jasny na ciemniejszym kokonie (jak w `lair`), zamiast odcinków pierścieni wyglądających jak oczy.
- Liczby: 431 siatek (332 bez `fine`), 59 033 trójkąty; światła i rozstawienie bez zmian. **Do importu od nowa**: `do_importu/cave_pack_moss_01.glb`
  (zmienione `wall`, `curtain`, `bearden`, `home`, `mouth`, `watch`, `shrine`, `cocoons`, `web`).
