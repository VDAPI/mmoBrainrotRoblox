# postac.wyrocznia: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/wyrocznia.py` (stroje, malowanie, budowa), `wyrocznia_kit.py` (wagi, atlas, rendery,
test przebić, pozy, kość `Cape`), `wyrocznia_geo.py`, `wyrocznia_paint.py` (zestaw z Kapłana Świtu v4, dodane motywy
`coin`, `eye`, `chevron`, `beads`). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/wyrocznia.py --templates <szablony> --out <dir> --variant v2`
(`v1a`, `v1b` też; `--no-render --fast` = tylko liczby i test przebić, `--quick` = szybkie rendery).

## Warstwy
- L1_Spodnia (len), L2_Szata (wełna turkus, podszewka jedwab), L3_Szal (pasy, frędzle z koralików), L4_Pas (szarfa
  z węzłem, sznury z chwostami, rząd monet), L6_Welony (layered: welon-kaptur na barki z frędzlem monet, długie welony
  na plecy), L7_Sandały (rzemienie) = layered clothing.
- L5_Glowa: **sztywne akcesorium** (nie layered), wagi 100% `Head`, spawane do głowy przez `HatAttachment`: kopuła
  czepca, diadem z grzebieniem-migdałem i okiem (2 bursztyny), 6 monet na czole, po 2 monety na skroniach. Twarz
  zostaje odkryta (czepiec odsunięty od głowy o 0.035).
- L5_Ozdoby: naszyjniki z monet (3 rzędy: 7/9/11 monet), wisior-oko z 3 monetami, bransolety (3 na rękę), 2 pierścienie;
  wagi sztywne (UpperTorso / LowerArm / Hand), w grze mogą zostać w warstwie albo pójść jako akcesoria.
- Monety (poprawione w v4, liczone narzędziem: `monety_razem` / `monety_wg_grup` w `vN_pomiary.json`): v2 – 49,
  v3 – 84, v4 – 84 (sześcio- i ośmiokątne pryzmaty, wspólny prostokąt atlasu; w v4 monety frędzli tylnych welonów mają
  własny, jaśniejszy prostokąt).

## Welony a ruch (ClothSway)
- Długie welony z tyłu ważone Head → UpperTorso → kość `Cape` (zawias (0, 0.62, 1.32) w układzie ciała B, pod
  `UpperTorso`). W renderach odchylenie do tyłu: chód 12°, bieg 30° – w grze to robi `Logic/ClothSway` jak przy
  pelerynach. Chwosty i frędzle są w siatce welonu (gną się razem z nim).

## Świecenie (Roblox nie ma emisji w layered clothing)
- Bez emisji i sheen w teksturach. Opcjonalnie: dwa bursztyny diademu (#FFB35C) jako małe części `Neon` (kula
  r ≈ 0.04) w akcesorium L5_Glowa; bez PointLight (to nie jest strój „świetlisty”, odróżnia go od Kapłana Świtu).

## Paleta (biblia stylu)
Wełna szaty turkus #1F5A5C (cień #15403F), welony i szal śliwka zmierzchu #4E2A45 / #4A2843 (jedyny kontrast),
welon środkowy ochra #A8783C, kość słoniowa (len, długi welon) #E3D8C0 / #DCD0B4, złoto monet #E2BC5C, nici #D9B45E,
emalia turkus #3C8580, bursztyn #FFB35C, skóra #5A3D28. Wariant v1b-ochra (szata ochra, welony turkus) zostaje w kodzie.
Różnica: Kapłan Świtu = biel + złoto + aureola; Wyrocznia = turkus + śliwka, welony, monety, oko.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `wyrocznia`, klasa Kapłan (najdroższy strój kapłana), nazwa PL „Wyrocznia”,
  EN „Oracle” (klucze Localization do nadania przy integracji).
- GLB w repo jest bez głowy-szablonu (repo publiczne); ciało B jest proceduralne z repo.

## Tekstury (v2)
- Atlas koloru 1024 (`v2_atlas.png`) i normal 1024 (`v2_normal.png`, z wysokości haftu i fałd); MR 512 (`v2_mr.png`:
  R sheen, G szorstkość, B metal), jednolite pola na kawałek, więc 512 wystarcza obok ColorMap 1024
  (`SurfaceAppearance.MetalnessMap` / `RoughnessMap`). Monety: szorstkość 0.42, metal 0.55 (jasne z kamery).
- Atlas pakowany gilotyną: 75% pola zajęte, gęstość 82 px/stud.

## Pomiary (v2)
- Trójkąty 11468 / 11700 (L1 1200, L2 2224, L3 992, L4 828, L5_Glowa 1116 / 1500, L5_Ozdoby 1728, L6 2376, L7 1004;
  każda warstwa ≤ 4000).
- Sylwetka bez rąk: barki 2.46 (welon na barkach), talia 1.51, dół 2.73 (litera A).
- Przebicia 16 (rest 4, walk 5, run 7), wszystkie zakryte i odziedziczone po bazie Kapłana: szata spodnia/wierzchnia
  w pasze (pod rękawem), spodnie w kroku w biegu (pod spódnicami). Welony, naszyjniki, pas, szal: 0.

## Wybór wariantu
- v1a (turkus, migdałowy grzebień z okiem, jasny długi welon na plecach, 3 naszyjniki) lepszy od v1b (ochra, wachlarz
  monet zamiast grzebienia: słabsza sylwetka głowy, ciemny welon zlewał się z plecami z kamery gracza).
- v2 = v1a poprawione: budżet w limicie (11752 → 11468), kaptur bez prostokątnych płyt, rękawy nie przebijają
  kaptura, welon środkowy ochra (odcina się od szaty), jaśniejsze monety, podszewka kaptura śliwkowa (bez jasnych
  plamek w zgięciach na barkach).

## v3 (po krytyku R04: 3.8)
Uruchomienie: `--variant v3` (zmiany pod `r3()` w `wyrocznia.py`; v1a, v1b i v2 dalej się budują).
- Plecy: zamiast długiego jasnego pasa trzy nachodzące welony (`back_veils`): kość słoniowa (najkrótszy, do z 0.86,
  jedno duże oko), ochra (do z -0.05), śliwka (najdłuższy, do z -1.02). Każdy od szwu kaptura pod diademem, 0.38–0.46
  studa przy karku, 0.96–1.14 przy dole, idzie po kapturze i plecach (bez deski z boku). Na końcu każdego frędzel
  z 5–7 monet o średnicy ~0.12. Wagi jak dawne długie welony: Head → UpperTorso → kość `Cape` (ClothSway).
- Głowa: grzebień diademu 1.5x szerszy i 1.42x wyższy, grubość 0.085, wstawka z emalii turkus. Dwa bursztyny przy
  grzebieniu 2x większe (r 0.07). Akcesorium L5_Glowa: 992 trójkąty.
- Łańcuchy monet od skroni do barków (`temple_chains`, w L6 z wagami kaptura), 0.13–0.19 poza obrysem kaptura, po 5
  monet r 0.072–0.088. Monety na dole kaptura nad barkami (`hood_side_coins`) wystają ~0.15 poza linię barków.
- Kaptur: nowy slot `velour` (szorstkość 0.86, sheen 0.12, matowy), podszewka tym samym slotem i w ciemnej śliwce
  #3A1F34. Szersze fałdy, malowane zagniecenia, pas haftu przy krawędzi 0.13 z rzędem monet. Przy skroniach 0.05 bliżej
  głowy, a krawędź przy żuchwie przechodzi łukiem w pelerynkę.
- Rozcięcie szaty: spód szaty spodniej (len) poza 0.48 studa od krawędzi rozcięcia malowany w kolorze szaty #123A3D,
  podszewka też, a dół z tyłu krótszy o 0.13. W chodzie i biegu bez białych drzazg. Spodnie luźniejsze na udzie (przy
  kroku przebijały ciemne bryczesy ciała).
- Paleta: złoto #C4A05A (monety, nici, diadem), galon #B39150. Oczu jest 5: grzebień, wisior, duże na tylnym welonie i
  po jednym na końcach stuły. Pozostałe zmienione na romby i monety. Ciepły akcent: bursztyny 2x większe w diademie,
  w wisiorze nad okiem i kropla pod nim (styl `amber`, #D98A2E); frędzle z koralików w ochrze #A8783C.
- Budżet: 11680 / 11700 trójkątów (L1 1200, L2 2224, L3 992, L4 828, L5_Glowa 992, L5_Ozdoby 1556, L6 2884, L7 1004).
  Monety naszyjników i czoła są sześciokątne (oszczędność na welony i łańcuchy). Przebicia: 17 (4/6/7), wszystkie
  schowane: pacha pod rękawem (16, odziedziczone) i pojedynczy wierzchołek spodni w kroku pod spódnicami.
- Nowy materiał dla integracji: slot `velour` w MR (G 0.86, R 0.12); bursztyny opcjonalnie jako małe części Neon (jak w v2).

## v4 (po krytyku R04 v3: 3.8)
Uruchomienie: `--variant v4` (zmiany pod `r4()`; v4 dziedziczy wszystkie `r3()`; v1a–v3 dalej się budują).
Narzędzia: `WY_DEBUG=<ujęcia>` (szybkie rendery orto, m.in. nowe `rback`, `rback2`, `rsb`, `rsidef`, `rb3`),
`WY_TRIS=1` (trójkąty na kawałek), `WY_AO=1` (zrzut AO i albedo), `WY_PROBE2=1` (czy ciało/szata wystaje za welon
w danym ujęciu).
- Plecy, podpis: trzy welony mają wspólny profil szerokości, każdy niższy jest o 0.20 studa szerszy (po 0.10 na
  bok, boki jak schodki). Na niższym welonie jest malowany cień wyższego: ciemny pas wzdłuż jego krawędzi (×0.34)
  i miękki cień pod jego dołem. Monety frędzli mają 0.18 średnicy zamiast 0.12, jaśniejsze złoto #DDBF72, bez AO.
  Łańcuchy przy skroniach wysunięte do 0.30 studa poza kaptur (drut grubszy, 0.034), więc z tyłu przy głowie widać
  dwie złote kreski.
- Welony bliżej pleców: poniżej dołu kaptura spadają do szaty (bez deski). Odstęp od szaty dla z od -1 do 1: średnio
  0.048, najwyżej 0.107 tuż pod dolną krawędzią szarfy (welon przechodzi nad jej wałkiem), poza tym ≤ 0.08.
- **Kości welonów (ClothSway): łańcuch 3 kości** zamiast jednej `Cape`: `Cape` (zawias (0, 0.62, 1.32), rodzic
  `UpperTorso`), `Cape2` ((0, 0.56, 0.72), rodzic `Cape`), `Cape3` ((0, 0.64, -0.08), rodzic `Cape2`). Wagi płynnie
  przechodzą z kości do kości. W renderach chód 7/5/4°, bieg 10/6/4° (razem 20° zamiast 30°, zgięcie na 3
  odcinkach). W grze `Logic/ClothSway` powinien rozłożyć pochylenie na te 3 kości (do sprawdzenia przy integracji,
  czy ClothSway obsługuje łańcuch; jeśli nie, `Cape2`/`Cape3` dostają 0° i welon jest jedną płytą jak w v3).
  Kopnięty but w biegu (noga do tyłu, łydka prawie pozioma) przy 20° jest pod dołem welonu i za nim, nie przechodzi
  przez welon (sprawdzone `WY_PROBE2` i testem przebić).
- Bieg od tyłu: zamiast białych/niebieskich drzazg widać śliwkową podszewkę. Wewnętrzna strona szaty spodniej ma
  kolor podszewki szaty, #44283D.
- Kaptur: czarne kwadraty w atlasie pochodziły z AO ścianek, przez które w głębokich fałdach przebijała cienka
  podszewka. Takie teksele są wypełniane z sąsiadów. Monety nad barkami mają złoty sznurek od krawędzi kaptura do
  oczka na monecie (12 sznurków i 12 oczek, wspólne prostokąty atlasu).
- Paleta v4: turkus #21585B / cień #153B3F / jasny #3B7F7B (~10% ku #2F4652), śliwka #44283D / jasna #653D55 / szal
  #40263B / ciemna #2C1828 (~10% ciemniej, mniej nasycona), złoto #C4A05A. Złoty galon zdjęty z mankietów i z
  krawędzi pelerynki kaptura: linie są śliwkowe, monety zostały. Złoto jest na monetach, diademie i oczach. Tył
  grzebienia ma tę samą wstawkę emalii co przód (wspólny prostokąt), więc z kamery gracza nie jest już gładką
  blachą.
- Atlas: mocniejsze malowane szwy na turkusie i lnie. Jeden pas haftu: romby w bladoturkusowej i kremowej nici na
  szacie pod szarfą (z 0.12–0.25) i na dole stanu. Na lnie w rozcięciu pas rombów w turkusie wzdłuż krawędzi.
  Rękawy od łokcia 20% szersze (szerokość idzie na zewnątrz, talia zostaje odsłonięta), mankiety dopasowane.
- Sandały: 1004 → 616 trójkątów (pierścienie 8-boczne, bez dolnego paska i jego guzika, guziki 6-boczne).
- Budżet v4: 11616 / 11700 (L1 1200, L2 2224, L3 992, L4 828, L5_Glowa 1052 / 1500, L5_Ozdoby 1556, L6 3148,
  L7 616; każda warstwa ≤ 4000). Przebicia: 17 (rest 4, walk 6, run 7), te same co w v3: pacha pod rękawem
  i pojedynczy wierzchołek spodni w kroku pod spódnicami. Welony 0.

## Czepiec a fryzury (integracja)
- Kopuła czepca (L5_Glowa) i kaptur (L6) leżą 0.03–0.075 studa od głowy bloku. **Każda fryzura (akcesoria włosów,
  HairAccessory) przebije czepiec i kaptur**, a dłuższe włosy wyjdą też przez welony na plecach. Przy założeniu
  stroju trzeba chować akcesoria włosów (i inne akcesoria na głowę i plecy: Hat, Hair, Back) na kliencie, np.
  `Transparency = 1` albo wyjęcie ich z postaci na czas noszenia stroju, i przywracać je po zdjęciu. Tak samo jak
  przy kapturach innych strojów. Twarz (decal) zostaje widoczna, czepiec jej nie zasłania.
