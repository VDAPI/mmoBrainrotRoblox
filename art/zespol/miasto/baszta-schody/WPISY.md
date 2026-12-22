# miasto.baszta-schody (R11): wpisy dla integracji (dyrektor-tech, teren-kompozytor)

Schody na chodnik muru od strony miasta + drewniana wartownia. Mur NIE jest częścią modeli (w renderach szary blok
6 grub., chodnik 16,5). Jedno źródło: `build.py --version 1|2|3 [--render 1,2,3]` (Blender 5.3 bpy, Cycles w chmurze:
Eevee nie startuje bez EGL).

## Wspólne
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (miasto) = Blender −Y = GLB **+Z**. 1 jednostka = 1 stud.
  Pivot = środek obrysu modelu na wysokości gruntu (z = 0 = próg pierwszego stopnia). Fundament schodzi do z −0,4.
- **Lico muru** (wewnętrzna ściana muru, o którą model się opiera) leży w Blenderze na y = +„wall face” z tabeli
  (GLB z = −wartość). Mur biegnie wzdłuż X.
- Wysokość: chodnik muru w grze = 16 + 0,6 (Structures.WALL_HEIGHT + daszek), kit `wall:segment` trafia chodnikiem
  w 16,5, więc schody kończą się podestem na **z 16,5** (brief mówi „ok. 20” = szczyt blanków). `--rise 20` przebuduje
  wszystko na inną wysokość (stopień zostaje ≤ 1).
- Stopnie: **18 podstopnic po 0,917**, **stopnica 1,6**, szerokość biegu **5**. Balustrada od miasta: pełny kamienny
  policzek do 0,3 nad krawędziami stopni, nad nim słupki co ok. 2,1 i pochyła kamienna poręcz 2,8 nad krawędziami.
- Kolizja: proponuję niewidzialną rampę (WedgePart) po krawędziach stopni każdego biegu zamiast kolizji siatki
  (jak schody w `tools/kit/town_models.py`); podesty płaskie.
- Siatki `basz_<materiał>__<MateriałRoblox>` (jedna MeshPart na materiał). Kolory: kamień muru z mur-brama v1
  (#8E8C88 / #5E5C59 / #A7A49D, fuga #45433F), drewno #3B2A1F / #5C4433, dach #343B47 i #4B3A35, metal #1E1E22,
  Neon #FFB35C (latarnie, okna) i ogień #FF9A45 / żar #FF7A30. **0 PointLight**, bez tekstur.
- Brak krzyży: włócznie oparte skośnie o mur w korycie (nic ich nie przecina), tarcze gładkie z umbem, okna bez
  szczebli, drzwi z dwoma poziomymi okuciami, chorągiewka bez poprzeczki.

## v1 (dwa modele)
| plik | trójkąty | siatki | wymiary x × y × z | lico muru (Blender y) |
|---|---|---|---|---|
| `v1_schody.glb` | 1567 / 3500 | 11 | 35,3 × 7,5 × 20,1 | +3,65 |
| `v1_wartownia.glb` | 1977 / 3500 | 17 | 14,8 × 11,1 × 13,4 | +5,53 |

- **v1_schody**: prosty bieg wzdłuż muru w stronę +X. Pierwsza podstopnica w x = −15,85 od pivotu (wejście od −X),
  podest 5 × 5 na z 16,5 na końcu +X, otwarty w stronę muru (+Y) na chodnik. Pas chodzenia: 5 od lica muru.
  Słupek z latarnią przy wejściu, łukowa nisza z beczkami pod wysokim końcem, latarnia na wysięgniku obok niszy.
  Integracja: w balustradzie / blankach muru od strony miasta nie ma przeszkody w generatorze (blanki są na
  zewnętrznej krawędzi), więc wejście z podestu na chodnik jest wolne.
- **v1_wartownia**: daszek pulpitowy 13 × 7 przy murze (okap 7,6 z przodu, 11,6 przy murze), pomost z desek 0,4,
  3 słupy z zastrzałami, półścianka z desek od −X, ława z hełmem, 7 włóczni w korycie przy murze, 2 tarcze,
  beczki, skrzynie, wisząca latarnia, kosz ognia (Neon) przed daszkiem i stosik polan. Pivot = środek obrysu.

## v2 (jeden model)
| plik | trójkąty | siatki | wymiary x × y × z | lico muru (Blender y) |
|---|---|---|---|---|
| `v2_schody.glb` | 3491 / 3500 | 19 | 30,8 × 16,4 × 32,6 | +8,09 |

- Schody zawracające: bieg 1 (pas zewnętrzny, 5 szer.) od x = −9,62 względem pivotu w stronę +X do podestu
  pośredniego 6,5 × 11 na z 8,25; bieg 2 (pas przy murze, 5 szer.) wraca w stronę −X na górny podest 4,5 × 5 na
  z 16,5 (wyjście na chodnik w stronę +Y). Między biegami kamienna ściana z balustradą biegu 2.
- Na zewnętrznym narożniku podestu okrągła **wieżyczka strażnicza** (Ø 6,8, kamień do 17, drewniana izba
  strażnicza z 3 świecącymi oknami, stożkowy dach z łupka do ok. 32 z grotem i chorągiewką); drzwi z podestu.
  Pod górnym podestem zamknięte drzwi do składziku z latarnią, na górnym podeście kosz ognia (sygnałowy),
  na podeście pośrednim 4 włócznie przy murze i tarcza, beczki i skrzynia przy wejściu.
- Budżet na granicy (3491): każda dodatkowa rzecz wymaga zdjęcia czegoś (np. `keep` bloków wieżyczki).

## v3 (dwa modele: v2 + wartownia z v1, poprawki krytyka R11)
| plik | trójkąty | siatki | wymiary x × y × z | lico muru (Blender y) |
|---|---|---|---|---|
| `v3_schody.glb` | 3378 / 3500 | 22 | 30,8 × 16,4 × 32,6 | +8,09 |
| `v3_wartownia.glb` | 2019 / 3500 | 21 | 14,8 × 11,1 × 13,5 | +5,53 |

- Stopnie bez zmian: **18 podstopnic po 0,917** (≤ 1), **stopnica 1,6** (≥ 1,5), szerokość biegu 5; podest
  pośredni na z 8,25, górny na **z 16,5** (chodnik muru). Układ i pivot jak v2.
- **v3_schody**: wieżyczka z równym licem bloków (r + 0,18 ± 0,05), dolna część bębna scalona (bloki po 2 segmenty,
  same lica), pod izbą jeden pierścień **8 równych kroksztynów** na kamiennym kołnierzu. Bieg 2 i górny podest mają tę
  samą balustradę co bieg 1 (pełny policzek, słupki co ok. 2, kamienna listwa; w v2 błąd w `balusters` dawał tylko
  2 słupki przy biegu w stronę −X). Latarnia Neon na wysięgniku przy drzwiach wieżyczki (podest pośredni). Kamień:
  kontrast bloków −30 % (`kamien_ciemny` #6C6A67, `kamien_jasny` #A09D97), 3 ciemne smugi `smuga` #4F4D4A, mech
  wzdłuż całego cokołu (front, ściana pod górnym podestem, czoło, wokół wieżyczki), podstopnice i czoła stopni
  `lico` #A6A39D (o ton jaśniejsze od stopnic). Groty: sam liść, bez tulei i grotu-trzpienia; tarcze z jednym umbem,
  bez obręczy. Kosz sygnałowy z niskim ogniem (jak niżej).
- **v3_wartownia**: płomień ok. 50 % niższy (4 niskie języki do 1,0) nad żarem `zar_ciemny` #C8501C; wolnostojący
  stojak (kloc z nóżkami) z 5 pionowymi włóczniami (drzewce ok. 3,7 + grot 1,35) 3,4 przed murem, groty do z ≈ 6; mur za gankiem obity ciemnymi
  deskami `tlo_deski` #2C221B (znika jasna „zasłona”); dach ze starych, nierównych desek (3 odcienie, przesunięte
  i przekrzywione, mech przy murze), mocniej ugięta belka czołowa. Brak krzyży jak w v1.
- Eksport: nazwy siatek drugiego modelu bez sufiksu `.001` (w `v1_wartownia.glb` część siatek ma `__Wood.001`
  itp.: przy imporcie v1 obciąć sufiks albo przebudować `--version 1`).
- `build.py --version 3 --render 1,2,3,4`: 1 = 3/4 z oczu gracza, 2 = kamera gry, 3 = wartownia z bliska,
  4 = podest pośredni z latarnią.

## v4 (v3 + poprawki krytyka v3: balustrada, wartownia, kamień)
| plik | trójkąty | siatki | wymiary x × y × z | lico muru (Blender y) |
|---|---|---|---|---|
| `v4_schody.glb` | 3207 / 3500 (cel ≤ 3300) | 24 | 30,8 × 16,4 × 32,6 | +8,09 |
| `v4_wartownia.glb` | 2087 / 3500 | 21 | 14,8 × 11,1 × 13,5 | +5,53 |

- Stopnie bez zmian (18 × 0,917, stopnica 1,6). Układ, pivot i lico muru jak v3. 0 PointLight, bez krzyży.
- **Balustrada** (oba biegi): jeden prosty policzek i jedna prosta poręcz równoległa do linii nosków (bez segmentów
  i drgań), pionowe słupki co 3,2 (co 2 stopnie), na podeście (8,25 i 16,5) poręcz w poziomie z osobnym słupkiem
  narożnym z czapą; bieg 1 kończy się słupkiem 0,2 przed pierścieniem wieżyczki (jej najszerszym miejscem przy
  poręczy). Uproszczenie poręczy zwolniło ok. 170 trójkątów; bloków muru nie trzeba było zdejmować.
- **Kamień**: `kamien` #7A7266 (ok. 13 % ciemniej i cieplej niż szary mur #86847F), cokół = dwie dolne warstwy
  `kamien_cokol` #5C564D (−25 %), ok. 20 % bloków w `kamien_ciemny` #6A6359 i `kamien_ciemny2` #5F584F,
  `lico` #8C8478; 5 ciemnych zacieków `smuga` #4C463F na bębnie pod nadwieszeniem izby (strona miasta). Nowe siatki:
  `basz_kamien_cokol__Slate`, `basz_kamien_ciemny2__Slate`.
- **Wartownia**: deski tylnej ściany od półścianki do prawego słupa i pod belkę murłatą (bez jasnej dziury muru),
  deski podłogi przycięte do kamiennego cokołu, druga latarnia Neon na wysięgniku na tylnej ścianie przy stojaku
  (groty włóczni czytelne na jej tle), żar jaśniejszy (`zar_ciemny` #E0662A, Neon).
- `build.py --version 4 --render 1,2,3,4` (Cycles, 24 próbki; ujęcia jak v3), karta `v4_karta.jpg` = 1 u góry,
  2 / 3 / 4 u dołu.

## Do DECYZJE / PROGRESS (jeśli przyjęte)
- Kit: nowy slot `wall:stairs` (i `wall:guardpost` dla wartowni) stawiany od strony miasta przy odcinku muru, licem
  muru do lica; wysokość podestu musi równać się chodnikowi odcinka (16,5 nad gruntem dolnego końca).
