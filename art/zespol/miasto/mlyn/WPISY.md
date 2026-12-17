# miasto.mlyn v1: wpisy dla integracji (dyrektor-tech)

Dwie wersje do wyboru przez właściciela. **A** (`vA.glb`) to klasyczny młyn: kamienny parter, szachulcowe piętro i jedno
wielkie koło nasiębierne z korytem na kozłach. **B** (`vB.glb`) to monumentalny kamienny młyn z wieżyczką, schodkowymi
szczytami i dwoma kołami podsiębiernymi w kamiennej młynówce. Oba modele powstają z jednego skryptu: `build.py A|A2|B [render N]`
(render 1: 3/4 z oczu gracza, 2: kamera gry, 3: sylwetka, 4: wnętrze bez `dach_`).

## Wspólne
- Siatka `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem (paleta STYL.md C). W GLB nie ma świateł
  ani tekstur. Osie: Blender (x, y, z) → GLB (x, z, −y). Front z drzwiami = Blender −Y (GLB +Z). Rzeka = Blender **+X**. 1 j. = 1 stud.
- Początek układu = środek działki `mlyn` (18 × 16 w (4, 300), rot 90). **Ląd / podłoga z = 0, woda z = −3.4** (świat:
  przy y modelu ≈ +3.4 lustro wody wypada na 0). Kamienne fundamenty od strony rzeki schodzą do z = −4.6.
  Nabrzeże w modelu kończy się w x ≈ 7–8 (A) albo 12.6 (B, zewnętrzna ściana młynówki). Teren na +X od tej linii ma być
  wodą. Rzeka w `city.luau` ma przy z = 300 lewy brzeg w okolicy x ≈ 21 świata, czyli **ok. 17 od środka działki**,
  a koło A sięga do x ≈ 13, B do 12.8. Teren-kompozytor przesuwa brzeg pod młyn (albo młyn o 4–8 w stronę rzeki).
  Uwaga: przy rot 90 trzeba sprawdzić, czy Blender +X wypada na stronę rzeki. Jeśli nie, model obrócić o 180.
- **Prefiksy siatek**:
  - `dach_*`: wszystko nad parterem (z > 9: piętro, strop, dach, szczyty, kominy, lukarna, w B także górna część wieży).
    Gra chowa je, gdy gracz jest w środku. Parter jest do wejścia przez otwarte drzwi frontowe.
  - `kolo_*` (A) oraz `kolo_a_*` i `kolo_b_*` (B): koło wodne razem z osią i wewnętrznym kołem palecznym
    (pit wheel). **Origin każdej z tych siatek leży na osi koła.** Gra obraca je wokół **osi Blender X = GLB X**.
  - `wal_*` (B: `wal_a_*`, `wal_b_*`): cewnik (lantern), pionowy wał i koło paleczne poziome. Origin na osi wału,
    obrót wokół **Blender Z = GLB Y**.
  - `zarna_*` (B: `zarna_a_*`, `zarna_b_*`): kółko wrzecionowe, wrzeciono i kamień biegunowy (górny). Origin na osi
    kamienia, obrót wokół **Blender Z = GLB Y**. Kamień leżak (dolny), skrzynia, lej i kozioł są statyczne.
  - Przełożenia (opcjonalnie, dla wiarygodności): wal = koło × 28/8 = 3.5× (B: 24/8 = 3×), żarna = wal × 24/8 = 3×.
    Proponowana prędkość koła: 0.35 rad/s. W A woda spada od tyłu (+Y), więc góra koła idzie w −Y. W B woda płynie
    młynówką w −Y pod kołami, więc dół koła idzie w −Y. Kierunki znaku zależą od konwencji gry.
- Woda w modelu: `woda__Glass` to tylko woda w korycie i strumień nad kołem (A) oraz lustro w młynówce (B). Sugestia:
  Transparency 0.3, CanCollide false. Piana `piana__SmoothPlastic` bez kolizji. Rzeka to woda terenu.
- Statyczne kamienie młyńskie mają nazwy `kamien_mlynski*__Granite` (nie `zarna_`), więc prefiks ich nie łapie.

## Wersja A: „Młyn pod Kołem” (`vA.glb`)
- Budżet: **15 491 trójkątów** (limit ≤ 25 000), 63 siatki. Bounds x −12.5..13.3, y −13.3..14.0, z −4.6..27.3
  (komin; kalenica z ≈ 25).
- Dom x −9..7, y −5..7. Kamienny parter z 0..9 (wschodnia ściana schodzi do −4.6 w wodę), drewniane piętro szachulcowe
  z 9..15.5, wysunięte o 0.7 nad frontem, z belkami stropowymi i skrzynkami kwiatów. Dach dwuspadowy 54°, kalenica
  wzdłuż X, szczyt wschodni nad kołem. Lukarna z drzwiami do worków, wysięgnik z bloczkiem i wiszący worek
  (0.6, −8.25, z 10.7..12.3). Komin (−6.5, 4.6).
- **Koło nasiębierne `kolo_*`: środek (9.5, 0.8, 3.6), promień 6.5, szerokość 2.4** (x 8.3..10.7), 24 kubły, 2 × 8 ramion.
  Oś od x 5.15 (wewnątrz) do 13.3 (filar). Koło paleczne wewnątrz: środek (5.4, 0.8, 3.6), R 2.6, 28 zębów.
  W GLB origin węzłów `kolo_*` = (9.5, 3.6, −0.8).
- Koryto (młynówka górna) na kozłach: x 8.5..10.5, dno z 10.35, od y −0.3 do 14; zastawka z dźwignią na y 11.6.
  Kamienny filar z łożem osi x 11.6..13.2, y −0.4..2.0.
- `wal_a_*`: oś (4.15, 0.8), `zarna_a_*`: oś (1.1, 0.8).
- Wnętrze (x −8..6, y −4..6, podłoga z deskami z 0.12): podest (hurst) 3.8 × 3.8 × 1.4 pod żarnami (x −0.8..3.0, y −1.1..2.7),
  lej na koźle, rynna mąki do worka, waga na worki (−1, −3.25), skrzynia na ziarno (1..4.2, 4.6..6), stosy worków przy
  zachodniej ścianie, schody-drabina na strych (−4.2..−6.6, y 6.1), łańcuch wyciągu (−2.4, 1.2). Wolne przejście od
  drzwi (x −3.8..0.2, wys. 7.4) do żarn ma ok. 3 szerokości.
- Ganek: pomost x −6.4..2.4, y −8.2..−5, z 0.55 (2 stopnie z przodu), daszek na 4 słupach (okap z ≈ 7.2), ławka
  przy ścianie, stolik z chlebem i małym workiem, beczka z ziarnem, latarnie. **Hanna (miller_widow): stopy
  (−0.6, −6.6, 0.55), twarzą do −Y** (na ganku, obok drzwi).
- Przed młynem: 2 kamienie młyńskie oparte o ścianę (−8.1 / −6.8, −5.8), trzeci leży płasko (4.6, −6.6) z workiem,
  stos worków (4.8, −5.7), wóz z workami (−6.6, −11), płot nad nabrzeżem (x 7.2, y −12..−5.5). Szyld z kołem i kłosami
  na ramieniu na rogu (7.0, −4.2, z 8.2), skierowany na rzekę.
- **Światła A (6 PointLight, 255,186,110)**: latarnia przy drzwiach (−4.7, −6.35, 5.6) zasięg 14, Brightness 1.5;
  latarnia ganku (1.4, −7.6, 5.6) zasięg 14, Brightness 1.6; latarnia na filarze koła (12.6, −0.2, 3.8) zasięg 14,
  Brightness 1.5; wnętrze (−1.0, −1.6, 6.8), (−4.5, 3.4, 6.8), (−1.1, 3.8, 6.4) zasięg 14, Brightness 2.
- **Kolizja A** (klocki gry): podłoga, 4 ściany parteru grubości 1 do z 9 z otworem drzwi (x −3.8..0.2, do 7.4),
  pomost ganku (z 0.55) i stopnie, podest żarn (blok 3.8 × 3.8 × 2.4), skrzynia, stosy worków, wóz (4.6 × 4.2 × 3),
  filar koła i kozły koryta (słupy). Koło: CanCollide false (obraca się). Piętro i dach bez kolizji.

## Wersja A2: poprawki krytyka R08 (`vA2.glb`, `build.py A2`)
A2 zastępuje A (ten sam dom, ganek, wnętrze i prefiksy). Wpisy z sekcji A obowiązują poza tym, co niżej.
- Budżet: **19 255 trójkątów** (limit ≤ 25 000), 67 siatek, **6 PointLight** (limit ≤ 8). Bounds x −12.5..15.1,
  y −14.6..14.0, z −4.6..27.3.
- **Koło `kolo_*`: środek (11.0, 0.8, 3.6), promień 6.5, szerokość 3.0** (x 9.5..12.5). W GLB origin węzłów `kolo_*` =
  **(11.0, 3.6, −0.8)**. Oś od x 5.15 do 15.1, filar z łożem x 13.2..14.8 (y −0.4..2.0), latarnia filara (14.4, −0.2, 3.8).
  Koło paleczne, `wal_a_*`, `zarna_a_*` bez zmian. Koryto: x 9.7..12.3 (połowa szerokości 1.3), dno z 10.35.
- Nowa siatka **`woda_strumien__Glass`** (Transparency ok. 0.6, CanCollide false, nie obraca się): strumień z wargi koryta
  na kubły, wzdłuż koła po stronie −Y i spadający do wody (y ≈ −6.5) + 4 cienkie strugi. Piana `piana__SmoothPlastic`
  to płaskie plamy bez grubości na z −3.37.
- Worki: zaokrąglone, ze ściągniętą szyjką, sznurkiem (`lina__Fabric`) i opaską (`worki_pas__Fabric`).
  Mąka (`maka__SmoothPlastic`) to płaskie nieregularne plamy.
- Wnętrze: cokół z kamienia do z ≈ 1.2 (`bruk__Cobblestone` + nowa `kamien_wewn__Granite`), tynk wewnątrz od z 1.0.
  3 słupy z podwaliną, oczepem i zastrzałami: (−7.5, −0.4), (1.4, −3.5), (5.5, 4.6), przekrój 0.48, do z 8.85.
  Trzy wiszące latarnie wnętrza zmniejszone o 40% i podniesione pod strop (podstawa z 7.75): światła wnętrza teraz
  (−1.0, −1.6, 8.05), (−4.5, 3.4, 8.05), (−1.1, 3.8, 8.05), zasięg 14, Brightness 2.
- Wiek: tynk piętra `tynk__Plaster` = **#BFAD90** (było #CFC7B6). Pas zawilgocenia `kamien_wilgotny__Slate` (#4F4D49)
  na ścianie od rzeki do z ≈ 1.5 (nierówna krawędź), zanika na froncie i z tyłu w ok. 3 od rogu. Więcej ciosów na parterze.
- Nabrzeże frontowe przedłużone do y −14.6 (zamyka szczelinę z wodą między nabrzeżem a brzegiem przy rogu frontu),
  podwórze (`ziemia__Ground`) do y −14.0.
- Szyld przeniesiony z ramienia nad rzeką (kolidował z wysuniętym kołem) na róg frontu: ramię z (6.1, −5.0, z 8.2)
  w stronę ulicy (−Y).
- Kolizja: jak A, filar koła przesunięty na x 13.2..14.8, kozły koryta na x 11 ± 1.35; słupy wnętrza (0.5 × 0.5) z kolizją.
- Rendery: `vA2_1..4.png` (te same kadry co A).

## Wersja B: „Młyn Dwukołowy” (`vB.glb`)
- Budżet: **24 171 trójkątów** (limit ≤ 25 000), 76 siatek. Bounds x −13.1..12.8, y −14.9..16.6, z −4.6..33.0
  (chorągiewka wieży; kalenica z ≈ 27.7, schodki szczytów do ≈ 29.5).
- Dom x −9..7, y −6..13, dwie kamienne kondygnacje (0..9, 9..17) z gzymsem, przyporami i ciosami narożnymi, łukowe okna,
  kalenica wzdłuż Y, schodkowe szczyty od frontu i z tyłu z okrągłym oknem. Okrągła wieża na rogu (−9.4, −6.4), R 2.7,
  do z 21.5, z machikułami i stożkowym dachem do z 30.5. Łukowe drzwi x −3.2..1.2, wys. 8 (łuk do ≈ 9), nad nimi
  kamienny kamień młyński jako płaskorzeźba.
- **Dwa koła podsiębierne**: `kolo_a_*` środek **(9.3, −0.6, 1.6)**, `kolo_b_*` środek **(9.3, 9.8, 1.6)**, oba
  **promień 4.8, szerokość 2.3**, 16 łopat. Dół łopat w wodzie (z ≈ −3.5). W GLB origin = (9.3, 1.6, 0.6) i (9.3, 1.6, −9.8).
  Każde ma własną oś do łoża na zewnętrznej ścianie młynówki i własne koło paleczne wewnątrz (5.4, wy, 1.6), R 2.1.
- Młynówka: między ścianą domu (x 7) a zewnętrzną ścianą x 11.4..12.6 (korona z −0.2), y −7.5..16.5, woda z −3.4,
  filar między kołami y 4.45..4.75 (z koroną 4.3..4.9) z latarnią, zastawka na wale z kołowrotem i kładka na y 15.
- `wal_a_*` (4.15, −0.6), `zarna_a_*` (1.1, −0.6), `wal_b_*` (4.15, 9.8), `zarna_b_*` (1.1, 9.8).
- Wnętrze (x −8..6, y −5..12, posadzka kamienna): dwa zestawy żarn z kołami zębatymi i lejami wzdłuż wschodniej
  ściany, 2 kamienne kolumny z belkami stropu (x −2.6, y 2 / 7), stosy worków przy zachodniej ścianie, skrzynia na
  ziarno (−3..0.4, y 10.6..12), drabina (−5.6, y 9.2..11.9), łańcuch wyciągu. Przejście od drzwi wzdłuż osi x ≈ −1
  wolne na ≥ 3.
- Podest przed drzwiami: kamienny, x −6.2..4.2, y −9.4..−6, z 0.6, z daszkiem na 2 słupach, ławka, worki, mąka,
  2 latarnie na ścianie. **Hanna: stopy (0.8, −8.0, 0.6), twarzą do −Y.**
- Przed młynem: 2 kamienie młyńskie oparte (−7.5 / −7.9, −9.9 / −9.0), jeden leży (5.6, −10.4) z workiem, stos worków
  (5.4, −7.4), wóz z workami (−7.2, −12.6), płot nad nabrzeżem. Szyld na rogu (7.0, −5.0, z 8.6) w stronę rzeki.
- **Światła B (6 PointLight)**: latarnie przy drzwiach (−4.3, −7.4, 5.0) i (2.3, −7.4, 5.0) zasięg 14, Brightness 1.5;
  filar między kołami (9.2, 4.6, 2.0) zasięg 14, Brightness 1.4; wnętrze (−2.6, 1.2, 6.6), (−1.1, 2.0, 6.4),
  (−1.1, 7.2, 6.4) zasięg 14, Brightness 2.
- **Kolizja B**: podłoga, 4 ściany parteru do z 9 z otworem drzwi, wieża (walec R 2.7), podest i stopnie, 2 podesty żarn,
  kolumny, stosy worków, skrzynia, wóz, ściany młynówki i filar. Koła bez kolizji.

## Rendery
- `vA_1..4.png`, `vB_1..4.png` (Cycles 32 próbki, 1280 × 800): 1 front 3/4 z oczu gracza, 2 kamera gry z góry ok. 35°,
  3 sylwetka na jasnym tle, 4 wnętrze (bez `dach_`). Tło (trawa, rzeka, sąsiednie domy, sosny, góry, mgła) i jedno
  światło „Ambient” we wnętrzu są tylko w renderze. Poza tym są dokładnie światła z listy wyżej.

## Wersja A3: „to nie młyn” (`vA3.glb`, `build.py A3`)
A3 zastępuje A2 (ten sam dom, ganek, wnętrze, prefiksy). Wpisy z A i A2 obowiązują poza tym, co niżej.
- Budżet: **23 838 trójkątów** (limit ≤ 25 000), 72 siatki, **7 PointLight** (limit ≤ 8). Bounds x −12.5..17.6,
  y −14.6..19.7, z −4.6..27.3.
- **Koło `kolo_*`: środek (13.5, 0.8, 3.6), promień 6.5, szerokość 3.0** (x 12.0..15.0). W GLB origin węzłów `kolo_*` =
  **(13.5, 3.6, −0.8)**. Oś od x 5.15 do 17.6, filar z łożem x 15.7..17.3 (y −0.4..2.0), latarnia filara (16.9, −0.2, 3.8).
  Koło paleczne, `wal_a_*`, `zarna_a_*` bez zmian (wewnątrz). Koło stoi 6.5 od ściany wschodniej: na sylwetce
  z boku jest poza obrysem domu.
- **Koryto** na kozłach: x 12.2..14.8 (połowa szerokości 1.3), dno z 10.35 nad kołem (y −0.3..2.2), potem wznosi się
  o 3 do y 9 i biegnie do y 17 (dno z ≈ 13.5), kończy się skrzynią wodną x 11.6..15.4, y 17..19.6, z 13.3..15.7 na
  4 słupach. Zastawka z dźwignią na y 15.2. Kozły w rzece na y 5.2 / 9.4 / 13.2 / 16.4 (kolizja: słupy).
- **Woda `woda_*`: Transparency 0.45, CanCollide false** (dotyczy `woda__Glass` i `woda_strumien__Glass`).
  `woda_strumien__Glass` (#A9C8D8, Glass): łuk z wargi koryta na kubły w górnym kwadrancie (y −0.3 → −3.0,
  z ≈ 10.9 → 7.3), szerokość 1.6–1.7 (węższy niż koło 3.0), plus wąska struga (0.5) spod koła do wody na y ≈ −3.6.
  Piana `piana__SmoothPlastic` (bez kolizji) pod strugą, przy kole i pod skrzynią. Szprychy z kamery gry nie są zasłonięte.
- **Nabrzeże i filar**: `kamien_nabrzeze__Cobblestone` (#6C6A66, 2 tony ciemniej niż parter) na koronie i ścianie
  nabrzeża oraz filarze koła, pas wilgoci `kamien_nabrzeze_mokry__Slate` (#43443F) do z ≈ −2.
- **Worki**: pękate, kanciaste (przekrój „squircle”), szer. : gł. : wys. ≈ 1 : 0.8 : 1.2, osiadłe i przechylone,
  krótki wiązany czubek (sznurek `lina__Fabric` + supeł), bez stożka i bez opaski; na stojących płaski znak
  `worki_pas__Fabric` z przodu.
- **Mąka**: niskie wypukłe kopczyki w 3 odcieniach: `maka_ciemna__SmoothPlastic` (#D3CBBB, brzeg),
  `maka__SmoothPlastic` (#E4DFD3), `maka_jasna__SmoothPlastic` (#F1EEE7, wierzch). Bez kolizji.
- **Wycieraczka** `wycieraczka__Fabric` (#3A2A1F) przed schodkami ganku (x −3.1..−0.5, y −10.65..−9.45) zamiast
  jasnych płyt ścieżki. Bez kolizji.
- **Zachód (róg ulicy)**: kamień młyński R 1.6 oparty o ścianę zachodnią (środek ≈ (−9.9, −2.7, 1.65)), obok 2 worki,
  kamień z mchem i mąka. Kolizja: walec R 1.6 albo blok 0.6 × 3.2 × 3.2.
- **Tył**: wiata x −8.6..−2.4, y 7..11 (słupy na y 11, okap z ≈ 6.1, przy ścianie z ≈ 8.4), pod nią stosy worków
  (x −8.3..−4.9, y 8.0..10.4) i 2 worki; lukarna z wysięgnikiem nad tylną ścianą (x −2.6..0.6, z 15.3..18.7, `dach_`),
  bloczek i lina z workiem w powietrzu (−1.0, 9.45, z 7.75..9.3), paleta z workami pod nią (−1.0, 9.45).
  Kolizja: słupy wiaty, stosy worków (bloki), paleta. Lukarna i wysięgnik bez kolizji (dach).
- **Światła A3 (7 PointLight, 255,186,110)**: jak A2 (latarnia filara teraz (16.9, −0.2, 3.8)) + latarnia pod wiatą
  (−2.7, 10.45, 4.6) zasięg 12, Brightness 1.4.
- Rendery: `vA3_1..5.png`: 1 front 3/4 z oczu gracza, 2 kamera gry, 3 sylwetka z boku (z SE, 52/−58), 4 wnętrze,
  5 tył/zachód z ulicy (z ok. 34, wysokość oczu 6).

## Wersja A4: niska młynówka i woda (`vA4.glb`, `build.py A4`)
A4 zastępuje A3 (dom, koło, ganek, wnętrze, tył, światła i kolizje domu bez zmian). Wpisy z A, A2 i A3 obowiązują poza tym, co niżej.
- Budżet: **24 347 trójkątów** (limit ≤ 25 000), 75 siatek, **7 PointLight** (limit ≤ 8, te same co A3). Bounds
  x −12.5..17.6, y −14.6..15.1, z −4.6..27.3.
- **Koryto poziome i chudsze**: x 12.2..14.8, dno z **10.35** (górna krawędź ścian z ≈ 11.4), od wargi nad kołem
  (y −0.3) do y 13.4. Bez wznoszenia i bez skrzyni wodnej na słupach. **2 kozły w rzece** na y **5.2** i **9.4**
  (słupy 0.36 × 0.36, zastrzały, kamienne stopy). Zastawka z dźwignią na y 11.9.
- **Grobla (kamienny jaz)** w poprzek odnogi: x 7.0 (nabrzeże) .. 16.2, y 13.0..14.6, korona z ≈ 11.4..11.7, koryto
  wchodzi w kanał w koronie. Dwa łukowe przepusty dla rzeki (x 7.9..11.8 i 12.7..15.4, wierzchołki z ≈ 5.5).
  Materiały `kamien_nabrzeze__Cobblestone`, `kamien_nabrzeze_mokry__Slate` (stopy i pas wilgoci), `kamien_ciemny__Slate`
  (korona, gzyms, kliny łuków). **Kolizja: filary grobli (3 bloki do z 10.35) i korona**; przepusty otwarte (woda).
- **Woda `woda_*` w A4: Transparency 0.3, CanCollide false** (`woda__Glass`, `woda_strumien__Glass`,
  `woda_strumien_brzeg__Glass`, `woda_spieniona__Glass`; `woda_smugi__SmoothPlastic` i `piana__SmoothPlastic` bez kolizji,
  Transparency 0).
  - `woda_strumien__Glass` (#3E8E8C, ton rzeki): z wargi koryta łukiem **R 6.7, 6 segmentów (105°..177°)** po kubłach,
    szerokość 1.9; spod koła (kąt 190°) **struga szer. 2.0–2.35** do wody na y ≈ −6.4. Obie mają jaśniejsze krawędzie
    `woda_strumien_brzeg__Glass` (#A4D6CF).
  - `piana__SmoothPlastic`: 5 niskich wypukłych kopczyków (R 0.75–1.25, wys. 0.18–0.32) przy uderzeniu strugi i pod kołem.
  - `woda_spieniona__Glass` (#62B0AA): pas jaśniejszej wody w dół nurtu, x ≈ 12..15, y −3..−12, z = lustro + 0.02.
  - `woda_smugi__SmoothPlastic` (#D3E4E1): 7 wąskich podłużnych smug piany wzdłuż nurtu (y −4..−12), z = lustro + 0.05.
- Rendery `vA4_1..5.png`: kadry jak A3.
