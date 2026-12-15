# miasto.sanktuarium v01: wpisy dla integracji (dyrektor-tech)

- GLB `v01.glb`: 4 siatki. `Sanctuary` (nieprzezroczysta bryła), `Sanctuary_Glow` (świecące: rdzeń pierścienia, lilie,
  płomienie świec, złote szkło, mikstury: w grze materiał Neon), `Sanctuary_Water` (sadzawka, Transparency ok. 0.2),
  `Sanctuary_LightShaft` (snop światła: Transparency ok. 0.85, CanCollide/CanQuery false, CastShadow false; można zastąpić
  Beam). Roblox nie bierze emisji z GLB, więc kolory Neon trzeba ustawić przy imporcie.
- Wymiary: 42 × 42 studów (podstawa), wysokość 39,4 (szczyt dzwonnicy z sunem). Wejście do −Y w Blenderze (−Z w Roblox
  po eksporcie Y-up); środek modelu = środek ogrodu, podłoga na Y = 0.
- Światła (≤ 6, LightBudget), pozycje w Blenderze (x, y, z):
  1. rdzeń pierścienia (0, 1, 16.5): ciepłe złoto, zasięg 30;
  2. sadzawka (0, 1, 2): biało-złote, zasięg 14;
  3. latarnia kupca (-7.1, -16.1, 3.6): ciepła, zasięg 10;
  4. dzwonnica, wnętrze (17.4, 17.4, 25): słabe, zasięg 10;
  5. ołtarz słońca (0, 12, 4): świece, zasięg 10.
- NPC `vendor_cleric`: za ladą pod krużgankiem, lewo od bramy, ok. (-10.5, -18.6, 0.3) w Blenderze, twarzą do +Y.
- Kolizja z klocków gry: mury obwodowe (grubość 1.2, wys. 9.6), filary krużganka, kolumny pierścienia, cokół sadzawki
  (r = 7, wys. 0.75), dzwonnica 6 × 6; brama 7.6 szer. × 8 wys. do łuku.
- Opcjonalnie efekty (≤ 30 klocków): powolny obrót pierścienia nie jest potrzebny (pierścień wisi na łańcuchach),
  ale świece mogą lekko falować (TweenService, ±0.3 studa), a w snopie ParticleEmitter drobnych złotych iskier.
