# miasto.strzelnica v01: wpisy dla integracji (dyrektor-tech)

- Model `v01.glb`: 13 siatek (`strzelnica_tree`, `_leaves`, `_wall`, `_stair`, `_deck`, `_falcon`, `_hut`, `_tower`,
  `_bridge`, `_range`, `_vendor`, `_gate`, `_lanterns`), każda < 3 500 trójkątów. Środek placu w (0, 0, 0), skala 1 = 1 stud,
  wejście (brama z poroży) w kierunku Roblox +Z (Blender -Y). Proponowany środek w mieście: (250, 60) z karty.
- Światła (≤ 6 PointLight, kolor #5FAF4A, przez LightBudget), pozycje w studach Blendera (x, y, z → Roblox x, z, -y):
  brama (±4.6, -27.3, 8.4), lada (14.7 / 24.3, -0.2, 4.2), 2 z 3 latarni pod obrzeżem platformy (z ≈ 26.3; pozycje: `LANTERNS` w build.py).
- Kolizja z klocków gry: pień (cylinder r≈4, h 40), schody spiralne (jak w modelu), platforma 16-kąt r 12 na wys. 28.4,
  mur 4×12.5 wzdłuż y=15.5, kładka i wieża; reszta CanCollide=false.
- NPC `vendor_hunter` za ladą: ok. (19.5, 4.0, 0) w studach Blendera, twarzą do -Y.
