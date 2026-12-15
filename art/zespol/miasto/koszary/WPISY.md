# miasto.koszary v2: wpisy do integracji (dla dyrektor-tech)

- Model: `v02.glb`, 31 siatek, razem 19 686 trójkątów (limit 20 000). Każda siatka = jedna MeshPart z jednym
  materiałem Roblox, nazwa `<część>__<Materiał>`: `fuga/kamien/kamien_ciemny/kamien_jasny/kamien_sadza/plyty/
  plyty_jasne/dach/dach_b/dach_listwy__Slate`, `drewno__Wood`, `deski/okiennice__WoodPlanks`,
  `metal/zloto/szklo__SmoothPlastic`, `sztandar/sztandar_brud/sztandar_kraj/sloma/plotno__Fabric`, `braz__Metal`,
  `patyna__CorrodedMetal`, `okna/zar/ogien__Neon`, `piasek__Sand`, `mech__Grass`, `ziemia__Ground`, `skala__Rock`,
  `skala_ciemna__Basalt`. Kolor MeshPart = kolor bazowy materiału GLB (paleta STYL.md), bez tekstur.
- Skala 1 jednostka = 1 stud. Osie: w Blenderze Z w górę, schody i ulica na -Y; w GLB (Y w górę) schody patrzą na +Z.
  Bruk dziedzińca z = 0, ulica u stóp schodów z = -5 (podstawa tarasu i skały schodzą do ok. -6.9).
  Obrys tarasu x[-31.5, 31.5] y[-26, 28]; schody x[-9.5, 9.5] y[-35.2, -26].
- Kolizja (klocki gry): taras jak wyżej do z = 0; skrzydło tylne x[-30,30] y[17,25] wys. 16 (+dach do 22.6);
  skrzydła boczne x[-30,-22] / [22,30] y[-16,17]; pawilon x[-9,9] y[17,27] wys. 25 (blanki do ok. 29);
  cokół posągu x[-9,9] y[-9.5,15.5] wys. 6 (posąg do z = 36.1); murki z blankami na krawędzi tarasu
  x[-31.5,-10.7] i [10.7,31.5] przy y = -25.4, wys. ok. 3.
- Światła (≤ 6 PointLight, LightBudget), pozycje w osiach Blendera: kosze ognia (±12, -6.5, 5.6) i (±10.1, -26.6,
  6.5) pomarańcz 255,158,82; lada kupca (18, -7, 6.5); drzwi sali pawilonu (0, 14, 6) ciepłe 255,186,110.
  Kosz (-20, -24) może zostać bez światła (tylko Neon).
- NPC `vendor_warrior`: za ladą pod arkadą, ok. (20.2, -7, 0), twarzą do -X (na dziedziniec).
