# Wieś Młyńska v03 (2026-12-26)

Układ jak w v02 (opis niżej), poprawki po ocenie krytyka; **31 285 trójkątów**, 191 kolizji, 14 świateł bez zmian. Obrazy `v03_1…4.png`
(wejście, rynek, od mostu, z góry).
- **Dachy:** rogi łat gontu wspólne dla sąsiadów (bez szpar), pod nimi ciemne deski (grupa `podklad`), wiatrownice ciągłe i domknięte przy
  okapie, kalenica leży na połaci, szczyty cięte na wysokości przegięcia domu (`KNOTS`), więc tynk nie wychodzi przez okna.
- **Sznury:** maszty z żelaza na dachu piekarni i okrągłej chaty (`mast`), ucho na okapie piekarni; nabrzeże ma boki płyt, słupy lamp sięgają lamp.
- **Rynek:** w środku kamień młyński w żelaznej obręczy (r 3,3, wys. 0,62) na pierścieniu płyt z kłosami (r 4,85, wys. 0,3); chodzi się po nim,
  wolne koło dalej 14,9 w (17, −15), wejście 18.
- **Brama:** rzeźbione kliny, żelazne opaski, zwornik, koło młyńskie o siedmiu szprychach odstające na osi, kłosy; tulipany i stokrotki w
  donicach i wiadrze przy straganie, długie bochenki i wieniec na ladzie.
- `cull` zostawia ściankę, którą gracz widzi z ziemi (siatka oczu co 5 studiów, próg `--tiny`).
- Konwersja: `world_models.py … world_mill_village_01` (pełna nazwa modelu; inna nazwa przerabia wszystkie modele).

# Wieś Młyńska v02 (2026-12-26)

Ta sama nazwa, miejsce, obrót i domy co v01 (opis niżej); przebudowane jest wszystko między domami.
- **Bruk:** jedna płachta wydeptanej ziemi z nierównym brzegiem (`trod` w `build.py`), na niej kamienie: okrągły rynek (pierścienie wokół koła o
  siedmiu szprychach, krawężnik), ulica od bramy do mostu, taras ze stołami, plac młyna, ścieżki do każdych drzwi. Wysokości
  z `grunt.json` (co 2 studia z `world_audit dump`; po zmianie padów zrobić go od nowa). Pady "Ground" pod brukiem, żeby trawa nie przerastała kamieni.
- **Brama** od rozstaju (filary co 23,6 w świetle, łuk pod gontem, znak z kołem młyńskim), dwa filary przy moście, furtka od miejsca
  odrodzenia. Murki i żywopłoty zamykają podwórza; sady, trzeci ogródek, zagroda gęsi.
- Stragan, szlifierka, taczka z workami, ławy, donice, proporczyki, kury; drabina, bluszcz i kratki z różami na tyłach domów.
- Latarnie: 4 przy rynku i ulicy, 4 na bramie, 2 przy moście. Tablica ogłoszeń: Blender (2.4, −39.4).
- `cull` usuwa ścianki, których nikt nie widzi (ok. 3 tys. trójkątów); razem 30 093, 188 kolizji. Obrazy zastąpione przez v03.
- Wolne koło rynku 14,9 w (17, −15), bez zmian; wejście 14 → 18. Lustro wody z −3,9 zgadza się z rzeką ziemi (poziom 0).
- Dawne „wolne miejsce na wóz” (5, −53) jest nadal puste, ale wóz stoi na zachodnim skraju wsi (Data/Outposts).

# Wpisy do plików wspólnych: swiat.wies-mlynska v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża.

## Co to jest
Wieś Młyńska w Dolinie Młyńskiej (ziemia Łąk na południe od stolicy): bezpieczne, najprzytulniejsze miejsce w grze,
przez które każdy gracz idzie nad morze. Nie ma tu potworów. Droga z gry biegnie przez środek wsi od rozstaju do mostu:
- **młyn wodny** (57 st. od ziemi po kurek): kamienny dół na nabrzeżu, dwa wysunięte piętra z muru pruskiego,
  krzywy, zapadnięty niebieski dach z 5 mansardami, galeria nad wodą, niższe skrzydło ze śliwkowym dachem, **dwa koła
  podsiębierne** (Ø 21 i 17) w młynówce za niskim murkiem w rzece, zastawka z trzema stawidłami pod daszkiem, kamienie
  młyńskie. **Wyciąg worków to zamknięty, oszalowany domek pod własnym dachem** na dwóch wspornikach, z podwójną liną
  prosto do wozu z mąką: nic nie wisi, nie wygląda jak szubienica;
- **6 krzywych chat, każda inna**: z dachem do ziemi, w literę L, wąska trzypiętrowa, okrągła ze stożkiem, kamienna ze
  schodami na zewnątrz i bluszczem, niska z bali z kwitnącym dachem z darni; kominy, skrzynki z kwiatami, sągi, ogródki;
- **piekarnia** z ladą pod markizą, bochenkami i wielkim kopulastym piecem, z którego bije żar;
- **plac** ze starą lipą (wys. ok. 38), okrągłą ławą i latarenkami, studnia pod stożkowym dachem na czterech słupkach
  (wiadro STOI na cembrowinie), dwa długie stoły dożynkowe pod sznurami lampionów, tablica ogłoszeń pod daszkiem;
- pomost z **pralnią** pod dachem z darni, łódka, pranie na sznurze, domek kaczek i kaczki, zagroda gęsi, stogi, ule,
  niskie murki i żywopłoty, 6 latarni na słupach przy drodze.

Inne niż `farma-lak` (strzechy, pola, stodoła) i `wiatrak` (samotna wieża ze śmigłami): tu gęsta wieś nad wodą,
kolorowe gontowe dachy, nic ze strzechy.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 860 trójkątów** (limit ~30 000, każda siatka < 5 000), 14 obiektów
  `wies_<element>` + sześcian 1 stud `world_mill_village_01__ref` w początku sceny (znacznik, nie renderować). Kolor
  bazowy + chropowatość na slotach, bez tekstur; początek obiektu = środek dołu (koła: środek osi):
  `mlyn` 2374, `mlyn_dach` 1694 (dach, mansardy, wyciąg, komin, kurek), `mlyn_skrzydlo` 1226, `kolo_1` 748, `kolo_2` 644,
  `mlynowka` 1386 (nabrzeże, murek, zastawka, piana), `chaty_1` 3516 (dach do ziemi, L, darń), `chaty_2` 4142 (wysoka,
  okrągła, ze schodami), `piekarnia` 2276, `lipa` 1838, `plac` 3464, `obejscia` 3340 (wóz, ogrody, zwierzęta, siano, ule,
  sągi), `mury` 1832 (murki, żywopłoty, krzewy, drzewka), `pomost` 1380.
- Obrys x −75.6…71.5, y −57.2…63.2 = **147 × 120 studów**, z −9 (pale w dnie) … 56.6. **Lustro wody: z −3.9.**
- Proponowana nazwa `world_mill_village_01` (Data/WorldModels, rola "landmark", `persistent = false`).
- Nowe kolory: słownik `PAL` w `build.py`. Najważniejsze: dachy `lupek` #3C4A63 / #46556F / #333F56, `sliwka` #5C3F48 /
  #6A4A52 / #4E353E, `rdza` #7C4A35 / #8A5740 / #6B3F2D, `gont` #51493F / #5D5449 / #453D35, darń #4F6E45 / #5B7A4C /
  #4B6338; tynki #DCCBA6, #C99B80, #CFA868, #A9B08C, #D8D0BE; belki #3B2A1F; lipa #3E6636 / #4D7A40 / #62904A.
- Neon: `okno` #FFB95E, `ogien` #FFB35C (latarnie, lampiony, świece), `zar` #F07A2E (piec).

## Ustawienie (pomiary z Logic/LandTerrain, wszystko w układzie ziemi `millvale`)
- **`at` = (−160, −258), `rot = 45`, y = 3.9** (świat: x −360, z 1142; przesunięcie ziemi −200, 1400).
  Blender (x, y) → ziemia (−160 + 0.7071·(y − x), −258 + 0.7071·(x + y)), sprawdzone przez `ModelFrame.point`.
- **Rzeka** (stream `river`): prosty odcinek y 47…77 (30 st.), woda 0 = z −3.9, dno do −4 = z −7.9. Model nie zmienia
  koryta: koła, murek i zastawka stoją na dnie w pasie y 48…61.4 (tylko x −75…−25), pomost y 50…62.5 (x 40…52); dalej
  do przeciwnego brzegu zostaje ≥ 15 st. wolnej wody.
- **Droga** nr 5 (szer. 10): (26.9, −72.1) → (5.7, 5.7) → most. Wolna na całej długości (`check_free` w `build.py`
  sprawdza też most, plac wozu i punkt odrodzenia; wynik FREE). Nad nią tylko sznur lampionów, najniżej ok. 13 st.
- **Most** `Bridge_3_wood` (Structures.woodBridge, środek (−13.2, 62.2), 11 × 46, pokład z 0.74) **zostaje z gry**; na
  renderach stoi jego prosta atrapa, nie ma go w GLB.
- Rozstaj z gry (site `village`, 5 dróg) = Blender (26.9, −72.1), tuż przed wsią. Odrodzenie (−230, −262) = Blender
  (46.7, −52.3), wolne w promieniu 5. Znak z nazwą (−182, −330) = Blender (−35, −66), poza modelem.
- Wilczy Potok mija wieś od strony −x (woda najbliżej 6 st. od żywopłotu; pady jej nie sięgają), most nr 1 i drogi 1, 3, 7, 8 są poza obrysem.

### Wolne miejsce na postój wozu (gałąź `noc/woz-wies`)
**Blender x −3…13, y −61…−45 (środek (5, −53)), 16 × 16, płaskie z 0, puste**, przylega do drogi od strony −x zaraz za
rozstajem. W układzie ziemi środek (−201, −291.9), świat (−401, 1108.1); bok równoległy do osi modelu (obrót 45°).
W chwili pisania tamta gałąź stawia wóz przy drodze drwala na zachód od rozstaju (ziemia ok. (−311, −246), Blender
ok. (115, −98)). To 45 st. poza obrysem, więc nic nie koliduje; można tam zostać albo przenieść się na to miejsce.

## Co zastępuje (`Logic/LandGen.luau`, `millvale()`)
- `replacesBuilds = { "VillageGreen", "VillageCottage_1" … "VillageCottage_7", "Watermill", "MillWheel" }`,
  `sites = { "village", "mill" }`, `land = "millvale"`. Stara studnia, wóz i chaty stały wokół rozstaju, więc rozstaj
  zostanie pusty (chaty 4–7 są poza obrysem modelu, ale należą do tej samej wsi: lepiej usunąć wszystkie).
- **Uwaga: `World/LandWriter.luau` nie woła dziś `TownModels.skipWorld`** (robią to RegionLayout, meadows i
  TownDetailController). Trzeba przepuścić przez to `gen.builds`, inaczej stara wieś stanie w modelu.
- `keep(-160, -258, 84)` w `millvale()` dla drzew: dziś w obrysie nie rośnie żadne duże drzewo, ale to zależy od ziarna.
  Nie ruszać kolejności losowania innych krain.
- Mostów, płotów pól i `Furlong_millvale_55` model nie dotyka.

## Teren
- Teren wsi ma dziś y 3.3…4.3, więc wystarczą płytkie pady `h = 0`, materiał "Grass" (Blender x, y, rIn, rOut):
  (−46, 14, 18, 26), (−24, −22, 24, 32), (−51, −24, 15, 18.5), (−60, −8, 9, 14), (32, −8, 26, 34), (56, −28, 14, 22), (58, 14, 14, 20),
  (30, 26, 12, 16), (5, −52, 14, 20). Rendery liczą teren z tymi padami. Na samej drodze zostawić materiał "Ground".
- **Dziur w terenie nie trzeba.** Nabrzeże schodzi do z −6.8, pale do −9. Podstawę dać na stałe `ground.y`
  (y 3.9), nie z promienia, żeby woda wypadła na z −3.9.
- `flats` dla `mill` (r 12) i `patches` "Ground" przy `mill` można usunąć; `village` zostawić (rozstaj).

## Ruch, światła, efekty
- **Koła** obracają się wokół osi równoległej do Blender y: `kolo_1` środek (−39, 54.5, 4.9), `kolo_2` (−60, 54, 2.9). Woda płynie
  w stronę +x, dół koła idzie z prądem. `Geo.spin` ma dziś jeden prefiks i jeden punkt, więc
  dla dwóch kół trzeba listy (albo kręcić tylko `kolo_1`). Proponuję 12°/s i 15°/s.
- PointLight #FFA857 (lampy nocne, `lamp = true`): 34 pozycje drukuje `build.py` (LIGHTS). Najważniejsze: piec
  (−9.2, −22.2, 4.2) #FF7A35 zasięg 16; latarnie przy drodze (9.2, −42.2), (26.4, −41.6), (0, −14.5), (17, 9.5),
  (−7.5, 21), (10.5, 34), z 7.8, zasięg 18; stoły (34.4, 17.1, 7.6), (25.7, 8.4, 7.8), (45.8, 8.8, 7.8) zasięg 16;
  koła (−48.6, 47.5, 6.3), (−25.8, 47.5, 6.3). Przy budżecie świateł wystarczy te 12.
- Dym z kominów: 8 punktów (FX), m.in. młyn (−45.4, 38.1, 56.2), piec (−18, −22.5, 17.2).

## Kolizje / rozgrywka
- Pudełka: młyn 22 × 21 (piętra szersze o 1.8, od z 13), skrzydło 18 × 17, chaty i piekarnia po obrysie (obrócone),
  okrągła chata walec r 7, piec walec r 5.7, lipa walec r 2.8 + ława (pierścień r 4.5–6.1, wys. 2.1), studnia walec
  r 2.8, stoły i ławy, wóz, murki (wys. 2), żywopłoty (2.6), sągi, ule, stogi, słupy, tablica, nabrzeże.
- Schody chaty kamiennej i schody do pomostu: niewidzialna rampa; pomost: pokład z −2.9. Drzwi są zamknięte.
- Koła: kolizja walcem stojącym w miejscu albo brak; nie kolizja obracającej się siatki. Murek młynówki pudełko.
- Bez kolizji: korony, kwiaty, bluszcz, warzywa, sznury i lampiony, lina wyciągu, pranie, trzcina, piana, zwierzęta,
  płaskie łaty ścieżek i bruku (z 0.08–0.3).
- **Wolny plac**: koło r 14 wokół (20, −10), razem z drogą; prosta linia rozstaj → plac → most idzie drogą.
- NPC: piekarz (−3, −6), młynarz (−32, 14), zadania przy tablicy (9, −35), praczka na pomoście (46, 52); łowienie z
  głowy pomostu (49, 61.8). Pisane jako Blender (x, y).
- Okna mają dwie poprzeczki albo romb z listewek, szkielet tylko słupy i pojedyncze zastrzały; koła mają 9 i 7 szprych,
  wóz 5: nigdzie krzyża. Żadnych symboli religijnych, krwi ani szubienic.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Wieś Młyńska v01 (Blender, 29 860 trójkątów, 14 obiektów, 147 × 120 st., młyn 57 st.), montaż
  `art/zespol/swiat/wies-mlynska/v01_montaz.png`.
