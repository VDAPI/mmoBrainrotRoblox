# miasto.sanktuarium v02: wpisy dla integracji (dyrektor-tech)

- GLB `v02.glb`: 28 siatek, każda nazwana `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem
  (kolor bazowy z GLB). Grupy: kamień 3 odcienie + fugi (`kamien_jasny/kamien/kamien_ciemny/fugi__Slate`), tynk
  (`tynk__Plaster`, `tynk_brudny__Plaster`), dach (`dach__Slate`, `dach_listwy__Slate`), `belki__Wood`,
  `metal__SmoothPlastic`, złoto (`zloto__Foil`, `zloto_ciemne__Foil`), `sztandar__Fabric`, teren (`trawa__Grass`,
  `mech__Grass`, `ziemia__Ground`, `skala__Rock`, `bruk__Cobblestone`), drzewa (`pnie__SmoothPlastic`,
  `liscie__SmoothPlastic`, `liscie_ciemne__SmoothPlastic`), sadzawka (`liscie_lilii__SmoothPlastic`, `lilie__Neon`,
  `woda__Glass`), `swiece__SmoothPlastic`, światło: `swiatlo__Neon` (#FFB35C: okna, latarnie, płomienie),
  `rdzen__Neon` (rdzeń pierścienia), `snop__Neon` (snop światła).
- Ustawienia po imporcie: `woda__Glass` Transparency ok. 0.3 (STYL: woda #17585F); `snop__Neon` Transparency ok. 0.75,
  CanCollide/CanQuery false, CastShadow false (można zastąpić Beam); `liscie__SmoothPlastic` i `lilie__Neon`
  DoubleSided = true (listki to płaskie karty), CastShadow false dla liści.
- Wymiary: 56 × 59 studów z terenem i schodami (ogród 40 × 40 jak w v1), wysokość 62 (szczyt dzwonnicy z latarenką).
  Poziom ulicy = 0, taras ogrodu na +4 (8 stopni, schody szer. 14 od −Y). Wejście do −Y w Blenderze (−Z w Roblox po
  eksporcie Y-up); środek modelu = środek ogrodu. Z boków teren wznosi się od 0 (przód) do ok. +3.3 (tył), z tyłu
  skalny garb do ok. +5.4: przy wstawianiu dopasować Terrain miasta do tych klinów albo zostawić je jako część modelu.
- Światła (≤ 6, LightBudget), PointLight 255,186,110, pozycje w Blenderze (x, y, z):
  1. rdzeń pierścienia (0, 2, 25): zasięg 32, Brightness 3;
  2. sadzawka (0, 2, 6): zasięg 14;
  3. brama, latarnia pod łukiem (0, −22, 12): zasięg 16;
  4. dzwonnica, dzwony (17.6, 17.6, 42): zasięg 12;
  5. ołtarz z misą ognia (0, 12.4, 8.5): zasięg 10;
  6. latarnie u stóp schodów (±7.7, −30.6, 6.6): zasięg 14 (jedna para = 1 światło, jeśli budżet ciasny).
- NPC `vendor_cleric`: za ladą pod daszkiem, lewo od bramy, ok. (−11, −16.2, 4.1) w Blenderze, twarzą do −Y (ku ulicy,
  przez arkady).
- Kolizja z klocków gry: taras (podest 43 × 43 na wys. 4) + 8 stopni, mury boczne i tylny (grubość 1.2, wys. 9.4 nad
  tarasem), filary arkady frontowej, pylony bramy, kolumny pierścienia (r 0.85, wys. 30), cokół sadzawki (r 7.1,
  wys. 1.2), dzwonnica 6.4 × 6.4. Brama: otwór 6 szer. × ok. 10.6 wys.
- Opcjonalnie efekty (≤ 30 klocków): świece lekko falują (TweenService, ±0.3 studa), w snopie ParticleEmitter drobnych
  złotych iskier, nad sadzawką słaba mgiełka.
