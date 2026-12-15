# miasto.koszary v3: wpisy do integracji (dla dyrektor-tech)

- Model: `v03.glb`, 31 siatek, razem 19 861 trójkątów (limit 20 000). Każda siatka = jedna MeshPart z jednym
  materiałem Roblox, nazwa `<część>__<Materiał>`: `fuga/kamien/kamien_ciemny/kamien_jasny/kamien_sadza/plyty/
  plyty_jasne/dach/dach_b/dach_listwy__Slate`, `drewno__Wood`, `deski/okiennice__WoodPlanks`,
  `metal/zloto/szklo__SmoothPlastic`, `sztandar/sztandar_brud/sztandar_kraj/sloma/plotno__Fabric`, `braz__Metal`
  (posąg, #4A4D52), `patyna__CorrodedMetal`, `okna/zar/ogien__Neon`, `piasek__Sand`, `mech__Grass` (trawa terenu
  i kępki), `ziemia__Ground`, `skala__Rock`, `skala_ciemna__Basalt`. Kolor MeshPart = kolor bazowy materiału GLB.
- Skala 1 jednostka = 1 stud. Osie: w Blenderze Z w górę, schody i ulica na -Y; w GLB (Y w górę) schody patrzą na +Z.
  Model ma własny skrawek zbocza (siatka terenu x[-46, 46] y[-60, 40], od ok. -9.5 przy ulicy do ok. -2.5 za
  budynkiem, garby po bokach do ok. -5); teren mapy dopasować do jego krawędzi (wzór `gfun` w `build.py`).
- Poziomy: dziedziniec z = 0, przedziedziniec (dolny taras) z = -4.5, ulica u stóp schodów z = -9.5 (y < -54).
- Kolizja (klocki gry): górny taras x[-31.5, 31.5] y[-26, 28] do z = 0; dolny taras x[-24, 24] y[-44, -26] do
  z = -4.5; schody górne x[-7.5, 7.5] y[-35.9, -26] (9 stopni po 0.5), dolne x[-7.5, 7.5] y[-53.9, -44] (9 stopni
  po 0.56); skrzydło tylne x[-30, 30] y[17, 25] wys. 16 (+dach do 22.6); skrzydła boczne x[-30, -22] / [22, 30]
  y[-16, 17]; pawilon x[-9, 9] y[17, 27] wys. 25 (blanki do ok. 29); cokół posągu x[-9, 9] y[-4, 16.6] wys. 3
  (posąg do z = 28.1, obrócony o 25 st.); niskie murki (ok. 1.2) na krawędziach obu tarasów.
- Światła (≤ 6 PointLight, LightBudget), pozycje w osiach Blendera: kosze ognia przed cokołem (±11.8, -0.5, 5.6)
  i na głowicach górnych schodów (±8.2, -26.3, 6.1) pomarańcz 255,158,82; lada kupca (18, -7, 6.5); światło na
  posąg (2, -6, 9) ciepłe 255,186,110. Żar na słupkach dolnych schodów to tylko Neon.
- NPC `vendor_warrior`: za ladą pod arkadą, ok. (20.2, -7, 0), twarzą do -X (na dziedziniec).
