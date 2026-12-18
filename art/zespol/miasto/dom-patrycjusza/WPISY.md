# Dom patrycjusza + dom narożny (miasto.dom-patrycjusza): wpisy dla integracji

Jeden skrypt, trzy wersje zestawu: `python3 art/zespol/miasto/dom-patrycjusza/build.py --ver v1|v2|v3 [--render 1,2,3]
[--samples 32] [--no-glb] [--debug]`. Każdy GLB ma dwa domy obok siebie jako osobne obiekty-rodzice (puste węzły):
`city_patrician_01` (przesunięty o x = -12.5) i `city_corner_01` (x = +12.5). Przy imporcie bierz każdy rodzic osobno
i zeruj jego przesunięcie: pivot rodzica = środek obrysu ścian parteru na wysokości progu (z = 0).

- Osie: Blender Z w górę, front (ulica) = Blender -Y; GLB eksportowany Y w górę (Blender (x, y, z) -> GLB (x, z, -y)),
  czyli front domu patrzy na +Z GLB. 1 jednostka = 1 stud. Cokół schodzi 1.5 studa pod próg (na pochyłe ulice).
- Siatki: jedna na materiał, nazwy `<pat|nar>_<materiał>__<MateriałRoblox>`, kolor bazowy + chropowatość, bez tekstur.
- 0 PointLight. Świecą tylko Neon `okna` #FFB35C (okna ok. 55% zapalonych, latarenki przy drzwiach).
- Domy zamknięte (bez wnętrza): drzwi z desek z okuciami, szyby ciemne `szyba` #1E2433 (Glass) albo Neon.
- Bez symboli religijnych: herby to klucz (v1) i koga (v2) na tarczy; w v1/v2 okna mają słupek i ślemię w 2/3 wysokości,
  w v3 tylko słupek albo kratę 2 × 3, belki muru pruskiego tylko pojedyncze skosy (bez X).

## Sloty (Data/Kit)
- `house:patrician:2/3` -> `city_patrician_01` (front 16, głębokość 20, plan w 8 × d 10 po 2 study; 3 kondygnacje:
  parter 8, piętra po 6, okap na z = 20). Drzwi na środku frontu (`door` 0 modułów od środka).
- `city_corner_01` (14 × 14, plan w 7 × d 7; parter 7 + piętro 6, okap 13, poddasze). Wejście na rogu przód-prawo
  (+x, -y w Blenderze): stawiaj na skrzyżowaniu tak, żeby ten róg patrzył na skrzyżowanie; boczna ulica po +x (szczyt
  z oknem / schodkowy szczyt). Lewa ściana (-x) i tył są prostsze (ściana przy sąsiedzie). Lustrzanej wersji nie ma:
  dla rogu przód-lewo obróć dom o 90° (front na -x).
- `fit = "width"` działa: wysokość skaluje się razem z szerokością.

## v1 „Kupiecka kamienica” (`v1.glb`)
- `city_patrician_01`: **3723 trójkąty** (limit 4000), 13 siatek. Obwiednia (Blender, względem pivota):
  x -9.75..9.75, y -14.65..10.81, z -1.5..36.95 (kalenica 34, komin 37). Jasny kamień parteru #A7A49D z ciemniejszymi
  narożnikami, gzymsem i portalem #8E8C88; łukowy portal 4.4 × 7 z klińcami i dużym zwornikiem, schody; dwie latarenki;
  okna parteru z kratami. Dwa wysunięte piętra (tynk #CFC7B6, belki #3B2A1F, końce legarów pod wysunięciem), balkon na
  kamiennych wspornikach z kutą balustradą (metal #1E1E22, złote gałki) i tarczą kupiecką: złoty klucz na polu
  #2F4652. Wysoki szczyt łupkowy do ulicy (#343B47, listwy #252A33, lekko ugięta kalenica), szczyt z murem pruskim,
  okulus, belka wyciągu z hakiem; dwa wysokie kamienne kominy z czapami.
- `city_corner_01`: **2668 trójkątów** (limit 3000), 13 siatek. Obwiednia x -7.91..9.32, y -9.14..8.29, z -1.5..28.0.
  Ścięty kamienny róg z łukowymi drzwiami 2.6 × 4.8 i zwornikiem, nad nim okrągły wykusz (wieżyczka r 2.7 na
  kamiennym wsporniku-stożku, piętro + 2.6 nad okapem) ze stożkowym dachem łupkowym, złota kula i iglica; trzy okna w
  wieżyczce. Piętro z murem pruskim wysunięte na obie ulice, dach dwuspadowy z lukarną od frontu, szczyt do bocznej
  ulicy, komin. Latarenki po obu stronach rogu.

## v2 „Ceglany gotyk” (`v2.glb`)
- `city_patrician_01`: **3990 trójkątów** (limit 4000), 13 siatek. Obwiednia x -8.98..10.45, y -12.45..10.9,
  z -1.5..38.1 (najwyższy pinakiel 34.8 + 3.3). Cegła #68473C (stonowana), ciemna cegła #4B3A35 w pasach i płycinach,
  jasne kamienne obramienia #8E8C88. Schodkowy szczyt hanzeatycki (3 stopnie, 5 pinakli, kamienne czapy) z białymi
  ostrołukowymi blendami i oknami poddasza; lizeny dzielą front na 5 osi; ostrołukowe okna z obramieniem; ostrołukowy
  portal z dwoma uskokami; tarcza z kogą (statek) nad portalem; narożny wieloboczny wykusz na wspornikach (2 piętra,
  ostrołukowe okna, strzelisty łupkowy hełm ze złotą kulą). Stromy dach łupkowy za szczytem, dwa ceglane kominy.
- `city_corner_01`: **2675 trójkątów** (limit 3000), 13 siatek. Obwiednia x -7.91..9.24, y -9.24..8.2, z -1.5..28.6.
  Okrągła wieża narożna na całą wysokość (r 3.0, 9 ścian po zewnętrznej stronie bryły), u jej stopy ostrołukowe drzwi
  z dwiema latarenkami, nad nimi okna; fryz ceglany i stożek z czerwonej dachówki #7A3F2E (zwykły dom = dachówka).
  Schodkowy szczyt z pinaklami i blendami do bocznej ulicy, ostrołukowe okna z okiennicami, lukarna, komin.

## v3 = poprawiona v1 według krytyka (`v3.glb`, polecana do gry)
Ten sam układ węzłów, osi i pivotów co v1. Nowy materiał `brud` (#857A6A, Plaster): pasy brudu nad cokołem i pod
belkami (płaskie pasy z nierównym brzegiem).
- Okna: bez krzyży. Okna prostokątne ≥ 1.6 × 2.5 mają kratę 2 × 3 (słupek + ślemiona na 0.33 i 0.66), mniejsze i
  łukowe tylko słupek.
- `city_patrician_01`: **3945 trójkątów** (limit 4000), 14 siatek. Obwiednia x -8.92..8.92 (okap ±8.6, poza nim
  tylko parapety i okiennice), y -11.99..10.81, z -1.5..36.95. Szczyt: słupek królewski kończy się na belce
  poziomej, nad nią dwa skośne zastrzały do okulusa, na osi nad belką nie ma żadnego pionu (wyciąg z hakiem
  usunięty). Wysunięcia pięter mniejsze (piętra na y -10.5 / -11.0), balkon głęboki na 1.2 (tarcza do y -11.99),
  schody do y -11.6, okap frontowy -11.9. Kominy niżej osadzone w dachu.
- `city_corner_01`: **2949 trójkątów** (limit 3000), 14 siatek. Obwiednia x -7.91..9.86, y -9.86..8.29,
  z -1.5..30.4. Zamiast wieżyczki na wsporniku okrągła wieża narożna na całą wysokość (środek (5.2, -5.2), r 3.2,
  mur do z 18): u stopy płaska ściana z drzwiami 3.2 × 5.6 w półkolistym kamiennym łuku ze zwornikiem i dwoma
  stopniami, latarenki po bokach; parter wieży z boniowaniem (3 pasy), piętro tynkowane z belkami i trzema
  oknami, nad okapem dwa okna półkoliste; stożek z czerwonej dachówki z kulą. Dach domu też z czerwonej dachówki
  (zwykły dom). Parter 7.5, piętro do 13.5, kalenica 23.5. Duże narożniki boniowane na obu końcach ulicznych
  ścian. Wejście dalej na rogu przód-prawo (+x, -y).

## Rendery i montaże
- `v1_1/v2_1/v3_1` 3/4 z przodu z oczu gracza, `_2` boczna ulica / tył, `_3` z kamery gry z góry; montaże `v1_karta.jpg`,
  `v2_karta.jpg`, `v3_karta.jpg` (1280 × 1080). Render Cycles CPU 32 próbki + odszumianie (Eevee w chmurze nie startuje: brak
  EGL/GPU). Tło (bruk, domki-sylwetki, sosny, góry, latarnie uliczne ze światłem) jest tylko w renderze.
