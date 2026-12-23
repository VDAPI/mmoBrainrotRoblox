# postac.baza_wojownik „Rekrut Straży”: wpisy dla integratora (v4)

## Źródła
- `tools/postac/stroje/baza_wojownik.py` (strój, wariant v4; v2 odtwarza commit 1d5318249, v3 469391803), `tools/postac/stroje/baza_wojownik_obok.py` (tablica porównawcza).
- Uruchomienie: `python -I tools/postac/stroje/baza_wojownik.py --templates <szablony> --out <katalog> --variant v4`
  (`--fast` = szybki podgląd). Szablony Roblox leżą poza repo i nie wolno ich commitować.
- GLB i rendery (poza repo): `/mnt/project-files/zespol/postac/R10/baza_wojownik/`.
- GLB: `v4_baza_wojownik.glb`, warstwy stroju + 14 części własnego ciała B (`Body_*`, przy imporcie pominąć), bez głowy szablonu; atlas 1024: `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`.

## Rejestry (propozycja, nic nie jest wpięte)
- id `baza_wojownik`; nazwa PL „Rekrut Straży”, EN „Guard Recruit”; darmowy domyślny wygląd Wojownika zamiast `kit_warrior`.
- KARTA.md, tabela strojów: szarość przeszywanicy i jasna stal, czerwona peleryna na lewym ramieniu, naramiennik na prawym.

## Warstwy (9 979 trójkątów, limit 12 000; warstwa do 4000)
L1_Przeszywanica 2784, L2_Spodnie 496, L3_Napiersnik 764, L3_Naramiennik 1090, L4_Pas 931, L5_Karwasze 816,
L5_Peleryna 1982, L6_Buty 1116.

## Peleryna
- Kości Cape1 i Cape2 (rodzic UpperTorso); bez nich wagi przechodzą na UpperTorso. Część nad ramieniem ma wagi LeftUpperArm.
- Wychylenie użyte w renderach: chód 9/8 stopni, bieg 15/19 stopni (v3: 18/13); wagi obu kości przechodzą łagodnie (z 1,50–0,80 i 0,95 do -0,20), więc peleryna układa się w łuk.

## Światło i kolory
- Bez światła i Neon. Przeszywanica #8A8478, czerwień peleryny malowana #80342E (na renderze z przodu jaśniejsza od v3 o ok. 14%, z tyłu o ok. 6%), stal #8C9298, skóra #5A3F2A.

## Ryzyka
- Test przebijania: 9 wierzchołków w spoczynku, 12 w chodzie, 13 w biegu; ukryte (podszewka kołnierza, góra spodni pod połą, 4 na stopach pod cholewą).
- Broń na plecach (`v4_wlosy_bron.png`, wymiary sword1h i axe1h z `Data/WeaponLooks`) mieści się w spoczynku 0,91–0,94 studa
  za osią ciała. W biegu peleryna odchyla się do ok. 1,6 studa i przejdzie przez broń. Dziś gra trzyma broń tylko w dłoni.
- Strój nie był sprawdzany w Roblox; stal może wyjść ciemniejsza bez odbić, a peleryna bez kości sztywniejsza.

## v5 (szlif przy integracji R10, 2026-12-23; wariant domyślny, v4 odtwarza `--variant v4`)
- Dolny róg klapy peleryny na lewym ramieniu odchylony o 0,085 z dwoma płytkimi załamaniami; okucie buta krótsze o 25%, tępe i domknięte
  do podeszwy; żeton jaśniejszy jak w v3 (#B58F4B). Trójkąty (9 979) i przebicia (9 / 12 / 13) jak w v4.
- Wychylenie peleryny w biegu bez zmian: gra trzyma broń tylko w dłoni, a kości Cape idą w Roblox na UpperTorso.
