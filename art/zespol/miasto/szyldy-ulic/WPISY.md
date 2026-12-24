# Szyldy uliczne (miasto.szyldy-ulic) v1: wpisy dla integracji

Pięć szyldów wiszących na fasady kamienic. Źródło: `python3 art/zespol/miasto/szyldy-ulic/build.py [--render 1,2,3]
[--out DIR] [--samples 16] [--no-glb]` (bez renderu ok. 2 s, z trzema renderami ok. 45 s).

## Układ GLB
- `v1_{piwo,kowadlo,ziola,poroze,chleb}.glb`: węzeł-rodzic `city_streetsign_<key>_01` w (0, 0, 0) i 5 siatek-dzieci
  `szu_<key>_<część>__<MateriałRoblox>` (jedna siatka = jeden materiał, kolor w materiale, 0 tekstur, 0 świateł).
- 1 jednostka = 1 stud, Y w górę. **Początek = środek płytki, ściana w płaszczyźnie y = 0 Blendera**; szyld wystaje w −Y
  Blendera, czyli **+Z w GLB / Roblox**. Tarcza stoi prostopadle do ściany, godło po obu stronach (±X).
- Importer Roblox ustawia pivot w środku obwiedni: ustaw `WorldPivot` na pozycję rodzica.
- Montaż: płytka 0.48 × 1.24 na płaskim murze (nie na skos belki), środek płytki ok. 9.5–10 studów nad brukiem
  (dół tarczy wtedy min. 7 studów). Obok latarnia fasady: szyld nie ma własnego światła i pod światło robi się ciemny.
- Bez kolizji (`CanCollide = false`); wolne miejsce nad płytką 1.3 studa (woluta).

## Wymiary i budżet (zmierzone po ponownym wczytaniu GLB; limit 350 trójkątów, 5 materiałów)
| szyld | trójkąty | materiały | tarcza szer. × wys. | obrys | grubość z godłem | wysięg | z od–do |
|---|---|---|---|---|---|---|---|
| piwo (kufel z pianą) | 348 | 5 | 2.26 × 2.26 | koło | 0.62 | 2.95 | −2.28 … 1.30 |
| kowadlo (kowadło i młot) | 332 | 5 | 2.20 × 2.40 | prostokąt ścięty | 0.54 | 2.95 | −2.42 … 1.30 |
| ziola (moździerz, liście) | 336 | 5 | 1.97 × 2.40 | owal | 0.54 | 2.95 | −2.42 … 1.30 |
| poroze (poroże) | 344 | 5 | 2.24 × 2.42 | tarcza herbowa | 0.54 | 2.95 | −2.44 … 1.30 |
| chleb (bochen) | 316 | 5 | 2.20 × 2.40 | łuk u góry | 0.69 | 2.95 | −2.42 … 1.30 |

Wspornik z płytką, śrubami, wolutą, ogniwami i uchami: 176 trójkątów, wspólny kształt.

## Materiały (część: materiał Roblox, kolor)
- `kute` (wszystkie): Metal #1E1E22.

| szyld | obwodka | tarcza | godlo | akcent |
|---|---|---|---|---|
| piwo | Metal #6E5530 | WoodPlanks #3B2A1F | Wood #C08A4C | SmoothPlastic #DDD5C2 (piana) |
| kowadlo | Metal #5C6168 | Metal #2B323D | SmoothPlastic #A9ADB1 | Wood #B07C42 (trzonek) |
| ziola | Metal #6E5530 | WoodPlanks #20352A | SmoothPlastic #CFC7B6 | SmoothPlastic #7F9C62 (liście) |
| poroze | Wood #6A4C34 | WoodPlanks #2A3F4A | SmoothPlastic #D8CFBA | SmoothPlastic #A5835A (nasada) |
| chleb | Metal #6E5530 | WoodPlanks #46302A | SmoothPlastic #C68F4E | SmoothPlastic #E2D3B0 (nacięcia) |

## Zakazy
- Szubienica: ramię to jeden wygięty płaskownik zakończony wolutą, bez podpory pod spodem i bez lin.
- Krzyże: młot leży skośnie nad kowadłem, nie krzyżuje się z nim. Zamiast precla jest bochen, bo z daleka splot precla
  czytał się jak X.
- Połączenia: płytka → ramię → ogniwa wokół ramienia → ucha → tarcza, wszystko się styka.

## Rendery
`/mnt/project-files/zespol/miasto/R33/szyldy-ulic/v1_1.png` (godła na wprost), `v1_2.png` (z ulicy, z poziomu oczu),
`v1_3.png` (fasada i postać 5 studów). Mur, latarnie i postać tylko w renderze.
