# Plac Próby (miasto.plac-proby, R15): wpisy dla integracji

Plac szkoleniowy wojownika na tarasie za koszarami (wiersz „Wojownik / Plac Próby” w `NPC-MIEJSCA.md`, taras ok.
(-235, -262), y 16). Prefab `city_trainingyard_01`, prefiks siatek `prb`. Jedno źródło dla obu wersji:
`python3 art/zespol/miasto/plac-proby/build.py --version 1|2 [--render 1,2,3,c1,c2] [--samples 24]`, montaż
`--version N --karta`. Rendery Cycles 24 próbki + OIDN, 1280×800: `vN_1` 3/4 z przodu (wieczór), `vN_2` bok od zachodu
(od strony urwiska tarasu), `vN_3` detal (manekiny / kwintany). Zbliżenia do kontroli kształtów: `vN_c1` (kwintana z
kierunku szarży), `vN_c2` (manekiny). Karta `vN_karta.jpg` 1280×1080. Koszary, zamek na klifie, miasto w dole, sosny
i góry są tylko w scenie renderu (nie w GLB).

## Wspólne
- Plac 28×36 (x −14..14, y −18..18 w Blenderze), płaski. Front = Blender −Y = krótsza krawędź od strony koszar z wolnym
  wejściem między dwoma kamiennymi filarami (v1: 10.0 szer., v2: 8.8 szer.). **W GLB (Y w górę):** front = −Z, pivot
  (0, 0, 0) = środek placu na poziomie piasku. Klepisko placu ma wierzch z −0.04, piasek / płyty 0.00–0.03; obrzeże
  klepiska (cokół tarasu) schodzi do −0.9, rów do −0.9.
- Jedna siatka = jeden materiał, nazwy `prb_<materiał>__<MateriałRoblox>` (34 siatki). Bez tekstur, **0 świateł**;
  Neon tylko w koszach ognia (`ogien` #FF9A45, `zar_ciemny` #E0662A).
- Kolory ze STYL.md C: kamień 3 odcienie + ciemny cokół (#7E776C / #6A6359 / #8C857A / #55504A), piasek #A79E86 i
  udeptany #8E866F, klepisko #5F5242, ciemne drewno #3B2A1F / #4E3A2B, pale #4A3828, słoma #A8955E, worki #7E6C52,
  chorągwie czerwień #7A2B26 + żelazo #4A4D55, tarcze #6A2A26 / #1E2A44 / #2F4652 / #B8AE96, złoto #C9A050.
- Kontrola briefu: kwintana = słup na trzech ukośnych nogach, obrotowy bęben z kołpakiem, ramię LEŻY na słupie i ma
  dwa końce: tarcza (podział w słup, bez krzyża) przykręcona pionowo na jednym końcu, worek z piaskiem LEŻY na drugim
  końcu przypasany paskiem; nic nie zwisa. Manekiny = snopek słomy na palu z trzema ukośnymi nogami (Y z góry, bez X),
  worek-głowa w starym hełmie (kapelusz żelazny, stożkowy, czepiec z kolczym kołnierzem; bez nosala i wizjerów),
  słomiane ręce zwisają wzdłuż tułowia, brak poziomej poprzeczki. Miecze drewniane OSTRZEM W GÓRĘ, jelec okrągły
  (talerz), rękojeści i jelce schowane w deskach stojaka (grzebień ostrzy, żadna listwa nie krzyżuje ostrzy). Tarcze
  herbowe tylko z podziałami (w słup, w pas, krokiew, skos, głowica z bezantem, bordiura z rombem), bez krzyży.
  Chorągwie przytroczone wzdłuż drzewca (bez poprzeczki u góry). Palisada: pale pionowe, dwie poziome żerdzie po
  wewnętrznej stronie, z zewnątrz pojedyncze ukośne podpory. Skrzynie brak; bele słomy z dwoma sznurami (bez krzyża).
- Kolizje: klepisko, piasek i płyty jako podłoga; chorągwie, sznury i ręce manekinów bez kolizji (CanCollide false).
- Światła do dodania w grze (opcjonalnie, PointLight 255,186,110, zasięg ~18, wg STYL.md) w koszach ognia: pozycje niżej
  w osiach Blendera (x, y, z) → Roblox (x, z, −y) względem pivota.

## v1 „Krąg pojedynków” (`v1.glb`)
- **6 580 trójkątów** (limit 7 000), 34 siatki. Obwiednia x −15.1..16.3 (z ukośnymi podporami palisady na zewnątrz),
  y −19.4..19.0, z −1.0..10.9 (gałka chorągwi). Środek obwiedni w pionie 4.95 → w Roblox przesuń o −4.95 w Y, żeby
  piasek był na 0.
- Krąg pojedynków: środek (−3, 4), piasek r 7.05 (z 0), obrzeże z 30 pełnych bloków r 7.0..7.9 do z 0.48 (trzy
  odcienie, mech), przerwa-wejście od strony bramy. Ścieżka z płyt od bramy (0, −18) do kręgu.
- Zachód (x −14.45) i przód / tył: niski murek tarasu z dużych bloków (wys. ~1.25) na ciemnym cokole. Wschód
  (x 13.95): palisada (45 pali, wys. ~7.6 z ostrzem) z 7 tarczami herbowymi na wewnętrznej stronie (z ~4.3–4.65).
- Brama: filary (±5.9, −18.45) do z 3.4 z chorągwiami; kosze ognia (±6.6, −15.4), płomień z ≈ 4.4.
- Kwintany: (−10.6, −13.2) obrót 0.35 rad, ramię z 5.45; (−8.4, −6.6) obrót 1.25 rad, ramię z 4.85. Wokół nich udeptany
  piasek.
- Rząd 4 manekinów: y ≈ −10.6, x 3.4 / 6.05 / 8.7 / 11.35 (twarzą do bramy, wys. ~5.6), jeden w czerwonym kaftanie.
- Równoważnia: rów x 8.2..11.2, y −1..11, głęb. 0.9 (deskowane ściany, kołki, błoto), bal z 1.05 nad rowem na
  kozłach (nogi zbiegają się pod balem) i podpórka w środku.
- Tył: 2 stojaki z mieczami (−5.6, 16.2) i (1.2, 16.2), kozioł z dwiema okrągłymi tarczami (8.3, 16.6), dwie wysokie
  chorągwie przy kręgu (−11.2, 12.6) i (5.4, 12.6). Przy murku: ława (−12.7, 3.2), beczka z wodą (−12.6, 7.6), beczka z
  kijami i włóczniami (−12.5, 14.6); bele słomy przy palisadzie (12, −15).

## v2 „Podest i tor przeszkód” (`v2.glb`)
- **6 894 trójkąty** (limit 7 000), 34 siatki. Obwiednia x −15.4..15.0, y −19.4..20.4 (podpory palisady z tyłu),
  z −1.0..10.9. Środek obwiedni w pionie 4.95.
- Podest pojedynków: ośmiokąt kamienny, środek (1.6, 7.0), promień 7.1, wys. 1.35 (piasek na z 1.35), dwa rzędy bloków
  (dolny ciemny), wieniec płyt z mchem, 3 stopnie od przodu (y −2.4..0.4, szer. ~5.2). Lina na 8 słupkach na
  narożach (otwarta nad schodami). Przed schodami kosze ognia (−2.3, −1.2) i (5.5, −1.2), płomień z ≈ 4.1; dwie
  chorągwie na tylnych narożach podestu.
- Tor przeszkód (zachód, pas ciemnego piasku x −13.6..−7.6): 2 płotki z bali (y −14, −10.4), 5 pieńków (y −7..−1),
  rów x −12.3..−9.3, y 1..10 z balem na kozłach, ścianka do wspinaczki 4.2×3 (y 13.2) z chwytami i podporami.
- Pas szarży (wschód, piasek x 7.6..13.4, y −17..−1.6): kwintany (10.6, −12.6) i (10.4, −5.6), ramiona w poprzek pasa.
- Manekiny wzdłuż wschodniego murka: x ≈ 12, y 1.6 / 4.5 / 7.4 / 10.3, twarzą na zachód (do podestu).
- Tył (y 18.1): palisada z 6 tarczami, pod nią wiata z bronią (x 0.6..9.6, dach z 5.9 do 4.2) z dwoma stojakami
  mieczy. Brama (±5.3, −18.45), filary z chorągwiami; ława (−5.9, 5.0), beczka z wodą (−6.0, 9.4).

## Dla dyrektora-tech
- Do `Data/Town` / importu: prefab `city_trainingyard_01` na tarasie Placu Próby; tunel „Przejście Przysięgi” i schody
  z dziedzińca robi teren-kompozytor (wejście = front, −Y w Blenderze).
- 3–4 ćwiczących rekrutów z planu NPC-MIEJSCA to dekoracja w grze (nie w GLB): miejsca w kręgu / na podeście i przy
  manekinach.

## v3 „Podest i tor” poprawiony (`v3.glb`, na bazie v2, uwagi krytyka R15)
- **6 919 trójkątów** (limit 7 000), 38 siatek. Obwiednia x −15.1..15.1, y −19.4..20.4, z −0.9..10.9 (gałka chorągwi).
  Pivot (0, 0, 0) = środek placu na poziomie piasku; środek obwiedni w pionie 5.0 → w Roblox przesuń o −5.0 w Y.
- Kwintany: słup kończy się POD ramieniem na obrotnicy (żelazna płyta 1.2×1.2 + drewniany czop), ramię LEŻY na czopie,
  pochylone 9° / 8°, końce nierówne (tarcza 1.6, worek 2.2); nic nie wystaje nad ramię przy słupie (sprawdzone z
  przodu, z boku i od wejścia: bez „+” i „T”). Pozycje (10.6, −12.6) obrót 0.12 rad i (10.4, −5.9) obrót 0.73 rad
  (35° względem pierwszej).
- Manekiny: snopki słomy (8-boczny stożek z nierównymi zgrubieniami, rozszerzony dół, węzeł-głowa pod hełmem),
  3 sznury, ramiona = zwisające wiązki bez dłoni i łokci; słoma ciemniejsza o ~25 % (`snop` #7E7046, `sloma`
  #7E7046, `sloma_ciemna` #5E5032). Tabardy bez broni: czerwony z żelaznym pasem, żelazny z czerwono-żelazną
  szachownicą 2×2, czerwony z żelaznym rombem; jeden manekin bez tabardu.
- Dwa stojaki z drewnianymi mieczami OSTRZEM W GÓRĘ przy schodach podestu, widoczne od wejścia: (−4.9, −1.0) 6 mieczy,
  (8.3, −0.6) 5 mieczy, ostrza 2.4–2.6. Wiata z tyłu ma teraz kozioł z tarczami.
- Rów pod równoważnią głęb. 0.6, dno ciemniejsze (`bloto` #2F2821). Grunt przybrudzony plamami w 3 odcieniach
  (`ziemia_ciemna` #4C4135, `ziemia_jasna` #6C5E4B, błoto), piasek w 2–3 (`piasek_brudny` #857B65), kamień obrzeża
  w wyraźnych 3 odcieniach (#78716A / #5C554C / #968E7F + cokół). Ogień w koszach miękki (gładkie cieniowanie,
  zaokrąglone języki, Neon #FF8A38 / żar #C4501E, słabsza emisja).
- Budżet: palisada 25 pali (r 0.6, 4 boki) zamiast 33.
- Kosze ognia (światła opcjonalne w grze): (−2.3, −1.2, 4.1) i (5.5, −1.2, 4.1) w osiach Blendera.

## v4 „Podest i tor”, druga poprawka (`v4.glb`, na bazie v3, uwagi krytyka v3 = 3.6)
- **6 981 trójkątów** (limit 7 000), 41 siatek. Obwiednia x −15.0..15.2, y −19.4..20.4, z −0.9..10.9
  (30.2 × 39.8 × 11.8 studa). Pivot (0, 0, 0) = środek placu na poziomie piasku; środek obwiedni w pionie 5.0 →
  w Roblox przesuń o −5.0 w Y.
- Kwintany bez zmian (jak v3).
- Manekiny przebudowane: to snopki, nie postacie. Trójnóg z ukośnych nóg (łączy się z palem na 0.75), potem 0.9
  gołego pala, tułów = stożkowy snopek (dół 1.6, góra 1.0, wys. 2.4) w jasnej słomie `snop` #C8A55A z
  postrzępionym dołem (`snop_ciemny` #A8884A) i 3 ciemnymi powrósłami (`powroslo` #3A2C1C); ramiona = dwa wąskie
  snopki zwisające wzdłuż boków (z powrósłem); hełmy bez ronda, maks. 1.1 średnicy (garnczkowy ×2, stożkowy,
  łebka). Bez dłoni, pasów, poł, nóg, głowy z worka. Dwa mają krótki gładki prostokąt tabardu (czerwony, żelazny),
  bez wzorów. Pozycje jak w v3 (x ≈ 12, y 1.6 / 4.5 / 7.4 / 10.3).
- Stojaki mieczy przeniesione do ścieżki od wejścia: (−4.3, −9.0) obrót +35° i (4.5, −9.6) obrót −35° (fronty do
  ścieżki i bramy). Po 6 mieczy, rozstaw 1.1: ostrze 0.45 × 0.12, długość 2.0–2.6, czubek zaostrzony łukiem, ciemny
  zbrocz z przodu; jelec 1.1 (gruby w środku, cienkie końce) stoi NAD stojakiem i styka się z sąsiednimi w ciągły
  rząd; widoczna rękojeść i głowica. Drewno `miecz` #BE9A68, stojak `stojak` #86684A (jaśniejsze niż palisada
  #4A3828). Jedna niska poprzeczka z przodu na rękojeściach.
- Piasek ciepły (`piasek` #B39565, plamy `piasek_ciemny` #977A52); cokół murków 0.6 wys., `kamien_cokol` #433E38
  (2 tony ciemniej niż `kamien_ciemny`); zacieki `zaciek` #3B362F na blokach murków i ścianach podestu; bez kępek mchu
  na koronach murków, podestu i filarów (płaska łata mchu na ziemi zamieniona na ciemną ziemię). Płyty ścieżki:
  5–7-kąty, promień ±25 %, rozmiar ±25 %, losowy obrót.
- Chorągwie (4): bez szarego pasa przy drzewcu (wystawał poza jaskółczy ogon); żelazo jako dolny brzeg płata
  (0.55, do 0.86 długości).
- Rów pod równoważnią: 2 szer. (x −11.8..−9.8, y 1..10), 0.6 gł.; piasek toru jest wycięty wokół rowu (w v3 płaszczyzna
  piasku przykrywała rów), deski ścian rowu dochodzą do poziomu piasku.
- Rendery jaśniejsze (ekspozycja 1.45, słońce ×1.5, wyższe). `v4_c1.png` manekiny z ok. 30 studów (od wejścia),
  `v4_c2.png` stojaki z wejścia.
