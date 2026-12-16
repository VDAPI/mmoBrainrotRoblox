# postac.pielgrzym: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/pielgrzym.py` (stroje, malowanie, budowa), `pielgrzym_kit.py`, `pielgrzym_geo.py`,
`pielgrzym_paint.py` (zestaw z Wyroczni v4, z niego też pomocnicze warstwy malowania; łatki i szwy jak w Zakonie
Lampy v5). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/pielgrzym.py --templates <szablony> --out <dir> --variant v2`
(`v1a`, `v1b`, `both` też; `--no-render --fast` = tylko liczby i test przebić; `PG_DEBUG=front,back,player` = szybkie
ujęcia).

## Strój
Strój startowy Kapłana. Pokorny wędrowiec, zakurzony. Podpis: kaptur założony ze szpicem pochylonym do tyłu i ogonem
(liripipą) spadającym na plecy, do tego kij pielgrzymi z tykwą, który wystaje nad lewy bark. Z przodu i z boku widać
różaniec z dużymi paciorkami i drewnianym symbolem.

## Warstwy (layered clothing, chyba że napisano inaczej)
- L1_Spodnia: lniana koszula z rolowanym kołnierzem, lniana spódnica spodnia (wystaje 0.14 spod habitu), spodnie
  z malowanymi owijaczami na łydkach, rzemień oplatający łydkę na krzyż (dwie spirale) z wiązaniem pod kolanem.
- L2_Habit: wełniany habit, spódnica w kształcie litery A do połowy łydki, z rozcięciem z przodu. Szerokie rękawy
  z wywiniętym lnem, 5 łatek na spódnicy, łatka na łokciu, kurz i postrzępiony dół.
- L3_Pas: błękitna szarfa (jedyny kolor) z dwoma końcami i frędzlem, sznur konopny z węzłem i dwoma końcami
  z węzłami (3 i 2), miedziany dzwonek na rzemieniu, krótki różaniec przy prawym biodrze (13 paciorków + 1 na ogonie) z drewnianym krzyżykiem,
  pasek torby.
- L4_Torba: torba podróżna z prawej strony pleców (skóra, klapa, miedziana sprzączka). Bryła sztywna, wagi
  LowerTorso 0.8 / UpperTorso 0.2. Może zostać w warstwie albo pójść jako akcesorium.
- L5_Ozdoby: różaniec na szyi (16 paciorków na sznurze w różnych rozmiarach, losowe odstępy, duże paciorki co 5–7, zwis z 3
  paciorkami i drewnianym kołem słonecznym z miedzianym ćwiekiem) oraz muszla pielgrzymia (0.42) na plecach
  pelerynki. Wagi sztywne (UpperTorso).
- L5_Glowa: **sztywne akcesorium** (wagi 100% `Head`, `HatAttachment`): korona kaptura z miękkim szpicem pochylonym do
  tyłu i niebieskim brzegiem nad czołem, mała muszelka na brzegu. 774 trójkąty (limit 1500).
- L5_Kij: **sztywne akcesorium** na `UpperTorso` (`BodyBackAttachment`): jesionowy kij od lewego biodra nad lewy bark
  (z -0.42 do 3.62 w układzie ciała B), gałka, 2 miedziane obręcze, miedziane okucie, tykwa na sznurku przy głowie,
  dwie błękitne wstążki. Kij się nie kołysze. Opcjonalnie tykwa na własnej kości jak latarnia Zakonu Lampy.
- L6_Kaptur: kaptur z pelerynką do łokci z jednego kawałka wełny (Head nad żuchwą, niżej UpperTorso jak mozzetta),
  podszewka błękitna przy krawędziach, a dalej od krawędzi w kolorze wełny, żeby w zgięciach nie było widać plam.
  Ogon kaptura z węzłem i błękitnym chwostem.
  **Kaptur chowa włosy**: przy tym stroju fryzura powinna być ukryta (jak czepiec Wyroczni / zawój Biegacza), bo
  korona i kaptur leżą 0.03–0.075 od głowy.
- L7_Sandaly: sandały na butach ciała z rzemieniami i miedzianymi ćwiekami (z Wyroczni v4).

## Świecenie
Brak. Strój nie ma Neon ani PointLight.

## Paleta (maks. 3 kolory + metal)
Ciepły brąz wełny #6B5641 (pelerynka #776650, łatki #937B5A / #4F3E2E; skóra, drewno, tykwa, sznur są w tej samej
rodzinie brązu), niebielony len #CDBF9F, jeden kolor: wyblakły błękit #526C85 (szarfa, podszewka i brzeg kaptura,
wstążki, chwost). Metal: miedź #A3653F z grynszpanem w zagłębieniach. Wariant v1b (popielata wełna #6C6963) zostaje
w kodzie.
Czym się różni od innych strojów: Kapłan Świtu ma biel, złoto i aureolę, Zakon Lampy kolczugę i latarnię, Wyrocznia
turkus, monety i welony. Pielgrzym to brąz, len i błękit, łatki, kurz, tykwa i muszla.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `pielgrzym`, klasa Kapłan, strój startowy, nazwa PL „Pielgrzym”, EN „Pilgrim”
  (klucze Localization do nadania przy integracji).
- GLB w repo jest bez głowy-szablonu (repo publiczne).

## Tekstury
Atlas koloru 1024, normal 1024 (z wysokości łatek, szwów i lin), MR 512 (R sheen, G szorstkość, B metal; wełna
matowa 0.93, miedź metal 0.85). Atlas pakowany gilotyną, zajęte 76% pola, gęstość 91 px/stud.

## Pomiary (v2)
- Trójkąty: 11453 / 11700. Warstwy: L1 1748, L2 1936, L3 2606, L4 296, L5_Glowa 774, L5_Kij 695, L5_Ozdoby 1516,
  L6 1266, L7 616. Każda warstwa ≤ 4000.
- Sylwetka bez rąk: barki 2.49 (pelerynka), talia 1.60. Spódnica rozszerza się w literę A do dołu habitu (-1.30).
  Kij i tykwa wychodzą poza obrys z lewej i nad głową.
- Przebicia 21 (spoczynek 8, chód 6, bieg 7), wszystkie to pojedyncze wierzchołki, każdy zakryty:
  - koszula i habit pod pachą (pod pelerynką i rękawem);
  - sznur przy przedramieniu w spoczynku (1 wierzchołek na stronę, pod rękawem);
  - spodnie i spódnica spodnia w kroku w biegu (pod habitem).
  Szarfa, końce sznura, różańce, kaptur, kij i torba: 0.

## Wybór wariantu
- v1a: brąz, wyższy szpic z ogonem kaptura. v1b: popiół, niższy szpic, bez ogona.
- Wybrany v1a. Z kamery gracza od tyłu szpic z ogonem tworzy pionową oś kaptura. Ciepły brąz ma
  wyraźny kontrast z błękitną szarfą i lnem. Szara wełna v1b zlewała się z szarym brukiem, a kaptur bez ogona był
  od tyłu gładką bryłą.
- v2 = v1a z poprawkami samokontroli:
  - podszewka spódnicy w kolorze wełny (w chodzie od tyłu wychodziły ciemne prostokąty);
  - muszla 0.36 → 0.42;
  - duże paciorki 8-boczne zamiast 6-bocznych (z bliska wyglądały jak nakrętki).
