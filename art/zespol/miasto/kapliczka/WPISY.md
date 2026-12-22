# miasto.kapliczka-niepamieci (R14): wpisy dla integracji (dyrektor-tech)

Kapliczka Niepamięci, miejsce Ignacego, Mnicha Niepamięci (reset statystyk / drzewka). Prefab `city_oblivionshrine_01`,
prefiks `kap` (nazwy siatek bez prefiksu, jak w pomniku: `<część>__<Materiał Roblox>`). Dwie wersje do wyboru przez
właściciela: **v1** (`v1.glb`) kamienna nisza, **v2** (`v2.glb`) studnia mgły. Jedno źródło: `build.py 1|2 [render N]`,
`build.py 1|2 karta` składa montaż.

## Wspólne
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (miejsce NPC) = Blender −Y = GLB **+Z**. 1 jednostka = 1 stud.
  Pivot = środek podstawy, z = 0 na poziomie gruntu (dolna płyta leży na bruku). Pozycje niżej w układzie Blendera.
- **0 PointLight.** Jedyne światło: `poswiata__Neon` #7E9CC0 (blady niebieski; w v1 rowek wokół cokołu i lustro misy,
  w v2 dno studni). Słaba poświata, nie latarnia.
- Paleta (STYL.md C): kamień `kamien_jasny__Slate` #A7A49D, `kamien__Slate` #8E8C88, `kamien_ciemny__Slate` #5E5C59,
  `kamien_cokol__Slate` #46474A, dach `dach__Slate` #343B47 + `dach_listwy__Slate` #4A525E (tylko v1), posąg
  `posag__Marble` #8F8C85, `posag_szata__Marble` #5E5C59, całun `calun__Marble` #C9C6BE, misa/urna `misa__Slate`
  #3E4044, świece `wosk__SmoothPlastic` #BDB39C i `knoty__SmoothPlastic` #1E1E22 (zgaszone, bez płomieni), wianki
  `wianki__SmoothPlastic` #5E5038, suche kwiaty `kwiaty_suche__SmoothPlastic` #86504A i `kwiaty_zolte__SmoothPlastic`
  #A08848, mech `mech__Grass` #3F6136 / `mech_ciemny__Grass` #2F4A2B, zacieki `sadza__Slate` #3A3936.
- **Mgła `mgla_*` (bez kolizji)**: `mgla__Glass` #D3D9E2 i `mgla_gesta__Glass` #B9C2CF. Ustawić **Transparency 0.6
  (gęsta 0.45), CanCollide false, CanQuery false, CastShadow false**, Reflectance 0. To płaskie pierścienie / dyski przy
  ziemi (wys. 0.15–0.25), w v2 także „języki” przelewające się przez cembrowinę i strumień z urny.
- Drobiazgi (świece, wianki, mech, kwiaty, poświata) bez kolizji: CanCollide false. Kolizja: bryły kamienne.
- Bez symboli religijnych: brak krzyża, aureoli, złożonych dłoni, łuku gotyckiego. Posąg „Strażnik Niepamięci”:
  wysoka postać w kapturze, twarz zakryta całunem (bez twarzy), dłonie trzymają misę / urnę od spodu (nie złożone).
  Pas sadzy biegnie poziomo pod gzymsem (żadnych pionowych zacieków, które z gzymsem kursowym dawałyby „+”).

## v1 „Nisza Strażnika” (`v1.glb`)
- **3 468 trójkątów** (limit 3 500), **21 siatek**. Bounds x −4.81..4.81, y −4.52..5.32 (to krawędź pierścienia mgły;
  bryła ma 8.0 × 8.0, x −4..4, y −4.05..4.0), z 0..11.11 (kula na szczycie; okap dachu z 8.4, kalenica 10.1).
- Cokół 8 × 7.45 (z 0..0.6) z jednym stopniem z przodu (y −4.05..−3.35, z 0.3) i podestem (y −3.45..−2.3).
  Na podeście po bokach dwa niskie słupki (x ±3.45, do z 2.1) z kamiennymi misami suchych kwiatów.
- Bryła 6.8 × 5.7 (x −3.4..3.4, y −2.3..3.4), mury do z 7.85: grube ściany boczne, otwór 4.7 szer., nadwieszone dwa
  kursy kamieni (z 6.3..7.3), głęboki nadproże (z 7.3..7.85) z trzema poziomymi rowkami. Narożniki z wiązanymi
  ciosami (długi / krótki), ciemny pas cokołu, dwa gzymsy kursowe tylko na bokach i z tyłu. Gzyms + kopertowy dach
  z kamiennych płyt (3 jaśniejsze pasy), mech, kula na szyi.
- Wnętrze: jaśniejsza tylna ściana, półki ze świecami (z 3.0..3.22, x ±1.9..2.35), niski cokół posągu (0, 0.45),
  wokół niego rowek poświaty, mgła na podłodze niszy. Posąg (wys. 5.85) stoi od z 1.35, czubek kaptura ≈ z 7.3.
- **NPC (Ignacy)**: przed stopniem, ok. (0, −6.0), twarzą do +Y lub do gracza; strefa 4 × 4 przed modelem jest wolna.

## v2 „Studnia Mgły” (`v2.glb`)
- **3 408 trójkątów** (limit 3 500), **19 siatek**. Bounds x −4.56..4.95, y −4.82..4.70 (bryła w kole r 4.05 + stopień
  z przodu do y −4.6), z 0..9.4 (czubek lewej steli).
- Okrągły bruk r 4.05 (z 0..0.3), stopień z przodu (y −4.6..−3.7). Studnia w (0, −0.55): cembrowina r 1.35..2.05
  do z 1.25, płyty koronujące, poświata na dnie (z 0.22), dwie warstwy mgły w środku, dwa języki mgły przez krawędź.
- Za studnią niski łukowy murek (r 3.25..3.95, do z 2.3, tył i boki), w środku wysoki cokół (y 1.3..3.5, do z 2.6),
  na nim pochylony nad studnią Strażnik (wys. 5.9) z przechyloną urną po lewej stronie; z urny spływa strumień mgły
  do studni. Po bokach dwie wysokie stele (9.4 i 8.6, lekko pochylone, z mchem, opasane wiankami), murek w nie wchodzi.
- **NPC (Ignacy)**: przed stopniem, ok. (0, −6.0).

## v3 „Studnia Mgły” po krytyce (`v3.glb`) — wersja do wyboru zamiast v1/v2
- **3 486 trójkątów** (limit 3 500), **19 siatek** (nowa: `porosty__SmoothPlastic` #8D977F). Bounds x −5.35..5.61,
  y −6.63..5.39 (krawędź pierścienia mgły r 5.5 i podest z przodu), z −0.11..9.04 (stopy pochylonych menhirów lekko
  w gruncie; najwyższy punkt = lewy menhir). Bryła kamienna jak v2: bruk r 4.05, studnia w (0, −0.55), murek, cokół.
- Pivot: środek okrągłego bruku, z = 0 na poziomie gruntu. Front = Blender −Y = GLB +Z.
- **Paleta v3 (chłodna szarość, bez beżu)**: `kamien_jasny__Slate` #979CA2, `kamien__Slate` #7C8187,
  `kamien_ciemny__Slate` #5B5F65, `kamien_cokol__Slate` #43464B, `sadza__Slate` #36383C, posąg `posag__Marble`
  #868A90, `posag_szata__Marble` #6C7076, całun `calun__Marble` #7A7E84 (1 ton jaśniej od szaty), urna `misa__Slate`
  #4A4E54. Reszta (wosk, knoty, wianki, kwiaty, mech) jak w v2.
- **Lustro wody**: `poswiata__Neon` #52657D (o 35% ciemniejszy niż #7E9CC0), dysk r 1.36 w studni na z 0.75. Słaba
  poświata, 0 PointLight.
- **Mgła** `mgla__Glass` #C9CED4 (jasnoszara): ustawić w Roblox **Transparency 0.65 (zakres 0.6–0.7)**, CanCollide
  false, CanQuery false, CastShadow false. Pierścień przy ziemi r 3.7..5.5 (średnica ≈ 11, wychodzi ~1.5 studa poza bruk
  na trawę), dwie plamy na bruku przed studnią, pierścień mgły na cembrowinie, jeden język przez przednią krawędź,
  strumień z urny do studni. `mgla_gesta__Glass` w v3 nie występuje.
- **Menhiry** (zastępują stele): nieregularny przekrój 6- i 7-kątny, ścięty skośnie wierzchołek z przetartą fazą
  (jaśniejszy kamień), pochylenie ok. 4° i 4.5°, wysokości **9.0** (lewy, x −3.3 y 1.1) i **7.5** (prawy, x 3.35
  y 1.0), bez opaski. Trzy odcienie: ciemna stopa (do 0.9), środkowy korpus, jasny wierzch; mech od dołu do ok. 2 studów,
  porosty wyżej; wianki zostają.
- **Posąg**: chłodna szarość; całun w kolorze szaty zakrywa twarz i opada pod podbródkiem trzema fałdami z postrzępionymi
  końcami na pierś (pelerynka z przodu otwarta, żeby całun był widoczny). Lewa ręka zwisa w szerokim rękawie (opada
  ~1.3 studa pod łokieć, dłoń otwarta pod rękawem), prawa trzyma przechyloną urnę z boku ciała, rękaw zwisa od łokcia.
  Dłonie nigdy się nie stykają. Szata z fałdami aż do cokołu.
- Świece: kępka z przodu po prawej 2 świece (była 3), z lewej 3; na cokole jedna kępka (było dwie).
- **NPC (Ignacy)**: wolne pole 4 × 4 przed studnią: x −2..2, y −6.6..−2.6 (Blender), środek **(0, −4.6)** → w GLB
  (0, 0, +4.6); stoi na stopniu / kamiennym podeście (z 0.1–0.18), w polu jest tylko mgła bez kolizji.

## Do importu
- `city_oblivionshrine_01` = wybrana wersja (v3 zalecana; v1 odpada) po decyzji właściciela. Bez skryptów; materiały wg nazw siatek.
