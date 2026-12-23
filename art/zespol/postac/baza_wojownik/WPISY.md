# postac.baza_wojownik „Rekrut Straży”: wpisy dla integratora (v2)

## Źródła
- `tools/postac/stroje/baza_wojownik.py` (strój, warianty v1a, v1b, v2), `tools/postac/stroje/baza_wojownik_obok.py` (tablica porównawcza).
- Uruchomienie: `python -I tools/postac/stroje/baza_wojownik.py --templates <szablony> --out <katalog> --variant v2`
  (`--fast` = szybki podgląd). Szablony Roblox leżą poza repo i nie wolno ich commitować.
- GLB i rendery (poza repo): `/mnt/project-files/zespol/postac/R10/baza_wojownik/`.
- GLB: `v2_baza_wojownik.glb`, warstwy stroju + 14 części własnego ciała B (`Body_*`, przy imporcie pominąć), bez głowy szablonu; atlas 1024: `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`.

## Rejestry (propozycja, nic nie jest wpięte)
- id `baza_wojownik`; nazwa PL „Rekrut Straży”, EN „Guard Recruit”; darmowy domyślny wygląd Wojownika zamiast `kit_warrior`.
- KARTA.md, tabela strojów: szarość przeszywanicy i jasna stal, czerwona peleryna na lewym ramieniu, naramiennik na prawym.

## Warstwy (9991 trójkątów, limit 12 000; warstwa do 4000)
L1_Przeszywanica 2676, L2_Spodnie 528, L3_Napiersnik 1072, L3_Naramiennik 1022, L4_Pas 903, L5_Karwasze 880,
L5_Peleryna 1844, L6_Buty 1066.

## Peleryna
- Kości Cape1 i Cape2 (rodzic UpperTorso); bez nich wagi przechodzą na UpperTorso. Część nad ramieniem ma wagi LeftUpperArm.
- Wychylenie użyte w renderach: chód 9/8 stopni, bieg 26/18 stopni.

## Światło i kolory
- Bez światła i Neon. Przeszywanica #8A8478, czerwień #8E2F2A, stal #8C9298, skóra #5A3F2A.

## Ryzyka
- Test przebijania nie jest zerowy: 5 wierzchołków w spoczynku, 8 w chodzie, 9 w biegu (podszewka kołnierza, góra spodni pod połą).
- Strój nie był sprawdzany w Roblox; stal może wyjść ciemniejsza bez odbić, a peleryna bez kości sztywniejsza.
