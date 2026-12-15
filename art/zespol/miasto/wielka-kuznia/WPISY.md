# Wielka Kuźnia v1: wpisy dla integracji (dyrektor-tech)

Model: `v01.glb` (z `build.py`). 1 stud = 1 jednostka, środek podstawy w (0,0,0), ziemia z = 0, posadzka hali z = 1.
Współrzędne poniżej w Blenderze (x, y, z; front do -Y). W GLB (Y w górę) to (x, z, -y), więc front patrzy na +Z;
przy wstawianiu obróć model tak, żeby front był zwrócony do ulicy z rynku.

## Części GLB
- `kuznia_<materiał>`: jedna siatka na materiał (29 obiektów). Do Neon / świecenia: `kuznia_lava`, `kuznia_lava_hot`,
  `kuznia_ember`, `kuznia_ember_dim` (żaluzje kalenicy), `kuznia_rune`, `kuznia_gem_*`. `kuznia_glass` = szkło gabloty
  (Transparency ok. 0.7). `kuznia_water` = woda (koło, kadź, koryto).
- `anim_wheel`: koło wodne, pivot w (-41, -2, 7.5), obrót wokół osi X (ok. 20°/s).
- `anim_hammer`: młot na wodę, pivot w (-30, 6, 9), obrót wokół osi X: wahnięcie 0 → -12° → 0 raz na obrót krzywki
  (3 krzywki na osi = 3 uderzenia na obrót koła). Uderza w kowadło w (-30, -6.5, 5.2).

## NPC (wolne pola 3×3, stopy na z = 1)
- ulepszacz: (-22, -6.5), za kowadłem z runami (kowadło w (-22, -10.5), blat z = 5.45), twarzą do -Y.
  Gra dodaje animację wykuwania, iskry i dźwięk.
- mistrz oręża: (-22, 8.5), twarzą do -Y (szlifierka w (-15.5, 12.5), stojaki pod tylną ścianą).
- zbrojmistrzyni: (22, 8.5), twarzą do -Y (manekiny za nią, tarcze na ścianie).
- jubiler: (22, -6.5), za stołem w (22, -10.5), twarzą do -Y (gablota z kamieniami w (27.5, -12.5)).

## Efekty (cząsteczki, poza modelem)
- Dym + iskry z kominów (wyloty): (-20, 21, 41.2), (25, 21, 32.2), (-37, 11, 28.2), (37, -4, 36.2).
- Para nad kadzią do hartowania: (-14.5, -14.5, 3.4).
- Żar / iskierki nad lawą: palenisko (0, -1, 2.2), szczyt skały (1, 10.6, 40.3), spadająca lawa (0, 4, 8).

## Światła (≤ 6 PointLight, LightBudget), kolor ok. #FF6A20
1. palenisko: (0, -4.5, 5.5), duży zasięg (ok. 30)
2–5. doły żaru przy stanowiskach: (-16.5, -10, 3), (-16.5, 9, 3), (16.5, 9, 3), (16.5, -10, 3)
6. szczyt skały-kowadła: (1, 11, 42)

## Kolizja
Klockami gry: posadzka (z 0..1, 74×42), ściany boczne i tylna (grubość 2, do z = 16), filary frontu, krąg paleniska
(r 6.4, wys. 1.75, w środku lawa: obrażenia albo blokada), skała (ok. x -12..11, y 4..18). Kanały lawy są płaskie
(można przejść).
