# postac.baza_wojownik „Rekrut Straży”: wpisy dla integratora (v3)

## Źródła
- `tools/postac/stroje/baza_wojownik.py` (strój, wariant v3; v2 odtwarza commit 1d5318249), `tools/postac/stroje/baza_wojownik_obok.py` (tablica porównawcza).
- Uruchomienie: `python -I tools/postac/stroje/baza_wojownik.py --templates <szablony> --out <katalog> --variant v3`
  (`--fast` = szybki podgląd). Szablony Roblox leżą poza repo i nie wolno ich commitować.
- GLB i rendery (poza repo): `/mnt/project-files/zespol/postac/R10/baza_wojownik/`.
- GLB: `v3_baza_wojownik.glb`, warstwy stroju + 14 części własnego ciała B (`Body_*`, przy imporcie pominąć), bez głowy szablonu; atlas 1024: `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`.

## Rejestry (propozycja, nic nie jest wpięte)
- id `baza_wojownik`; nazwa PL „Rekrut Straży”, EN „Guard Recruit”; darmowy domyślny wygląd Wojownika zamiast `kit_warrior`.
- KARTA.md, tabela strojów: szarość przeszywanicy i jasna stal, czerwona peleryna na lewym ramieniu, naramiennik na prawym.

## Warstwy (10 035 trójkątów, limit 12 000; warstwa do 4000)
L1_Przeszywanica 2784, L2_Spodnie 528, L3_Napiersnik 764, L3_Naramiennik 1090, L4_Pas 951, L5_Karwasze 1008,
L5_Peleryna 1844, L6_Buty 1066.

## Peleryna
- Kości Cape1 i Cape2 (rodzic UpperTorso); bez nich wagi przechodzą na UpperTorso. Część nad ramieniem ma wagi LeftUpperArm.
- Wychylenie użyte w renderach: chód 9/8 stopni, bieg 18/13 stopni (v2: 26/18).

## Światło i kolory
- Bez światła i Neon. Przeszywanica #8A8478, czerwień peleryny malowana #73312B (na renderze ciemniejsza od v2 o 11–15%), stal #8C9298, skóra #5A3F2A.

## Ryzyka
- Test przebijania: 9 wierzchołków w spoczynku, 12 w chodzie, 13 w biegu; ukryte (podszewka kołnierza, góra spodni pod połą, 4 na stopach pod cholewą).
- Broń na plecach (`v3_wlosy_bron.png`, wymiary sword1h i axe1h z `Data/WeaponLooks`) mieści się w spoczynku 0,90–0,96 studa
  za osią ciała. W biegu peleryna odchyla się do ok. 1,5 studa i przejdzie przez broń. Dziś gra trzyma broń tylko w dłoni.
- Strój nie był sprawdzany w Roblox; stal może wyjść ciemniejsza bez odbić, a peleryna bez kości sztywniejsza.
