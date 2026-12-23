# Wpisy: bossy.sala-azgor v1 (Palenisko Azgora)

Plików wspólnych ani `src/` nie ruszałem. Poniżej to, co potrzebne przy wstawianiu do gry.

## Co to jest
Serce krasnoludzkiej kuźni-kolosa. Na północy **Paszcza Pieca**: twarz kowala z bazaltu i brązu, 70 studów wysoka z koroną
kominów (sama twarz z hełmem ok. 65), 80 szeroka. Oczy żarzą się, w ustach ruszt paleniska, przez wargę lawa leje się do fosy.
Na półkach +12 czterech skamieniałych kowali. Dwaj północni wciąż ciągną napięte łańcuchy do dwóch całych słupów Kajdan,
dwaj boczni trzymają łańcuchy zerwane. Trzeci słup jest ułamany: Azgor się uwolnił. Wokół miechy, koła zębate, rury, paleniska
i bazaltowe słupy; żelazne żebra niosą kopułę i zbiegają się w wielkim kominie.

## Układ
- Początek = środek walki, gra (0, 0, -10). Blender (x, y, z) → gra (x, z, -y - 10). 1 jednostka = 1 stud. GLB ma Y w górę.
- `v1.glb`: każda siatka raz, w swoim pierwszym miejscu. **Wszystkie ustawienia: `v1_ustawienie.json`** (współrzędne gry, `yaw` w
  stopniach = `CFrame.Angles(0, rad(yaw), 0)`, `scale`). Pozycja dotyczy **początku obiektu z GLB**, nie środka siatki: po
  imporcie do Roblox trzeba doliczyć przesunięcie środka. Przód modułu patrzy w lokalne +Z gry.
- `zebro` i `luk` mają początek w środku sali, więc ich kopie różnią się tylko obrotem.
- Kontrakt: skrypt sprawdza wierzchołki. W promieniu 74 nic wyższego niż 0,1; do r 80 poniżej 28 stoją tylko
  słupy ognia (r 78) i krawężnik. Grobla i nisza wejścia puste.

## Obiekty (23 siatki, 12 828 trójkątów do importu, 34 952 ustawione w sali)
| Obiekt | Co to | Trójkąty | Sztuk | Razem | Kolizja |
|---|---|---|---|---|---|
| `azgor_bazalt_slupy` | grupa bazaltowych słupów pod ścianą (r 114) | 160 | 10 | 1600 | pudełko |
| `azgor_kolo_zebate` | koło zębate, promień 10 × skala; oś = lokalne Z gry | 548 | 6 | 3288 | brak |
| `azgor_kolos` | skamieniały krasnolud-kowal z młotem na plecach, 31 st. | 1450 | 4 | 5800 | brak (półka nieosiągalna) |
| `azgor_kowadlo` | kowadło z wielkim młotem, zachodnia półka | 140 | 1 | 140 | brak |
| `azgor_kra` | kra zastygłej skorupy na lawie | 80 | 18 | 1440 | brak |
| `azgor_kraweznik` | niski krawężnik nad fosą, r 80, wys. 2,1 | 36 | 40 | 1440 | jak dzisiejszy `MoatRail`: brak |
| `azgor_lancuch_napiety` | napięty łańcuch kowal → słup, 27 st., dwie runy | 688 | 2 | 1376 | brak |
| `azgor_lancuch_zerwany` | zerwany łańcuch z pięści kowala, ostatnie ogniwo rozgięte | 616 | 2 | 1232 | brak |
| `azgor_luk` | żebro kopuły (od ściany do zwornika) | 144 | 12 | 1728 | brak |
| `azgor_miech` | wielki miech na cokole, drąg do kół | 604 | 2 | 1208 | pudełko |
| `azgor_oblicowanie` | oblicowanie skarpy półki +12, 16 st. szerokości | 164 | 20 | 3280 | brak (za nim teren) |
| `azgor_paszcza_broda` | wąsy, warkocze, brązowe klamry, skała u podstawy | 1092 | 1 | 1092 | brak |
| `azgor_paszcza_helm` | hełm z grzebieniem, koła przy uszach, korona sześciu kominów | 1944 | 1 | 1944 | brak |
| `azgor_paszcza_lawa` | język lawy przez dolną wargę do fosy, rozlewisko | 668 | 1 | 668 | brak |
| `azgor_paszcza_twarz` | czaszka, brwi, oczy, nos, zęby, ruszt, brązowe wargi | 624 | 1 | 624 | jedno pudełko x ±38, z −132…−104 |
| `azgor_piec` | boczne palenisko z łukiem i kominem | 262 | 4 | 1048 | brak |
| `azgor_posadzka` | kowalski pierścień w posadzce, wys. 0,06–0,08 | 432 | 1 | 432 | brak |
| `azgor_rurociag` | rury od uszu Paszczy do miechów i wzdłuż ściany | 1504 | 1 | 1504 | brak |
| `azgor_slup_kajdan` | słup Kajdan, przygaszone runy, klamra łańcucha | 692 | 2 | 1384 | brak |
| `azgor_slup_kajdan_zlamany` | trzeci słup, ułamany, wierzchołek leży na krawędzi półki | 272 | 1 | 272 | brak |
| `azgor_slup_zaru` | wąski słup z misą ognia, r 78, wys. 15 | 216 | 8 | 1728 | pudełko 4 × 15 × 4 |
| `azgor_zebro` | pilaster ściany ze szczeliną żaru | 112 | 12 | 1344 | pudełko |
| `azgor_zwornik` | żelazny pierścień i przesłona wielkiego komina w szczycie | 380 | 1 | 380 | brak |

## Kolory i materiały
| Slot | Kolor | Materiał Roblox |
|---|---|---|
| `bazalt` | #2B2829 | Basalt |
| `bazalt2` | #3D3837 | Basalt |
| `bazalt3` | #524B47 | Basalt |
| `twarz` | #6A605A | Slate |
| `twarz2` | #554C48 | Slate |
| `kolos` | #706862 | Slate |
| `kolos2` | #57504C | Slate |
| `czern` | #0E0B0B | Slate |
| `braz` | #A06C34 | Metal |
| `braz2` | #6E4A28 | Metal |
| `zelazo` | #37363B | CorrodedMetal |
| `zelazo2` | #4B484B | CorrodedMetal |
| `skora` | #5E3B28 | Fabric |
| `skora2` | #432A1E | Fabric |
| `drewno` | #3E2C20 | Wood |
| `skorupa` | #1E1716 | Basalt |
| `inkrust` | #322D2D | Slate |
| `inkrust2` | #453930 | Slate |
| `lawa` | #FF5A12 | Neon |
| `lawa2` | #FF9A34 | Neon |
| `zar` | #D9430E | Neon |
| `oczy` | #FFB043 | Neon |
| `runa` | #3F78A8 | Neon |

Neon poza promieniem 60. `oczy` i `lawa*` mogą pulsować tagiem jak dzisiejsze `Kit.lavaOpts`. `runa` ma być słaba (Transparency
ok. 0,35), żeby nie myliła się z niebieskim brzegiem bezpiecznego kręgu; po skuciu Azgora może rozbłysnąć.

## Światła (10 PointLight, gra)
| Pozycja | Kolor | Range | Brightness |
|---|---|---|---|
| (0, 20, -90) | #FFB684 | 60 | 2.4 |
| (0, 58, -102) | #FFB070 | 40 | 1.2 |
| (44, 14, -94) | #FF9A5C | 45 | 1.6 |
| (-44, 14, -94) | #FF9A5C | 45 | 1.6 |
| (80, 22, -50) | #FFB684 | 50 | 1.6 |
| (-80, 22, -50) | #FFB684 | 50 | 1.6 |
| (88, 20, 14) | #FFB684 | 46 | 1.4 |
| (-88, 20, 14) | #FFB684 | 46 | 1.4 |
| (66, 32, -78) | #7FB0E8 | 30 | 1.0 |
| (-66, 32, -78) | #7FB0E8 | 30 | 1.0 |

Range i Brightness to propozycja przeliczona na oko z renderów, do strojenia w Studio.

## Propozycja zmian terenu (`Data/CaveShapes` → `dungeon_ashen`)
Model tego wymaga, bo dziś kopuła przy ścianie ma ok. 29 studów, a nisza pieca 30:
- `arena` h 48 → **66**, `ceiling.amp` 4 → ok. 1,5 (żebra leżą tuż pod stropem); promień 118 bez zmian,
- `furnace` (0, -134) r 22 h 30 → **(0, -124) r 50 h 76**. To więcej niż 56 z KARTA.md, decyzja Producenta. Wariant niższy:
  Paszcza i kolosy w skali ok. 0,8,
- półki: `gaps` {40, 140}, {230, 310} → **{40, 140}, {232, 308}** (półka sięga pod słupy Kajdan), `inner` 100 → **102**
  (skarpa chowa się za `oblicowanie`),
- fosa r 82–96, poziom -1,25 i przerwa bez zmian; `pool` (0, -138), `stream` i `lavafall` (0, -150) do usunięcia: zastępuje je
  `azgor_paszcza_lawa`, która wpada do fosy ok. (0, -101).

## Co zastępuje w `CaveDress/Furnace.luau`
- `columns` → `slup_zaru`, `kraweznik`; `maw` → cała Paszcza, `miech`, łańcuchy, słupy Kajdan; `walls` (rogate dysze) →
  `piec`, `zebro`, `kolo_zebate`, `rurociag`; `ledges` (kowadła, krasnoludy, sztandary) → `kolos`, `kowadlo`, `oblicowanie`.
- Zostaje: tablica strażnika na zachodniej półce z niebieską runą (fabuła; wolne miejsce ok. (-102, 12, 4), obrócić do sali),
  cząstki `embers`, `smokeColumn`, `drips`. Żar Paszczy przenieść na ok. (0, 8, -110), dym na kominy (0, 66, -128).
- Mechanika (`BossScripts/azgor.luau`) bez zmian: dyski lawy i run leżą na 0,15–0,35, czyli nad wzorem posadzki.
  Pierścień wzoru na r 49–50 pokrywa się z pierwszym bezpiecznym kręgiem fazy 3 (`SAFE_START` 50).

## Kontrola treści
Bez krwi i symboli religijnych. Żaden łańcuch nie zwisa z ramienia ani belki: idą z pięści do słupa albo z pięści w dół.
Brak suwnic. Koła mają 6 szprych. Pasy na plecach kowali są równoległe.

## Rendery
`python3 build.py [--shots 12345678] [--scale 50] [--no-render]`, potem `python3 montage.py v1`. Kadry 1 i 2: FOV 70 jak w Roblox.
Ściany, kopuła, posadzka, lawa w fosie, gracz (5,5) i boss (16) to TLO, nie ma ich w GLB. Boss stoi z boku (25, -20), żeby nie
zasłaniał Paszczy; w grze zaczyna na środku i z wejścia zakrywa jej usta.
