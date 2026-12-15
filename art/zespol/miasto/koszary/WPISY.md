# miasto.koszary v4: wpisy do integracji (dla dyrektor-tech)

- Model: `v04.glb`, 31 siatek, razem 24 775 trójkątów (limit od Producenta dla v4: 25 000; v3 miało 19 861). Każda siatka = jedna MeshPart z jednym
  materiałem Roblox, nazwa `<część>__<Materiał>`: `fuga/kamien/kamien_ciemny/kamien_jasny/kamien_sadza/plyty/
  plyty_jasne/dach/dach_b/dach_listwy__Slate`, `drewno__Wood`, `deski/okiennice__WoodPlanks`,
  `metal/zloto/szklo__SmoothPlastic`, `sztandar/sztandar_brud/sztandar_kraj/sloma/plotno__Fabric`, `braz__Metal`
  (posąg, #4A4D52), `patyna__CorrodedMetal`, `okna/zar/ogien__Neon`, `piasek__Sand`, `mech__Grass` (trawa terenu
  i kępki), `ziemia__Ground`, `skala__Rock`, `skala_ciemna__Basalt`. Kolor MeshPart = kolor bazowy materiału GLB.
- Skala 1 jednostka = 1 stud. Osie: w Blenderze Z w górę, schody i ulica na -Y; w GLB (Y w górę) schody patrzą na +Z.
  Model ma własny skrawek zbocza (siatka terenu x[-46, 46] y[-60, 80], od ok. -9.5 przy ulicy do ok. -2.5 za
  budynkiem, za placem szkoleniowym zbocze wznosi się dalej do ok. +8.5 przy y = 66 i ok. +9.5 przy y = 80); teren mapy dopasować do jego krawędzi (wzór `gfun` w `build.py`).
- Poziomy: dziedziniec z = 0, przedziedziniec (dolny taras) z = -4.5, ulica u stóp schodów z = -9.5 (y < -54),
  plac szkoleniowy (v4) z = +3.
- Kolizja (klocki gry): górny taras x[-31.5, 31.5] y[-26, 25] do z = 0; dolny taras x[-24, 24] y[-44, -26] do
  z = -4.5; schody górne x[-7.5, 7.5] y[-35.9, -26] (9 stopni po 0.5), dolne x[-7.5, 7.5] y[-53.9, -44] (9 stopni
  po 0.56); skrzydło tylne x[-30, 30] y[17, 25] wys. 16 (+dach do 22.6) z przejściem bramnym x[-20.3, -15.7]
  (sklepienie do z = 8.2, sześć stopni po 0.5 w y[19.6, 25] z 0 do +3); skrzydła boczne x[-30, -22] / [22, 30]
  y[-16, 17]; pawilon x[-9, 9] y[17, 27] wys. 25 (blanki do ok. 29); cokół posągu x[-9, 9] y[-4, 16.6] wys. 3
  (posąg do z = 28.1, obrócony o 25 st.); niskie murki (ok. 1.2) na krawędziach obu tarasów.
- Światła v3 (6 PointLight; v4 dodaje 2, patrz niżej), pozycje w osiach Blendera: kosze ognia przed cokołem (±11.8, -0.5, 5.6)
  i na głowicach górnych schodów (±8.2, -26.3, 6.1) pomarańcz 255,158,82; lada kupca (18, -7, 6.5); światło na
  posąg (2, -6, 9) ciepłe 255,186,110. Żar na słupkach dolnych schodów to tylko Neon.
- NPC `vendor_warrior`: za ladą pod arkadą, ok. (20.2, -7, 0), twarzą do -X (na dziedziniec).

## v4: plac szkoleniowy za koszarami
- Taras x[-31.5, 31.5] y[25, 64] na z = +3 (piasek, pas płyt y[25, 29.5]). Wejście tylko przez bramę w skrzydle
  tylnym (oś x = -18, światło 4.6 x 8.2 od dziedzińca, 5.2 od placu). Kolizja: klocek tarasu do z = 3, klocek
  schodów w bramie, mury boczne: y[25, 46] tylko do z = 3 + palisada (pale do ok. z = 7.7, x = ±30.9),
  y[46, 55] mur do z = 5.5, y[55, 65.2] i mur tylny y[64, 65.2] do z = 8 (grubość 1.2, na zewnątrz x ±32.7).
- Rekwizyty (pozycje w osiach Blendera, z = 3): kwintana (2, 41), obrót 28 st., ramię 9.6 długości na z = 12.3
  (do ewentualnej animacji obrotu wokół pionowej osi słupa: osobna MeshPart nie jest wydzielona, cała jest w
  `drewno/sloma/metal/...`); 4 słomiane manekiny y ≈ 51.5–52.3, x -27..-13.8; 6 pali x[15.5, 25.5] y[31.5, 35];
  tor przeszkód x[15, 26] y[43, 62] (2 płotki, równoważnia na z = 5, ścianka 5 x 4.8); 2 tarcze do rzutów
  (-23 / -15.5, 61.4); wiata z beczkami x[-31, -25] y[30, 41]; wieża instruktora (2, 60.4): pomost na z = 9,
  dach do ok. z = 16.7, chorągiewka do z = 19.5; 2 maszty chorągwi (±28, 62) do z = 18.
- Światła (razem 8 ≤ 8): dotychczasowe 6 + kosz ognia przy wieży (-4.2, 58, 8.6) pomarańcz 255,158,82 + latarnia
  przy bramie od strony placu (-22, 26.4, 6.6) ciepła 255,186,110 (Brightness ok. 1.5, Range 16).
- NPC (propozycja): instruktor na pomoście wieży, ok. (2, 59.5, 9.2), twarzą do -Y (na plac).
