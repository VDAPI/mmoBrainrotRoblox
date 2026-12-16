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
- Razem 49 monet (ośmiokątne pryzmaty, wspólny prostokąt atlasu).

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
