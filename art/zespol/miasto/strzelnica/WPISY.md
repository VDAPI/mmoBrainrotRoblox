# miasto.strzelnica v02: wpisy dla integracji (dyrektor-tech)

- Model `v02.glb`: 53 siatki, każda z jednym materiałem i kolorem, nazwa `strzelnica_<strefa>_<kolor>__<MateriałRoblox>`
  (strefy: `drzewo`, `sokol`, `taras`, `plac`; np. `strzelnica_taras_stone__Slate`, `strzelnica_plac_glow__Neon`).
  Razem 18 248 trójkątów. Środek placu w (0, 0, 0), skala 1 = 1 stud, plac na wys. 0, taras na wys. 7, wejście
  (brama z poroży) w kierunku Roblox +Z (Blender -Y). Proponowany środek w mieście: (250, 60) z karty.
- Teren: model ma własny taras (mur oporowy z bloków, skała po bokach, schody 5 szerokości przy x = -5.5, od y = -9.2
  do 2). Teren miasta wokół placu powinien być na wys. 0, za tarasem (y > 26) może rosnąć.
- Światła (≤ 6 PointLight, kolor 255,186,110, przez LightBudget), pozycje w studach Blendera (x, y, z → Roblox x, z, -y):
  brama (±4.6, -27.3, 8.4), lada (20.2, -7.7, 4.2), stopa schodów tarasu (-9.1, -9.7, 3.1), linia strzału
  (-19.9, -16.5, 3.1), schody spiralne (13.9, 8.8, 29.7). Kolejne latarnie (pod platformą, w koronie, lada prawa, wieża,
  kładka) świecą tylko Neonem.
- Kolizja z klocków gry: taras (blok 53 × 24, wys. 7, front y = 2) + schody tarasu, pień (cylinder r≈4, od z = 7, h 45),
  schody spiralne (jak w modelu, +7), platforma 16-kąt r 12 na wys. 35.4, mur 4 × 12.5 wzdłuż y = 15.5 na tarasie,
  kładka i wieża (pomost wieży na wys. 30); reszta CanCollide=false.
- NPC `vendor_hunter` za ladą: ok. (25, -3.0, 0) w studach Blendera, twarzą do -Y (lada przesunięta pod mur tarasu).
