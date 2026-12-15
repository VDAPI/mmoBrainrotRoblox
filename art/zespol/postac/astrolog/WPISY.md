# postac.astrolog v2: wpisy do plików wspólnych

- Kryształ astrolabium: w grze `PointLight` na attachmencie astrolabium (BodyFront), kolor #FFAD52, Brightness ~2,
  Range ~4 study (w renderach światło 9 W w tym miejscu). Bez tego z kamery gracza kryształ to tylko jasny punkt.
- Materiały: każda warstwa (L1–L6) ma 1 materiał. SurfaceAppearance każdej warstwy: ColorMap = `v2x_atlas.png`
  (1024), MetalnessMap/RoughnessMap z `v2x_mr.png` (512; G = szorstkość, B = metaliczność, R = połysk aksamitu tylko
  do renderu), emisja kryształu/klejnotów z `v2x_emisja.png` (512, gdy importer obsłuży EmissiveMask; inaczej pominąć).
- `docs/zespol/postac/KARTA.md`: postac.astrolog → v2 (warianty v2a, v2b), pliki bez zmian.
