# miasto.sala-chwaly v1: Plac Czempionów / Sala Chwały, wersje A i B

Notatka właściciela: „pomniki i sala chwały z rankingami są bardzo ciasne. Zrób ładniejszą tablicę i rozstaw posągi
szerzej, żeby to dobrze wyglądało”. Miejsce obok Areny wybiera i ustawia Producent; tutaj powstaje tylko model.

Budowa: `python3 art/zespol/miasto/sala-chwaly/build.py --variant A|B [--no-render] [--no-glb] [--samples 40]`
(bpy 5.3, wspólny `art/zespol/kit.py`, czyli ten sam kamień i brąz co Arena i koszary). Wynik: `vA.glb` / `vB.glb`
(Y w górę, 1 stud = 1 jednostka, jedna siatka na materiał o nazwie `<klucz koloru>__<materiał Roblox>`),
`vA.json` / `vB.json` (wszystkie miejsca gry poniżej, w układzie Blendera), rendery `v{A,B}_{1,2,3}.png`
(Cycles, widok Standard, 1280x800). Posągi do renderów są brane z `$STATUES` (domyślnie `/tmp/plac`), czyli
z `city_champion_<klasa>.glb` z paczki pvp. W modelach placu ich nie ma, bo są osobnymi modelami, tak jak dziś.

## Koncepcja gry bez zmian
8 cokołów (zachód = arena 1..4, wschód = turniej 1..4) i 2 pola tablic 12 x 6 x 1.24, przodem do -Y (1v1 z przodu,
3v3 z tyłu). `Logic/ChampionSquare` (statueSpot, classOf, bannerColor) i `World/ChampionSquare` działają bez zmian
w kodzie. Zmieniają się tylko dane w `Data/Town/Models/city_champions_01.luau`.

## Wymiary i budżet
| | A „Exedra” | B „Triumf” | limit (KARTA) |
|---|---|---|---|
| Obrys (x * y) | 54.8 x 45.1 (-27.4..27.4, -22..23.1) | 63.6 x 44 (-31.8..31.8, -22..22) | ok. 60 x 44 |
| Wysokość | 22.4 (proporce na attyce) | 29.4 (trofeum na łuku) | |
| Trójkąty | 19 154 | 13 886 | ≤ 20 000 (posągi osobno) |
| Światła punktowe | 5 | 6 | ≤ 6 |
| Tekstury | brak | brak | |

Posadzka placu leży na wysokości 0.8 nad ulicą (z = 0). Na krawędziach są dwa stopnie po 0.27: w A z przodu i z boków,
w B dookoła. Postać ma 5.5, cokół 5.34 (wierzch na z = 6.14), posąg ma 8–11.

## A „Exedra” (`vA.json`)
Otwarta, półkolista kolumnada o promieniu 22.5 wokół środka (0, -2.5): 18 kolumn toskańskich, belkowanie, dach
pulpitowy z łupka, tylna ściana z kamienną ławą i pilastrami. Cokoły stoją na okręgu o promieniu 17.5 co 29.5°,
czyli 9 studów od środka do środka (w v04 było ok. 6). Między cokołami jest 4.6 studa przejścia, za nimi idzie
krużganek. Za każdym posągiem wisi chorągiew w kolorze klasy. Na środku stoi Ogień Czempionów: brązowa misa ze
złotym brzegiem na kamiennym bębnie i trzystopniowym podwyższeniu, a w posadzce rozchodzą się od niego brązowe linie
w pierścieniu płyt. Z tyłu attyka z trofeum (tarcza i skrzyżowane miecze) oraz 4 proporce klas. Tablice to dwie
wolnostojące edykuły przy wejściu: stopnie, filary z brązowymi opaskami, pole w brązowej ramie ze złotymi rozetami,
złota listwa tytułu, belkowanie z ząbkami, fronton z godłem sali z przodu i z tyłu, łupkowy dach, akroteria,
2 proporce klas i 4 latarnie na żelaznych ramionach. Na placu są też 4 ławki zwrócone do Ognia, 2 niskie żywopłoty
przy końcach kolumnady i 2 donice z krzewami przy wejściu.

| Miejsce | p (Blender) | rot | top | tabliczka p |
|---|---|---|---|---|
| arena 1 | -16.44, -8.49, 0.8 | 110 | 6.14 | -14.99, -7.96, 4.65 |
| arena 2 | -17.26, 0.39, 0.8 | 80.5 | 6.14 | -15.73, 0.13, 4.65 |
| arena 3 | -13.6, 8.51, 0.8 | 51 | 6.14 | -12.4, 7.54, 4.65 |
| arena 4 | -6.41, 13.78, 0.8 | 21.5 | 6.14 | -5.85, 12.34, 4.65 |
| turniej 1 | 16.44, -8.49, 0.8 | -110 | 6.14 | 14.99, -7.96, 4.65 |
| turniej 2 | 17.26, 0.39, 0.8 | -80.5 | 6.14 | 15.73, 0.13, 4.65 |
| turniej 3 | 13.6, 8.51, 0.8 | -51 | 6.14 | 12.4, 7.54, 4.65 |
| turniej 4 | 6.41, 13.78, 0.8 | -21.5 | 6.14 | 5.85, 12.34, 4.65 |
| tablica arena | -14.6, -16.4, 6.4 (środek pola) | front -Y | w 12, h 6, d 1.24 | |
| tablica turniej | 14.6, -16.4, 6.4 | front -Y | | |
| NPC (herold, opcjonalnie) | 0, -9.6, 0.8, twarzą do -Y | | | |
| sign / arrive | 0, -21.6, 0 / 0, -23.5, 0 | | | |

Światła: Ogień (0, -2.5, 10.5, zasięg 40, jasność 3.0) oraz po 2 na tablicę, z przodu i z tyłu (±14.6, -19.6 / -13.2,
9.2, zasięg 16, 1.3).

## B „Triumf” (`vB.json`)
Aleja: dwa rzędy po 4 cokoły (x = ±10, co 7.8 w y, 20 studów między rzędami). Posągi patrzą na aleję, obrócone o 15°
w stronę nadchodzącego gracza. Aleja prowadzi do łuku triumfalnego o szerokości 60: brama 10 x 13.6 z klińcami,
4 wielkie kolumny, attyka z brązową tablicą i złotym wieńcem ze skrzyżowanymi mieczami na szczycie, 2 brązowe urny.
Tablice siedzą w skrzydłach łuku, w przelotowych niszach (z przodu 1v1, z tyłu 3v3; za łuk przechodzi się bramą).
Nad każdym polem jest łupkowy daszek na brązowych konsolach, po bokach 2 latarnie, z przodu i z tyłu złota listwa
tytułu. Na filarach końcowych jest godło sali, a na urnie proporzec. Ogień stoi przed bramą (0, 4). Przy wejściu
4 maszty z chorągwiami klas; ławki i żywopłoty idą za rzędami cokołów, a donice stoją na zewnętrznych chodnikach.

| Miejsce | p | rot | top | tabliczka p |
|---|---|---|---|---|
| arena 1..4 | -10, y, 0.8 dla y = -18.2, -10.4, -2.6, 5.2 | 75 | 6.14 | -8.5, y - 0.4, 4.65 |
| turniej 1..4 | 10, y, 0.8 (te same y) | -75 | 6.14 | 8.5, y - 0.4, 4.65 |
| tablica arena / turniej | ∓17.5, 15.0, 6.4 | front -Y | 12 x 6 x 1.24 | |
| NPC (herold, opcjonalnie) | 0, -8.0, 0.8, twarzą do -Y | | | |
| sign / arrive | 8.5, -21.6, 0 / 0, -23.5, 0 | | | |

Światła: Ogień (0, 4, 10.5, zasięg 40, jasność 3.0), latarnia w bramie (0, 15, 11.8, zasięg 18, 1.4), po 2 na tablicę
(±17.5, 10.5 / 19.5, 8.9, zasięg 16, 1.3).

## Co musi zmienić kod gry (integracja: dyrektor-tech)
1. `tools/kit/town_models.py` → `square()`: zamiast `build_game.py` z pvp czytać `vX.glb` i `vX.json` stąd.
   W JSON są `plinths`, `boards`, `lights`, `npc`, `sign`, `arrive`, `box` i `colors`, czyli te same pola co
   `square.json`. Statuy bez zmian (`city_champion_<klasa>`, te same GLB).
2. Kolizja (`collide`): podłoga to prostokąt z półkolem w A albo prostokąt w B, wysokość 0.8, oraz stopnie. Dalej:
   cokoły (kwadrat 4.4 od 0.8 do 6.14, z obrotem `rot`) i Ogień (walce r 4.8 / 4.0 / 3.2 po 0.4, bęben r 1.6 do 4.15;
   w B r 4.4 / 3.6 / 2.8). W A dochodzą edykuły (podstawa 18.4 x 4.6, filary 2.9 x 3.1 do 11.2), tylna ściana
   (pierścień r 24.3..25.2 od -14° do 194°, do 14.0), kolumny (r 0.6) i filary końcowe (kąty -16.5° i 196.5°).
   W B: filary bramy (x ±5..±8.6, y 13..17 do 18), skrzydła (x ±8.6..±26.4, y 13.5..16.5 do 14.8; nisza tablicy jest
   otwarta tylko wizualnie, w kolizji pełna) i filary końcowe (x ±26.4..±30, do 15.2).
3. `Data/Town/Models/city_champions_01.luau` (generowany): nowe `fame.plinths` i `fame.boards` z JSON. Tabliczka ma
   teraz 1.9 x 0.9 zamiast 1.38 x 0.69. Siedzi w brązowej ramie na czole cokołu, a sztandar `World/ChampionSquare`
   (1.3 wysokości pod tabliczką) mieści się na cokole (z 2.0..3.3 nad posadzką).
4. Kolejność indeksów: w obu wersjach indeks 1 stoi najbliżej wejścia (-Y), także w turnieju. W v04 turniej 1 stał
   z tyłu. Jeśli ktoś opisał miejsca słownie, trzeba to poprawić.
5. Nowe klucze kolorów (`colors`): `braz_posag` #6B5032 (Metal), `tablica` #2B2622, `marmur_ciemny` #9E998F (Marble),
   `zywoplot` #2B4C35 (LeafyGrass), `ogien_jasny` #FFD08A (Neon), `kl_mag` #7A6CFF, `kl_lowca` #5FAF4A,
   `kl_woj` #C8402E, `kl_kap` #FFD27A (Fabric). Pozostałe pochodzą z `kit.MATS`.
6. `Data/Town/models.luau`: nowy obrys (A 55 x 45, B 64 x 44), `core` na całą płytę, `grid` z wysokością 0.8 w środku.
   Miejsce przy Arenie wybiera Producent. Wejście (-Y) powinno wychodzić na drogę od Areny.
7. Opcjonalnie: NPC-herold w punkcie `npc` (np. przewodnik po rankingach). Dziś placu nie wymaga żadnego NPC.

## A2 = A + poprawki krytyka (runda R07) (`vA2.glb`, `vA2.json`, rendery `vA2_1..4.png`, kontrola `vA2_5.png`)
Budowa: `build.py --variant A2`. Pliki A i B zostają bez zmian.

| | A | A2 | limit |
|---|---|---|---|
| Trójkąty | 19 154 | 19 955 | ≤ 20 000 |
| Światła punktowe | 5 | 5 | ≤ 6 |
| Obrys | 54.8 x 45.1 | 55.1 x 45.5 (cokół i pilastry tylnej ściany) | |
| Wysokość | 22.4 | 23.0 (wieniec na attyce) | |

1. **Ogień Czempionów**: zamiast „jajka” z 5 kolców są 3 skręcone stożki w gwiazdę (wys. 3.8 / 3.0 / 2.2): zewnętrzny
   `ogien_zew` #FF8A3C (SmoothPlastic), środkowy `ogien_sr` #FFB04E (SmoothPlastic), tylko najmniejszy `ogien_jasny`
   jest Neon. W misie leży ciemne łoże z węgla (`kamien_sadza`) zamiast świecącego dysku, a na brzegu misy jest
   ciemnoczerwony pierścień żaru `zar_ciemny` #8E2414 (Neon).
2. **Tylna ściana od ulicy**: cokół z ciemnego kamienia 1.2 z listwą i pasem mchu, 9 pilastrów co 24° (w osi co
   drugiej kolumny wewnątrz) z bazami i kapitelami, ciemniejsze płyciny między nimi, brązowy pas na z 10.8–11.25
   i pas sadzy pod gzymsem. Na attyce zamiast tarczy z mieczami stoi korona z B: złoty wieniec wokół skrzyżowanych
   mieczy, dwustronny (znak na tle nieba także od tyłu). Brązowe tablice są na obu ścianach attyki, a 4 proporce
   przeszły na x ±4.0 / ±5.8.
3. **Wejście**: podstawy edykuł mają 16 zamiast 18.4, filary są węższe (1.5) i przylegają do ramy, środki stoją na
   x ±15.8 i y -17.6 (wcześniej -16.4). Wewnętrzne krawędzie podstaw są na x ±7.8, czyli wejście ma 15.6 studa.
   Z punktu `arrive` (oko na z 4.5) widać Ogień i posągi na wszystkich 8 cokołach. Sprawdza to raycast
   w `build.py` (`arrive_view` w `vA2.json`; render `vA2_5.png` jest z y -30, oko 4.5). Wierzchy cokołów areny 2 i turnieju 2
   częściowo zasłaniają cokoły 1, ale posągi są widoczne.
4. **Znaki klas na chorągwiach**: wojownik ma teraz dwa skrzyżowane miecze (w A był jeden miecz z jelcem, który
   czyta się jak krzyż), łowca ma łuk z nałożoną strzałą i grotem. Mag (kryształ) i kapłan (pierścień z promieniami)
   bez zmian.
5. Ukryte spody (ściany skierowane w dół, leżące na ulicy z = 0 albo na posadzce z = 0.8) są usunięte, to 395 ścian.

Zmiany w integracji (dyrektor-tech) w stosunku do A:
- `boards`: (∓15.8, -17.6, 6.4); światła tablic (∓15.8, -20.8 / -14.4, 9.2).
- Kolizja edykuły: podstawa 16 x 4.6, filary 1.5 x 3.1 od 0.8 do 11.2 na x = środek ± 7.13; daszek i fronton
  ±8.35. Tylna ściana od zewnątrz ma r do 25.7 (cokół) i 25.75–26.0 (pilastry, bazy).
- Nowe klucze kolorów: `ogien_zew` #FF8A3C (SmoothPlastic), `ogien_sr` #FFB04E (SmoothPlastic), `zar_ciemny`
  #8E2414 (Neon), `kamien_sadza` #3A3936 (Slate, z kit).
- Render `vA2_4` ma inne światło: księżyc od strony ściany, a domy-zastępstwa są ukryte, bo w tym widoku zasłaniały
  ścianę. Pozostałe ujęcia mają to samo światło co A.

## A3 = A2 + poprawki krytyka (runda R08, ocena A2 3.8) (`vA3.glb`, `vA3.json`, rendery `vA3_1..5.png`, `vA3_2b.png`)
Budowa: `build.py --variant A3`. Pliki A, A2 i B zostają bez zmian.

| | A2 | A3 | limit |
|---|---|---|---|
| Trójkąty | 19 955 | 19 775 | ≤ 20 000 |
| Światła punktowe | 5 | 5 | ≤ 6 |
| Obrys | 55.1 x 45.5 | 54.3 x 45.5 (proporce lecą w +X) | |

1. **Wieniec na attyce** był czarny: dwie identyczne kopie (przód i tył) leżały w tym samym miejscu i Cycles rysował
   je na czarno. Teraz jest jeden gruby, dwustronny wieniec ze złota `zloto` #C9A050: szerokie liście w parach
   wzdłuż gałązki (odchylone tylko o 15°) na widocznej łodyżce, więc z daleka czyta się jako złoty krąg, nie gwiazda.
   Małe wieńce (godło turnieju na frontonach i cokołach) mają pojedyncze liście w tym samym ułożeniu.
2. **Czarne paski przy stopniach**: przy narożnikach podestu (x ±25.2..26.8, y -20.4..-22) stopnie przednie
   i boczne nachodziły na siebie tymi samymi stopnicami. Boczne biegi zaczynają się teraz tam, gdzie kończy się ten
   sam stopień z przodu. Czarny romb pod kalenicą edykuł (dwie połówki dachu miały wspólne płaszczyzny czoła) też
   zniknął: prawa połówka jest 0.06 płytsza.
3. **Tylna ściana od ulicy**: w płycinach co drugiej (kąty 0°, 48°, 96°, 144° od środka exedry) jest nisza głęboka
   0.4 (kamienne obramienie z nadprożem, zwornikiem i parapetem, zaciemnione tło), a w niej brązowa tablica 3 x 4
   z tarczą w kolorze klasy, złotym znakiem klasy i złotym paskiem na imię (wojownik, łowca, mag, kapłan). Pozostałe
   4 płyciny są jaśniejsze, `kamien_boniowany` #6A6864 (Slate), z poziomym boniowaniem co 2 study.
4. **Donice przy wejściu**: sześcioboczne strzyżone stożki zamiast ośmiokątnych kul.
5. **Latarnie edykuł**: po jednej z przodu i z tyłu, na zewnętrznym boku zewnętrznego filara (x ±23.8), zamiast
   4 latarni na wewnętrznych filarach (x ±8.65), które zasłaniały głowy posągów areny 1 i turnieju 1 z punktu
   `arrive`. Światła tablic bez zmian (∓15.8, -20.8 / -14.4, 9.2). Raycast `arrive_view` sprawdza teraz także
   wysokość głowy (wierzch cokołu + 8): wszystkie 8 posągów widać (`vA3.json`, render `vA3_5.png`).
6. **Proporce**: wszystkie 6 lecą w +X (jeden wiatr). Na attyce stoją 2 pary (x -6.3 i 3.6, przód wyższy 4.8,
   tył 3.5).
7. **Tablica z rankingiem** (`vA3_2b.png`, tylko render, nie ma tego w GLB): tytuł, 8 wierszy z miejscem, ikoną
   klasy, imieniem i punktami, cienkie brązowe linie. Pokazuje, jak tablica czyta się z ulicy z tekstem gry:
   pole 12 x 6 mieści 8 wierszy przy wysokości tekstu ok. 0.42 studa.
8. Budżet: ukryte denka kolumn (baza, trzon, echinus), spody pierścieni leżących na innych pierścieniach i boniowanie
   z jednym segmentem na płycinę zwalniają ok. 900 trójkątów pod nisze i nowy wieniec.

Zmiany w integracji (dyrektor-tech) w stosunku do A2:
- Nowy klucz koloru: `kamien_boniowany` #6A6864 (Slate).
- Kolizja: nisze wystają 0.4–0.5 ze ściany na r 25.2 (do 25.7), czyli tyle co cokół; latarnie są ozdobą bez kolizji.
- `boards`, `plinths`, `lights`, `npc`, `sign`, `arrive` bez zmian względem A2.
