# miasto.koszary v1: wpisy do integracji (dla dyrektor-tech)

- Model: `v01.glb`, jedna siatka `miasto_koszary`, 19 924 trójkątów, 23 materiały (kolor + chropowatość, bez tekstur),
  emisja: `koszary_fire`, `koszary_coal`, `koszary_window_warm`. Skala 1 jednostka = 1 stud.
- Osie: w Blenderze Z w górę, brama dziedzińca na -Y; w GLB (Y w górę) brama patrzy na +Z. Środek placu w (0, 0),
  podstawa fundamentu z = -1 (bruk dziedzińca na z = 0). Plac 62 × 52 studów (z fundamentem).
- Kolizja (klocki gry): skrzydła x[-30,-22]/[22,30] y[-21,17], skrzydło tylne y[17,25], pawilon x[-9,9] y[16,26],
  wieże r = 5 w (±26, -22), mur bramny y[-24,-22], cokół posągu x[-9.5,9.5] y[-7.5,17.5] wys. 6.8.
- Światła (≤ 6 PointLight, LightBudget), pozycje w osiach Blendera: kosze ognia (±10, -8.6, 4.5) pomarańcz #FF7A30;
  lada kupca pod arkadą (18.5, -11, 6) ciepłe; rozeta pawilonu (0, 15, 21.6) ciepłe, słabe.
- NPC `vendor_warrior`: za ladą, ok. (20.2, -11, 0), twarzą do -X (na dziedziniec).
