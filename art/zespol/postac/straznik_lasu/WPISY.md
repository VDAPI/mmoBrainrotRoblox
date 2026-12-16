# postac.straznik_lasu: wpisy do plików wspólnych (dla dyrektor-tech przy integracji)

- `docs/DECYZJE.md`: Strażnik Lasu (Łowca) v2 na ciele B v3: peleryna z kością "Cape" (zawias w pasie, z 0.66,
  y 0.55); w grze Logic/ClothSway ma pochylać ją o ok. 18° w chodzie i do 45° w biegu (przy mniejszym kącie pięta
  w kroku biegu dotyka rąbka). Pasy peleryny za ramionami mają wagi ramion między barkami a dłońmi.
- `docs/zespol/postac/KARTA.md`, wiersz rzeczy: `postac.straznik_lasu` | modelarz-postaci |
  `tools/postac/stroje/straznik_lasu.py`, `straznik_lasu_kit.py`, `art/zespol/postac/straznik_lasu/` | v3.
- Import do Roblox (v3): warstwy Koszula, Spodnie, Kaftan, Kubrak, Buty, Pas, Karwasze, Peleryna, Kolczan (każda
  ≤ 4000 trójkątów, razem 11642); SurfaceAppearance: v3_atlas.png (ColorMap), v3_atlas_normal.png (NormalMap),
  v3_metal.png (MetalnessMap), v3_rough.png (RoughnessMap). Mapy metal/rough zostają: SurfaceAppearance ma MR,
  metal = 1 tylko na mosiądzu/żelazie (klamry, okucia kołczana), reszta 0; szorstkość z materiału (skóra 0.6, kora
  0.92, wełna/mech 0.9, poroże 0.45). Podgląd tylko z tymi czterema mapami: v3_roblox_mapy.png.
- `docs/DECYZJE.md` (v3): kaptur Strażnika Lasu jest częścią warstwy Peleryna (wagi jak peleryna nad pasem, czyli
  UpperTorso); jego górny wałek sięga z ≈ 2.0 za głową. Rękawy kaftana: wewnętrzna część pod pachą (z 1.0–1.3) ma do
  0.8 wagi UpperTorso, łokieć mieszany wąsko od zgięcia i szeroko na łokciu; kolana spodni mają zapas z przodu (do
  +0.09 studa) i z tyłu. Bez tego Roblox pokaże przebicia w biegu (sprawdzone: 0 w chodzie i biegu z Cape 18°/45°).
- Klatki strojów warstwowych nadal brak (ciało B bez cage); przy integracji klatka ciała B musi objąć kaptur
  (z do 2.0, do ≈ 0.4 studa od pleców peleryny) i dzwon peleryny (szerokość dołu ≈ 3.5 studa).
