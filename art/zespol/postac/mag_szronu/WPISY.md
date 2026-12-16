# postac.mag_szronu: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v4 (`v4_mag_szronu.glb`, `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`).

## Import (Roblox)
- 7 warstw = 7 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), jeden materiał na
  warstwę, wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen – pominąć, G: roughness, B: metalness).
- Warstwy jako akcesoria warstwowe: `L1_Spodnia` (828 tr.), `L2_Szata` (2128), `L3_Plaszcz` (3122), `L4_Pas` (1590),
  `L5_Ozdoby` (1526), `L6_Buty` (1236). `L5_Krysztaly` (1068) to sztywne akcesorium barków: dwie płyty + 17 kryształów,
  wagi stałe (płyta lewa / prawa razem z kapą) – w grze najprościej jako dwa Accessory na LeftShoulderAttachment /
  RightShoulderAttachment.
- GLB bez głowy-szablonu (repo publiczne).

## Światło kryształów (opcjonalnie, w grze)
- Layered clothing nie ma emisji ani przezroczystości; kryształy są malowane jako lód. Jeśli chcemy poświatę: w każdym
  klastrze barku mała część Neon (kolor #BFE8FF, Transparency 0.35, wewnątrz największego kryształu) + PointLight
  (Color #9FD8FF, Brightness 0.6, Range 6, Shadows off). Lewy klaster jaśniejszy (Brightness 0.8), prawy 0.5.
- v4: kryształy wychylone na zewnątrz i wyższe (czubek głównego ~1.2 studa nad płytą, ~0.4 studa poza barkiem):
  Neon/PointLight wewnątrz największego kryształu ok. 0.35 studa nad płytą, przesunięty 0.12 studa na zewnątrz; klastry są teraz podobnej wysokości, więc Brightness 0.7 w obu.
- Wisior (odłamek lodu) – bez światła (za blisko twarzy na podglądzie postaci).

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Mag Szronu”, en „Frost Mage”.
