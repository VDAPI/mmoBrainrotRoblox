# postac.astrolog v2: wpisy do plików wspólnych

- Kryształ astrolabium: w grze `PointLight` na attachmencie astrolabium (BodyFront), kolor #FFAD52, Brightness ~2,
  Range ~4 study (w renderach światło 9 W w tym miejscu). Bez tego z kamery gracza kryształ to tylko jasny punkt.
- Materiały: każda warstwa (L1–L6) ma 1 materiał. SurfaceAppearance każdej warstwy: ColorMap = `v2x_atlas.png`
  (1024), MetalnessMap/RoughnessMap z `v2x_mr.png` (512; G = szorstkość, B = metaliczność, R = połysk aksamitu tylko
  do renderu), emisja kryształu/klejnotów z `v2x_emisja.png` (512, gdy importer obsłuży EmissiveMask; inaczej pominąć).
- `docs/zespol/postac/KARTA.md`: postac.astrolog → v2 (warianty v2a, v2b), pliki bez zmian.

# postac.astrolog v3: wpisy do plików wspólnych

- Wariant jeden: v3 (baza v2b). Pliki: `v3_astrolog.glb`, `v3_atlas.png` (1024), `v3_normal.png` (1024, haft złotą
  nicią jako wypukłość), `v3_mr.png` (512), `v3_emisja.png` (512).
- SurfaceAppearance każdej warstwy (L1–L6, 1 materiał na warstwę): ColorMap = `v3_atlas.png`, NormalMap =
  `v3_normal.png` (tangent space, OpenGL +Y), MetalnessMap/RoughnessMap z `v3_mr.png` (G = szorstkość, B = metaliczność).
- Kryształ astrolabium: `PointLight` jak w v2 (#FFAD52, Brightness ~1.5, Range ~4); w renderach emisja obniżona
  z 9 do 5, żeby tarcza była widoczna, a nie tylko świecący punkt.
- Półpelerynka (L3_Wierzch) waży na UpperTorso + barki (jak mantolet v2a); w grze bez ClothSway (krótka, do łopatek).
- `docs/zespol/postac/KARTA.md`: postac.astrolog → v3, pliki bez zmian (+ `tools/postac/stroje/astrolog_geo.py`,
  `astrolog_paint.py` jako moduły pomocnicze tej rzeczy).

# postac.astrolog v4: wpisy do plików wspólnych

- Wariant jeden: v4 (baza v3). Pliki: `v4_astrolog.glb`, `v4_atlas.png` (1024), `v4_normal.png` (1024, OpenGL +Y),
  `v4_mr.png` (512; G = szorstkość, B = metaliczność; R = połysk aksamitu tylko do renderu). **Bez mapy emisji**
  (`v3_emisja.png` nie przechodzi do v4).
- SurfaceAppearance każdej warstwy (L1–L6, 1 materiał na warstwę): ColorMap = `v4_atlas.png`, NormalMap =
  `v4_normal.png`, MetalnessMap/RoughnessMap z `v4_mr.png`. Nic więcej (Roblox: kolor, normal, metal, szorstkość).
- Świecenie kryształu astrolabium w grze: **osobna część sztywna**, nie strój warstwowy: mała kula `Part`
  (Material = Neon, kolor #FFB35C, średnica ~0,16 studa, Transparency ~0,35, CanCollide/CanQuery/CanTouch = false,
  Massless) przyspawana (`WeldConstraint`) do UpperTorso w miejscu kryształu (współrzędne GLB w studach, przód = −y:
  środek kryształu x 0, y −0,79, z 1,10) + `PointLight` w tej części (#FFAD52,
  Brightness ~1,5, Range ~4, Shadows = false). Malowany kryształ (bursztyn → mosiądz, połysk z MR) działa bez niej
  (render `v4_roblox_mapy.png`); Neon + światło tylko podbijają go wieczorem.
- Półpeleryna (L3_Wierzch) do bioder jest skórowana na UpperTorso/LowerTorso (+ UpperArm nad barkami jak w v3);
  poniżej barków jej krawędzie są przy |x| ≤ 0,72, poza zamachem rąk, więc nie potrzebuje ClothSway (to warstwa,
  nie część sztywna).
- `docs/zespol/postac/KARTA.md`: postac.astrolog → v4, pliki bez zmian (+ `tools/postac/stroje/astrolog_geo.py`,
  `astrolog_paint.py` jako moduły pomocnicze tej rzeczy).
