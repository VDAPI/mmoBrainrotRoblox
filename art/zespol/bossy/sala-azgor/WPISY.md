# Wpisy: bossy.sala-azgor v2 (Palenisko Azgora)

Plików wspólnych ani `src/` nie ruszałem. Poniżej to, co potrzebne przy wstawianiu do gry.

## Zmiany v1 → v2 (krytyka-sale-v1)
1. **Paszcza** wyrzeźbiona od nowa i podniesiona o 7: nawis brwi, oczy cofnięte w czarne oczodoły (wąskie szparki żaru), usta to rozwarte palenisko z
   wyrwaną kratą (kły z prętów) i wyszczerbionym bazaltem na dole. Lawa: 4 wąskie strugi, na każdej 8 płyt czarnej skorupy.
2. **Broda**: jedna masa pod żelaznym progiem paleniska, 7 warkoczy różnej długości, 2 obręcze; wąsy z ostro zakończonych, ciosanych pasm.
3. **Rura** wchodzi w dyszę miecha. **Koła** (także przy hełmie) mają oś i łożysko: ścienne na słupie z półki, te przy hełmie na wsporniku w hełmie.
4. **Kolosy**: brwi, nos, kości policzkowe i oczodoły; młot +30 %, kamienny. Świecąca szczelina pilastrów usunięta, więc nic nie świeci w kroku.
5. **Kolor**: chłodny bazalt wszędzie; żar tylko w Paszczy, fosie, 4 paleniskach i jako niskie węgle w misach nad fosą. Płomienie z mis zniknęły.
   Światła boczne są chłodne. Boss w renderach stoi w (0, -10).
Części: moduły powtarzane mają najwyżej 4 materiały; krawężnik i oblicowanie są dwa razy dłuższe i dwa razy rzadsze.

## Co to jest
Serce krasnoludzkiej kuźni-kolosa. Na północy **Paszcza Pieca**: twarz kowala wykuta w bazalcie i żelazie, szczyt y 73, szerokość ok. 72 (z kołami 95).
Otwór ust zajmuje mniej więcej y 15–32, czyli nad barkami bossa (16) stojącego w środku, a oczy są na y ok. 43–48. Na półkach +12 czterech
skamieniałych kowali. Dwaj północni wciąż ciągną napięte łańcuchy do dwóch całych słupów Kajdan, dwaj boczni trzymają łańcuchy zerwane. Trzeci słup
jest ułamany: Azgor się uwolnił. Wokół miechy, koła zębate, rury, paleniska i bazaltowe słupy; żelazne żebra zbiegają się w wielkim kominie.

## Układ
- Początek = środek walki, gra (0, 0, -10). Blender (x, y, z) → gra (x, z, -y - 10). 1 jednostka = 1 stud. GLB ma Y w górę.
- `v2.glb`: każda siatka raz, w swoim pierwszym miejscu. **Wszystkie ustawienia: `v2_ustawienie.json`** (współrzędne gry, `yaw` w
  stopniach = `CFrame.Angles(0, rad(yaw), 0)`, `scale`). Pozycja dotyczy **początku obiektu z GLB**, nie środka siatki: po
  imporcie do Roblox trzeba doliczyć przesunięcie środka. Przód modułu patrzy w lokalne +Z gry.
- `zebro` i `luk` mają początek w środku sali, więc ich kopie różnią się tylko obrotem.
- Kontrakt: skrypt sprawdza wierzchołki. W promieniu 74 nic wyższego niż 0,1; do r 80 poniżej 28 stoją tylko
  słupy z misami (r 78) i krawężnik. Grobla i nisza wejścia puste.

## Obiekty (23 siatki; trójkąty: 13486 unikalnych, 35202 w scenie; części po rozbiciu na materiały: 74 unikalnych, 265 w scenie)
| Obiekt | Co to | Trójkąty | Mat. | Sztuk | Razem tr. | Kolizja |
|---|---|---|---|---|---|---|
| `azgor_bazalt_slupy` | grupa bazaltowych słupów pod ścianą (r 114) | 160 | 2 | 10 | 1600 | pudełko |
| `azgor_kolo_zebate` | koło zębate z osią, łożyskiem i słupem do półki, promień 10 × skala | 504 | 2 | 6 | 3024 | brak |
| `azgor_kolos` | skamieniały krasnolud-kowal z młotem na plecach, 31 st. | 1468 | 4 | 4 | 5872 | brak (półka nieosiągalna) |
| `azgor_kowadlo` | kowadło z wielkim młotem, zachodnia półka | 140 | 4 | 1 | 140 | brak |
| `azgor_kra` | kra zastygłej skorupy na lawie | 80 | 1 | 18 | 1440 | brak |
| `azgor_kraweznik` | niski krawężnik nad fosą, r 80, wys. 2,1, odcinek 15° | 72 | 2 | 20 | 1440 | jak dzisiejszy `MoatRail`: brak |
| `azgor_lancuch_napiety` | napięty łańcuch kowal → słup, 27 st., dwie runy | 688 | 2 | 2 | 1376 | brak |
| `azgor_lancuch_zerwany` | zerwany łańcuch z pięści kowala, ostatnie ogniwo rozgięte | 616 | 2 | 2 | 1232 | brak |
| `azgor_luk` | żebro kopuły (od ściany do zwornika) | 144 | 1 | 12 | 1728 | brak |
| `azgor_miech` | wielki miech na cokole, drąg do kół | 604 | 4 | 2 | 1208 | pudełko |
| `azgor_oblicowanie` | oblicowanie skarpy półki +12, odcinek 18,4° (ok. 32 st.) | 328 | 2 | 10 | 3280 | brak (za nim teren) |
| `azgor_paszcza_broda` | wąsy, masa brody, 7 warkoczy, 2 obręcze, skała u podstawy | 1010 | 4 | 1 | 1010 | brak |
| `azgor_paszcza_helm` | żelazny hełm, ostrze nad nosem, koła z osiami, korona połamanych kominów | 1538 | 5 | 1 | 1538 | brak |
| `azgor_paszcza_lawa` | 4 strugi lawy ze skorupą i rozlewisko w fosie | 1052 | 2 | 1 | 1052 | brak |
| `azgor_paszcza_twarz` | czaszka, brwi, oczy, nos, palenisko w ustach, krata, próg | 1042 | 11 | 1 | 1042 | jedno pudełko x ±38, z −132…−100 |
| `azgor_piec` | boczne palenisko z łukiem i kominem | 262 | 4 | 4 | 1048 | brak |
| `azgor_posadzka` | kowalski pierścień w posadzce, wys. 0,06–0,08 | 432 | 2 | 1 | 432 | brak |
| `azgor_rurociag` | rury od uszu Paszczy do miechów i wzdłuż ściany | 1680 | 4 | 1 | 1680 | brak |
| `azgor_slup_kajdan` | słup Kajdan, przygaszone runy, klamra łańcucha | 692 | 4 | 2 | 1384 | brak |
| `azgor_slup_kajdan_zlamany` | trzeci słup, ułamany, wierzchołek leży na krawędzi półki | 272 | 3 | 1 | 272 | brak |
| `azgor_slup_zaru` | wąski słup z misą węgli, r 78, wys. ok. 13 | 210 | 3 | 8 | 1680 | pudełko 4 × 12 × 4 |
| `azgor_zebro` | pilaster ściany | 112 | 2 | 12 | 1344 | pudełko |
| `azgor_zwornik` | żelazny pierścień i przesłona wielkiego komina w szczycie | 380 | 4 | 1 | 380 | brak |

## Kolory i materiały
| Slot | Kolor | Materiał Roblox |
|---|---|---|
| `bazalt` | #1F222B | Basalt |
| `bazalt2` | #2C303C | Basalt |
| `bazalt3` | #3E434F | Basalt |
| `twarz` | #5B5E66 | Slate |
| `twarz2` | #454850 | Slate |
| `kolos` | #62666F | Slate |
| `kolos2` | #4E525C | Slate |
| `czern` | #08090C | Slate |
| `braz` | #86643C | Metal |
| `braz2` | #574632 | Metal |
| `zelazo` | #2B2D34 | CorrodedMetal |
| `zelazo2` | #41454F | CorrodedMetal |
| `skora` | #4A372C | Fabric |
| `drewno` | #372B24 | Wood |
| `skorupa` | #15141A | Basalt |
| `inkrust` | #24262E | Slate |
| `inkrust2` | #2E3038 | Slate |
| `lawa` | #FF6A14 | Neon |
| `zar` | #B8370A | Neon |
| `oczy` | #FF7A1E | Neon |
| `runa` | #3F78A8 | Neon |

Neon poza promieniem 60. `oczy` i `lawa` mogą pulsować tagiem jak dzisiejsze `Kit.lavaOpts`. `runa` ma być słaba (Transparency
ok. 0,35), żeby nie myliła się z niebieskim brzegiem bezpiecznego kręgu; po skuciu Azgora może rozbłysnąć.

## Światła (10 PointLight, gra)
| Pozycja | Kolor | Range | Brightness |
|---|---|---|---|
| (0, 20, -111) | #FF7A30 | 36 | 3.0 |
| (0, 10, -90) | #FF8A48 | 60 | 2.0 |
| (46, 9, -96) | #FF8A48 | 34 | 1.3 |
| (-46, 9, -96) | #FF8A48 | 34 | 1.3 |
| (76, 34, -44) | #BCC8E0 | 52 | 1.5 |
| (-76, 34, -44) | #BCC8E0 | 52 | 1.5 |
| (84, 32, 4) | #BCC8E0 | 48 | 1.4 |
| (-84, 32, 4) | #BCC8E0 | 48 | 1.4 |
| (26, 46, -74) | #A9BCE0 | 46 | 1.2 |
| (-26, 46, -74) | #A9BCE0 | 46 | 1.2 |

W renderach światła gasną przy Range jak w Roblox, a lawa nie oświetla skał. Brightness to propozycja na oko, do strojenia w Studio.
Ściany i strop: teren w chłodnym bazalcie ok. #2A2E3A.

## Propozycja zmian terenu (`Data/CaveShapes` → `dungeon_ashen`)
Model tego wymaga, bo dziś kopuła przy ścianie ma ok. 29 studów, a nisza pieca 30:
- `arena` h 48 → **66**, `ceiling.amp` 4 → ok. 1,5 (żebra leżą tuż pod stropem); promień 118 bez zmian,
- `furnace` (0, -134) r 22 h 30 → **(0, -124) r 50 h 76**. To więcej niż 56 z KARTA.md, decyzja Producenta. Wariant niższy:
  Paszcza i kolosy w skali ok. 0,8,
- półki: `gaps` {40, 140}, {230, 310} → **{40, 140}, {232, 308}** (półka sięga pod słupy Kajdan), `inner` 100 → **102**
  (skarpa chowa się za `oblicowanie`),
- fosa r 82–96, poziom -1,25 i przerwa bez zmian; `pool` (0, -138), `stream` i `lavafall` (0, -150) do usunięcia: zastępuje je
  `azgor_paszcza_lawa`, która wpada do fosy ok. (0, -100).

## Co zastępuje w `CaveDress/Furnace.luau`
- `columns` → `slup_zaru`, `kraweznik`; `maw` → cała Paszcza, `miech`, łańcuchy, słupy Kajdan; `walls` (rogate dysze) →
  `piec`, `zebro`, `kolo_zebate`, `rurociag`; `ledges` (kowadła, krasnoludy, sztandary) → `kolos`, `kowadlo`, `oblicowanie`.
- Zostaje: tablica strażnika na zachodniej półce z niebieską runą (fabuła; wolne miejsce ok. (-102, 12, 4), obrócić do sali),
  cząstki `embers`, `smokeColumn`, `drips`. Żar Paszczy przenieść na ok. (0, 17, -112), dym na kominy (0, 73, -126).
- Mechanika (`BossScripts/azgor.luau`) bez zmian: dyski lawy i run leżą na 0,15–0,35, czyli nad wzorem posadzki.
  Pierścień wzoru na r 49–50 pokrywa się z pierwszym bezpiecznym kręgiem fazy 3 (`SAFE_START` 50).

## Kontrola treści
Bez krwi i symboli religijnych. Żaden łańcuch nie zwisa z ramienia ani belki: idą z pięści do słupa albo z pięści w dół.
Brak suwnic. Koła mają 6 szprych. Pasy na plecach kowali są równoległe.

## Rendery
`python3 build.py [--shots 12345678] [--scale 50] [--no-render]`, potem `python3 montage.py v2`. Kadry 1 i 2: FOV 70 jak w Roblox.
Ściany, kopuła, posadzka, lawa w fosie, gracz (5,5) i boss (16, w środku walki) to TLO, nie ma ich w GLB. Kadry te same co w v1; w kadrze 4 punkt
celowania jest o 6 wyżej, bo Paszcza się podniosła, a w kadrze 2 gracz stoi 15 studów przed bossem. `build.py` buduje teraz v2; v1 odtwarza commit 38a8a07.

## v2a (R06, wersja w grze)
Uwagi krytyka: broda z 5 grubych warkoczy, lawa tylko między nimi w 3 strugach, żar bocznych pieców jaśniejszy (`zar2` #E85A14), błękit
kamieni i inkrustacji o 30 % mniej nasycony (`PAL` w `build.py`). 13 046 trójkątów unikalnych, 34 762 w scenie, 265 części, kontrakt ok.
Nisza pieca w grze: (0, -116) r 50 h 78. Tablica strażnika stoi w (-106, 12, 3). Do gry: `tools/kit/boss_halls.py`.
