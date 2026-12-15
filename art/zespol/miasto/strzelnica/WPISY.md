# miasto.strzelnica v04: wpisy dla integracji (dyrektor-tech)

- Model `v04.glb`: 75 siatek, każda z jednym materiałem i kolorem, nazwa `strzelnica_<strefa>_<kolor>__<MateriałRoblox>`
  (strefy: `drzewo`, `sokol`, `taras`, `plac`, `teren`, nowa `tor` = Tor Łowiecki; np. `strzelnica_teren_grass__Grass`,
  `strzelnica_plac_glow__Neon`, `strzelnica_taras_cobble__Cobblestone`). Razem 19 967 trójkątów (limit 20 000). Skala 1 = 1 stud; wejście (brama z poroży)
  w kierunku Roblox +Z (Blender -Y). Proponowany środek w mieście: (250, 60) z karty.
- Poziomy (study Blendera, z = wysokość): plac kupca z bramą z = 0 (x od -11.5 do 42, y od -30 do 2); strzelnica
  (tarcze, linia strzału, stojak z łukami, wieża) z = -3 (x od -40 do -11.5, y od -24 do 19); taras z drzewem z = 7.
  Mur oporowy między placem a strzelnicą wzdłuż x = -11.5 (y od -24 do 2), schodki w dół przy y od -21 do -17.
  v04: południowa krawędź placu (y = -30, x od -11.5 do 24) to murek oporowy, grunt pod nim z ≈ -4.6; pod bramą
  schody w dół (x od -3.4 do 3.4, y od -30.4 do -36.1). Wschodnia krawędź (x > 42) opada skalistą skarpą o ok. 5.
  Tor Łowiecki: deskowe sylwetki (dzik, jeleń, wilk) na zachodnim zboczu x ≈ -46, y = -19 / -7 / 5; wahadłowa
  tarcza na szubienicy na strzelnicy przy (-36, -3, -3) (w grze można ją rozhuśtać: oś obrotu na wys. z = 4.1,
  wzdłuż X).
- Teren działki jest w modelu (`strzelnica_teren_*`, 104 × 84 studów, x od -50 do 54, y od -44 do 40): opada na
  południe i zachód do ok. -5…-8, za tarasem wznosi się do ok. +16. Teren miasta wokół powinien dochodzić do krawędzi
  tej siatki na jej wysokości (albo siatkę wyłączyć i odtworzyć zbocze Terrain'em, poziomy jak wyżej).
- Światła (≤ 6 PointLight, kolor 255,186,110, przez LightBudget), pozycje w studach Blendera (x, y, z → Roblox x, z, -y):
  brama (±4.6, -27.3, 8.4), lada (20.2, -7.7, 4.2), stopa schodów tarasu (-9.1, -9.7, 3.1), linia strzału
  (-19.9, -16.5, 0.1), schody spiralne (13.9, 8.8, 29.7). Pozostałe latarnie świecą tylko Neonem.
- Kolizja z klocków gry: plac (z = 0) i strzelnica (z = -3) jak wyżej + mur oporowy i schodki między nimi; taras
  (blok 53 × 24, wys. 7, front y = 2, po lewej sięga do z = -3) + schody tarasu; pień (cylinder r≈4, od z = 7, h 45);
  schody spiralne (+7); platforma 16-kąt r 12 na wys. 35.4; mur 4 grubości wzdłuż y = 15.5 (wys. 10.5–14.5) i baszta
  r≈4.2, wys. 21 przy (33.8, 15.1) na tarasie; kładka i wieża (pomost wieży na wys. 30); zbocza z siatki `teren`
  (albo CanCollide na siatce terenu, jeśli w grze nie ma Terrain); v04: murek południowy i schody pod bramą jak wyżej;
  reszta (w tym `tor`) CanCollide=false.
- NPC `vendor_hunter` za ladą: ok. (25, -3.0, 0) w studach Blendera, twarzą do -Y.
