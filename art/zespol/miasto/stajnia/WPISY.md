# miasto.stajnia v1 (R07): wpisy dla integracji (dyrektor-tech)

Dwie wersje do wyboru przez właściciela: **A** (`vA.glb`) klasyczna stajnia szachulcowa na kamiennej podmurówce,
**B** (`vB.glb`) wielka stodoła-stajnia z okrągłym (łukowym) dachem, rzeźbionymi końskimi głowami na szczycie
i krytą ujeżdżalnią. Jedno źródło: `build.py A|B [render N]`.

## Wspólne
- Każda siatka nazwana `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem (paleta STYL.md C,
  słoma w stonowanych odcieniach #BFA76A / #A38C52 / #8A7546 / #D3C18C, siano #8E8A55). GLB bez świateł i tekstur.
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (ulica, wejście) = Blender −Y = GLB **+Z**. 1 jednostka = 1 stud.
  Środek modelu = środek działki, podłoga z = 0 (podwórze i padok z ≈ 0, posadzka przejścia z 0.12). Pozycje niżej w
  układzie Blendera.
- **`dach_*` (chowane, gdy gracz jest w środku)**: wszystkie siatki z prefiksem `dach_` (dach, gont, listwy, okap,
  krokwie / żebra, szczyty powyżej okapu, wystawka ze strychem i drzwiami strychu, wysięgnik wciągarki, wiatrowskaz,
  w B także wieżyczka wentylacyjna i dach ujeżdżalni). Gra chowa po prefiksie, nie po liście.
  Zostają widoczne: belki wiązarów nad przejściem, stryszek nad boksami z belami, lampy, wisząca bela.
- Działka w `Data/Town/city.luau` to dziś `stajnia` 36 × 22 w (424, 104); model ma ok. 32 × 25 (z płotem i kamieniami),
  czyli jest o ok. 4 węższy i o 3 głębszy niż działka: do sprawdzenia przez teren-kompozytora, czy z tyłu jest
  miejsce (inaczej przesunąć środek o 1.5 do przodu).
- NPC: dziś `npcExtra.stablemaster` (−6, −16) i `trainer` (+6, −16) względem środka działki. Nowe miejsca niżej
  (przed wejściem, twarzą do ulicy = −Y Blendera / +Z GLB).

## Wersja A: „Stajnia pod Podkową”
- Budżet: **19 653 trójkątów** (limit ≤ 20 000), 49 siatek. Bounds modelu x −18.1..16.8, y −14.3..14.3, z −0.7..23.8.
- Hala 21 × 13 (x −15..6, y −1..12), podmurówka z kamienia z = 0..2.6, ściany szachulcowe do okapu z = 10, dach 52°
  z okapem 1.9 (niski okap z ≈ 8), kalenica z ≈ 18.8. Wystawka nad wrotami (x −9..0) z drzwiami strychu
  (z 10.3–12.8), wysięgnik wciągarki z bloczkiem (−4.5, −5.1, 14.4), lina i wisząca bela (dół z ≈ 10.1, 1.5 studa
  nad nadprożem wrót). Szczyt wystawki: skrzyżowane rzeźbione końskie głowy. Wiatrowskaz z koniem (4.2, 5.5, 19.2).
- Wejście: wrota przesuwne (otwarte, skrzydła odsunięte na szynie) — otwór x −8..−1 (7 szer.), wys. 8.6. Drugie
  wyjście na padok we wschodniej ścianie: otwór y 0.6..4.6 (4 szer.), wys. 7.6, z otwartymi połówkami drzwi.
- Przejście (do chodzenia): x −14..5, y 0..5.6, bruk; wolne na całej długości (bele przy wschodnim wyjściu zajmują
  y 0.3..1.7, zostaje 3.9). Boksy (4): x −14..5, y 5.6..11, każdy 4.75 szer., z drzwiczkami (2 otwarte), żłobem,
  drabinką na siano, wiadrem, ściółką, tabliczką i podkową. Kącik siodlarski na zachodniej ścianie: 2 siodła na
  wspornikach, uzdy na kołkach, zwój liny, 4 podkowy, skrzynia. Stryszek nad boksami z = 10..10.4 z barierką
  i belami, drabina (3.9, 3.4..5.25).
- Podwórze (y −12.5..−1): wóz z belami (−12.6, −5), stos bel przy ścianie (4, −3.1), snopki, koryto drewniane
  i drąg do uwiązywania koni (−8.4, −9.3), wiadra, kupka słomy, szyld na ramieniu (5.6, −1 → −4, z 9).
  Padok (x 6.5..15.5, y −12.5..12.4): płot z żerdzi z bramą (front, otwarta), kamienne poidło (13.6, 5),
  okrągły paśnik z sianem (11, −1.5), drugi drąg (11.2, −10.6), kamień do wsiadania (8.8, 9.5).
- **NPC A**: koniuszy (stablemaster) stopy (−2.2, −6.2, 0), trener petów (1.6, −8.6, 0), oba twarzą do −Y.
- **Światła A (6 PointLight, 255,186,110)**: latarnie przy wrotach (−12.6, −2.2, 6.2) i (3.4, −2.2, 6.2) zasięg 14,
  Brightness 1.6; latarnie w przejściu (−9.25, 2.6, 6.6) i (0.25, 2.6, 6.6) zasięg 14, Brightness 2; latarnia pod
  wysięgnikiem (−2.9, −1.95, 11.6) zasięg 14, Brightness 1.5; latarnia przy bramie padoku (7.2, −11.6, 4.6) zasięg 12,
  Brightness 1.4. Okna boksów, okienko zachodnie i rdzenie latarń: tylko Neon.
- **Kolizja A** (klocki gry, nie siatka): podłoga; 4 ściany hali grubości 1 do z 10 z otworami wrót (x −8..−1, do 8.6)
  i wschodnich drzwi (y 0.6..4.6, do 7.6); ścianki boksów (x −9.25 / −4.5 / 0.25, y 5.7..10.75, wys. 4.4) i front
  boksów (y 5.5..5.8, wys. 4.3, drzwiczki CanCollide = false, żeby gracz mógł wejść do boksu); stryszek jako płyta
  19 × 5.6 na z 10..10.4 (drabina = rampa 1.4 × 2 opcjonalnie); wóz (blok 4.6 × 4.2 × 3), stos bel (2.6 × 4.3 × 3.4),
  koryta, poidło, paśnik (walec r 1.9), płot padoku jako ściana wys. 3.6 z otworem bramy (x 10.7..14.5 na y −11.6).
  Dach: jeden klin lub brak (gracz tam nie dojdzie).

## Wersja B: „Wielka Stodoła Koniarzy”
- Budżet: **19 918 trójkątów** (limit ≤ 20 000), 48 siatek. Bounds x −17.1..16.9, y −13.4..14.0, z −0.8..30.5
  (z wiatrowskazem; kalenica łuku z ≈ 21.7, końskie głowy do z ≈ 26).
- Stodoła 14 × 18 (x −6..8, y −6..12), podmurówka z = 0..1.8, ściany z desek z listwami do okapu z 7.2, dach łukowy
  (pół-elipsa 7.6 × 14.5, rozchylony okap do x ±8.85), wieżyczka wentylacyjna z wiatrowskazem (1, 3). Szczyt frontowy:
  skrzyżowane deski szczytowe zakończone dwiema dużymi końskimi głowami (rzeźba ludowa, bez symboli religijnych),
  na tylnym szczycie jedna głowa. Wrota łukowe x −2.5..4.5 (7 szer.), wys. 8.4 (łuk do 10.2), skrzydła otwarte
  płasko na fasadę; zwornik z kamienia ze złotą podkową. Drzwi strychu z 12..15.2, wysięgnik z bloczkiem
  (1, −10.4, 17.3), lina i wisząca bela (dół z ≈ 11), latarnia pod wysięgnikiem.
- Przejście: x −5..3, y −5..11, bruk, wolne do tylnych drzwi (x −0.8..2.8, wys. 7.2) i do ujeżdżalni przez dwa szerokie
  otwory w zachodniej ścianie (y −3.5..2.5 i 4.5..10.5, wys. 6.4). Wiązary nad przejściem z 7.4..8.0 (prześwit 7.4).
  Boksy (4) wzdłuż wschodniej ściany x 3..7, y −5..11 (po 4 studa), wyposażenie jak w A. Stryszek w kształcie L:
  nad boksami (x 3..7) i nad tyłem (y 7.6..11) na z 8..8.4, z barierką, belami i drabiną (−3, 6.1..7.65).
  Kącik siodlarski: siodło na ściance zachodniej (y 3.5), drugie przy wrotach (−4.4, −5), uzdy, lina, podkowy, skrzynia.
- Kryta ujeżdżalnia (x −15.6..−7.6, y −8..12.4): otwarta hala na 12 słupach z mieczami, dach dwuspadowy 33°
  (okap z 7.8, kalenica z ≈ 11.1, cały `dach_`), piaszczysta podłoga z koleinami, deski odbojowe i poręcz od zachodu,
  dwie przeszkody (stacjonata i krzyżak), beczka, bele.
- Podwórze: wóz z belami (−6.4, −10.3), stos bel (7.6, −8.6), snopki, dwa słupy z latarniami przy wejściu
  (−3.4, −8.1) i (5.4, −8.1). Padok (x 9.5..15.5): płot z bramą od frontu, drąg z korytem (12.6 / 13.6, 6.4),
  kamienne poidło (12.6, −2.6), okrągły paśnik (12.4, 1.8).
- **NPC B**: koniuszy (−1.6, −9.0, 0), trener (3.6, −9.4, 0), twarzą do −Y (między słupami latarń, przed wrotami).
- **Światła B (6 PointLight, 255,186,110)**: latarnia pod wysięgnikiem (1.0, −8.6, 13.6) zasięg 16, Brightness 2;
  latarnie na słupach (−3.4, −8.1, 5.0) i (5.4, −8.1, 5.0) zasięg 12, Brightness 1.4; latarnie w przejściu
  (0, −3.6, 5.8) i (0, 0.9, 5.8) zasięg 14, Brightness 2; ujeżdżalnia (−11.6, 2.0, 6.6) zasięg 16, Brightness 1.8.
- **Kolizja B**: podłoga; ściany boczne grubości 1 do 7.2 (zachodnia z dwoma otworami do ujeżdżalni), szczyty jako
  ściany grubości 1 do z 7.2 z otworem wrót (x −2.5..4.5, do 8.4) i tylnych drzwi; boksy jak w A (ścianki y −1 / 3 / 7,
  x 3.2..6.75); stryszek dwie płyty na z 8..8.4; słupy ujeżdżalni (0.7 × 0.7), deski odbojowe od zachodu (wys. 1.7),
  przeszkody CanCollide = false (dekoracja); wóz, stos bel, płot padoku (wys. 3.6, otwór bramy x 10.5..14.0).
  Dach łukowy bez kolizji.

## Rendery
- `vA_1..3.png`, `vB_1..3.png` (Cycles, Standard, 1280 × 800): 1 front 3/4 z wysokości oczu, 2 tył / bok z góry,
  3 w przejściu. Tło (trawa, ulica, sąsiednie domy, sosny, góry, mgła) i jedno szerokie światło „Ambient” we wnętrzu
  istnieją tylko w renderze; poza tym dokładnie 6 świateł z listy wyżej.

## Wersja A2 (R07, po krytyku): A + poprawki — `vA2.glb`, `build.py A2 [render N]`
- Budżet: **19 915 trójkątów** (limit ≤ 20 000), 57 siatek. Bounds x −18.2..16.8, y −9.8..14.3 (podłoga podwórza
  od y −9.5, z tyłu poza 12.5 wystaje tylko okap dachu), z −0.6..26.8 (wiatrowskaz na wieżyczce).
- Bele: każda to fazowany blok (faza 0.2), wierzch jaśniejszy `sloma_jasna` #D3C18C, prasowane końce o ton ciemniejsze
  z kępkami słomy, 2 pasy sznurka #5E4A30 szer. 0.15 (`sznurek__Fabric`). Bela na wciągarce słomiana (StrawA)
  na cienkich pętlach liny zamiast płaskich desek. Stos przy zachodnim szczycie i ładunek wozu: schodki 3-2-1.
  3 snopki przy okrągłym paśniku w padoku.
- Konie (nowe siatki `kon_kasztan__SmoothPlastic` #7A5236, `kon_siwy__SmoothPlastic` #A9A398,
  `kon_gniady__SmoothPlastic` #4A3528, `grzywa__Fabric` #1F1813, `grzywa_jasna__Fabric` #6B645A,
  `latka__SmoothPlastic` #D8D2C4): kasztan i siwek wyglądają nad zamkniętymi drzwiczkami boksów 2 i 3 (x −6.6
  i −2.3, widać je z ulicy przez wrota; drzwiczki tych boksów zamknięte, CanCollide jak w A), gniady koń w padoku
  (9.9, −5.0), bokiem do ulicy, głowa w górze. Konie to dekoracja: bez kolizji (albo jeden klocek 5 × 1.8 × 4
  dla konia w padoku), bez animacji; jeśli gra ma swoje modele koni (wierzchowce), można je podmienić.
- Dach: 6 regularnych listew na połać zamiast pasów gontu i losowych łat (−490 tris); na kalenicy wieżyczka
  wentylacyjna z żaluzjami i daszkiem (jak w B) z wiatrowskazem, środek (1.6, 5.5), cała `dach_`.
- Wnętrze: tynk od środka `tynk_wewn__Plaster` #9C9382 (jednostronna skóra na wewnętrznej ścianie, ciemniejsza niż
  zewnętrzny #CFC7B6), słupy #3B2A1F co ok. 3 studa, oczep i rygiel na z 6.5–6.9. Wewnętrzna strona szczytów też
  `dach_tynk_wewn`.
- Podwórze krótsze o 3 (y −12.5 → −9.5): wóz (−12.6, −3.4) dyszlem do ulicy, koryto i drąg (−7.4, −6.65 / −7.65),
  płot padoku od frontu na y −8.6 (brama otwiera się do środka), drąg padoku przeniesiony na tył (12.0, 10.7).
- **NPC A2**: koniuszy (−2.2, −5.4, 0), trener (1.8, −7.0, 0), twarzą do −Y.
- **Światła A2**: jak w A, tylko latarnia przy bramie padoku na (7.2, −8.6, 4.6). Razem 6.
- **Kolizja A2**: jak w A, z poprawkami: front podwórza y −9.5, płot padoku y −8.6 (otwór bramy x 10.7..14.5),
  koryto (−7.4, −6.65), drąg w padoku (12.0, 10.7), wóz blok 4.6 × 4.2 × 3 w (−12.6, −3.8).
- Rendery `vA2_1..3.png`.

## Wersja A3 (R07, druga runda krytyka): A2 + poprawki — `vA3.glb`, `build.py A3 [render N]`
- Budżet: **19 943 trójkątów** (limit ≤ 20 000), 58 siatek. Bounds x −18.1..16.8, **y −9.5..12.5 (22, mieści się
  w działce 22)**, z −0.6..26.8. Światła: bez zmian względem A2 (6 PointLight).
- Siwek (boks 3): przesunięty 0.8 w stronę przejścia, głowa 0.5 wyżej, szyja z grzywą `grzywa_jasna` #6B645A nad
  drzwiczkami jak u kasztana; sierść `kon_siwy__SmoothPlastic` **#8E887E** (było #A9A398).
- Przejście: nowa siatka `bruk_wewn__Cobblestone` #625F5A (o 2 tony ciemniej niż bruk podwórza), wzdłuż frontów boksów
  pas ściółki `sloma_ciemna` #A38C52 (x −13.9..4.9, y 4.45..5.45, z do 0.17, chodzi się po nim). Tynk od środka
  `tynk_wewn__Plaster` **#867E6E** (było #9C9382). Skóra tynku była poprawna (normalne do środka, y 0.02 przed
  ścianą); wrażenie „jednej jasnej płaszczyzny” dawała kamera 1.2 od ściany. Render 3 stoi teraz w osi przejścia.
- Przy wschodnim wyjściu: stos 3-2-1 mniejszych bel (1.8 × 1.05 × 0.92) pod ścianą frontową, x −0.3..3.0,
  y 0.3..2.1, schodki w dół na zachód; zostaje 3.5 przejścia (do wyjścia na padok 3.1, bo drabina na x 3.9).
  Kolizja: blok 3.3 × 1.8 × 2.8 w (1.35, 1.2) zamiast dawnego 2.6 × 1.4 × 2.3.
- Wszystkie bele: pasy sznurka 0.25 (było 0.15); kępki na końcach 2 źdźbła zamiast 3 (trójkąty).
- Dach: 5 listew na połać (było 6). Tylny okap 0.15 za ścianą (było 1.9), okap od frontu bez zmian.
- Zachodni (tylny) szczyt: drzwi strychu (otwór x −15.2, y 4.55..6.45, z 10.85..13.4) z ościeżnicą, otwartym
  skrzydłem płasko na szczycie, wystającą belą i krótkim wysięgnikiem na z 14.25..14.85; wszystko `dach_`.
  Słupek środkowy szczytu zaczyna się dopiero nad drzwiami (z 14.2).
- Padok: brama otwarta do środka o ok. 80° (skrzydło od zawiasu (14.5, −8.6) do (13.9, −5.0)); kupka słomy
  odsunięta z bramy na (11.6, −7.0). Płot z tyłu na y 12.0 (było 12.4); kamienie (15.6, −8.0), (14.8, 10.8),
  (−15.8, −8.0), (6.0, 11.1); dyszle wozu krótsze (koniec y −9.15), wóz (−12.6, −3.25).
- Zabrane trójkąty: 1 bela mniej na stryszku (stos środkowy 2-1), mniej źdźbeł na podłodze podwórza / boksów.
- Rendery `vA3_1..3.png`.

## Wersja A4 (R07, trzecia runda krytyka): A3 + poprawki — `vA4.glb`, `build.py A4 [render N]`
- Budżet: **19 921 trójkątów** (limit ≤ 20 000), 58 siatek. Bounds x −17.8..16.8, y −9.5..12.5 (22), z −0.6..26.8.
  Światła: 6 PointLight (zmienione pozycje niżej).
- Bele (życzenie właściciela): ostry prasowany blok, faza **0.06** (było 0.2); sznurek `sznurek__Fabric` **#8A6E45**,
  pasy **0.12** (było 0.25), przy fazie 0.06 owinięte prostokątem (4 ściany, spód ukryty); na obu końcach 4 warstwy
  prasowania: płaski koniec + dwa pasy (2. i 4. od góry) wystające 0.03 w tonie `sloma_stara` / `sloma_ciemna`.
  Bez kępek słomy na końcach i na wierzchu.
- Koń w padoku (`kon_gniady` **#5A3F2E**, było #4A3528): beczka zwężona u góry (przekrój jajowaty), węższe lędźwie,
  szyja zaczyna się wąsko nad piersią (talia), 4 nogi-słupki (trójboczne, kolano / staw skokowy) z ciemnymi kopytami,
  latka na pysku; stoi w (9.6, −5.6), obrócony 0.15 rad w stronę ulicy, nogi widać między żerdziami.
  Wszystkie konie: głowa z okrągłą żuchwą, wąskim grzbietem nosa i miękkimi chrapami, ciemne nozdrza i linia pyska.
- Front: latarnie przy wrotach przeniesione na słupy wrót (−7.9 i −1.1, y −1.45 → ramię do y −2.35), o 1 wyżej
  (rdzeń z ≈ 6.8..7.6); trzecia latarnia w przejściu na osi wrót (−4.5, 2.6), widać ją przez wrota.
- **Światła A4 (6 PointLight, 255,186,110)**: latarnie wrót (−7.9, −2.35, 7.2) i (−1.1, −2.35, 7.2) zasięg 14,
  Brightness 1.5; przejście (−4.5, 2.6, 6.6) zasięg 14, Brightness 2.2 i (0.25, 2.6, 6.6) zasięg 14, Brightness 2;
  wysięgnik (−2.9, −1.95, 11.6) i brama padoku (7.2, −8.6, 4.6) bez zmian. Latarnia (−9.25, 2.6) świeci tylko Neonem.
- Wewnętrzna ściana frontowa na zachód od wrót: 2 dodatkowe słupy #3B2A1F (x −13.2, −10.3; razem z dawnymi co ok.
  1.5–3), zastrzał, listwa z 3 kołkami: chomąto (skóra + okucie), uzda, oparte widły (−9.4, 0.7).
- Dach: 4 listwy na połać (było 5). Inne oszczędności: kraty boksów 3-boczne, mniej źdźbeł na podłogach, woda
  w wiadrach jako płaski 8-kąt, słupki latarń bez denek, 2 tylne kamienie niższe.
- Rendery `vA4_1..3.png`.
