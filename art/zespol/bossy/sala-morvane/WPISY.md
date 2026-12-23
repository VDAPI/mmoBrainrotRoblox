# bossy.sala-morvane v2: Grobowiec Morvane (`dungeon_duskwood`, lvl 45)

Królewska krypta rodu Vael. Czternaście smukłych filarów niesie wysokie, chłodne żebra zbiegające się w kamiennym
pierścieniu. Między filarami galeria (+14) z balustradą i kamiennymi królami w niszach, pod nią sarkofagi rycerzy.
**Podpis sali:** absyda na północy: pęknięty na pół sarkofag królowej, z pęknięcia wychodzi zimna mgła, nad nim posąg
młodej królowej (razem z koroną ok. 40) z twarzą rozciętą zygzakiem, w snopie księżyca. 222 świece to jedyne ciepło.

## Liczby
| | v1 | v2 | limit |
|---|---|---|---|
| trójkąty unikalne (import) | 24 466 | **16 431** | 35 000 |
| trójkąty w scenie z kopiami | 79 790 | **41 508** | 45 000 |
| siatki | 24 | **24** (największa 4 056) | 24 (≤ 5 000) |
| części po rozbiciu na materiały, unikalne | – | **69** | – |
| części po rozbiciu na materiały, w scenie | – | **289** | 300 |
| materiały na powtarzany obiekt | do 6 | **≤ 4** | 4 |

`build.py` przerywa pracę, gdy powtarzany obiekt ma ponad 4 materiały albo slot bez ścianek.

## Uwagi krytyka v1
1. **Budżet.** Trójkąty: świece 100 (krytyk 90; kopii 37 zamiast 57), galeria 505, królowie 422 / 498 / 306, sarkofag 382
   (otwarty 462), posąg z głową 6 511 (gęstsza siatka ust), filar 264, Strażnik 1 334, mgła ze snopem 392.
2. **Światło** (`v2_1.png`, luminancja 0–255): średnia kadru **39,9** (było 20,4), pikseli < 20 **14 %** (było 60 %),
   przęsła z królami średnio 40–53 (tło wnęk 30–38). Żebra: chłodny szary `kamien_j`, ciepłe lampy ich nie sięgają.
3. **Berło** kamienne, 3,5 do 8,4 w bok od osi, pochylone 10°, trzyma je jedna dłoń (druga na sercu), nad ramieniem
   rozchyla się w koronę cierni 4,6. Tak samo królowie z berłem: z boku, jedna dłoń.
4. **Posadzka:** pierścienie i ciernie ok. 8 % jaśniejsze od jasnych płyt, szprych cierni 4 zamiast 8, mat (roughness 0,85).
   Lampy świec dalej od posadzki (y 19) i słabsze, złotych plam na arenie nie ma.
5. **Przęsła:** siedem z dwunastu ma odmianę, opis pod tabelą siatek. Trumna królowej: chłodny marmur w zimnym świetle z pęknięcia.

## Współrzędne i import
- Blender (x, y, z) → gra (x, z, −y − 10): początek modelu = środek walki (0, 0, −10).
- `v2.glb`: każda siatka **raz, w swoim własnym początku**. Gdzie stoi: `rozmieszczenie.json`: `places` = punkty gry (x, y, z,
  rotY w stopniach, scale), `center` i `size` = obrys siatki w jej układzie:
  `CFrame.new(x,y,z) * Angles(0, rad(rotY), 0) * CFrame.new(center * scale)`.
- Elementy powtarzane mają lokalne −Z gry = na zewnątrz sali, +Z = do środka (przy rotY 0, czyli na północy).

| Siatka `morvane_*` | Trójkąty × sztuk | Mat. | Co to |
|---|---|---|---|
| `posadzka` | 274 × 4 | 3 | ćwiartka czarnej mozaiki, r 15–74, same górne ściany, do 0,085 |
| `medalion` | 206 × 1 | 3 | herb w środku (r 14,7), droga od wejścia i do absydy |
| `filar` | 264 × 14 | 2 | filar z laskami + żebro do pierścienia |
| `zwornik` | 380 × 1 | 4 | kamienny pierścień z koroną nad środkiem (dół 48,2) |
| `wneka` | 190 × 12 | 2 | ostry łuk nad galerią + nisza króla (początek na środku sali) |
| `galeria` | 505 × 10 | 3 | przęsło: wnęka na sarkofag, dwie nisze z urnami, gzyms, balustrada |
| `galeria_zawalona` | 621 × 2 | 3 | to samo ze zwaloną balustradą i gzymsem, gruz przed wnęką |
| `krol_tarcza` / `_berlo` / `_rozbity` | 422 × 6 / 498 × 4 / 306 × 2 | 2 | królowie z cokołem; rozbity: złamany w pasie, głowa leży obok |
| `sarkofag_rycerza` | 382 × 8 | 2 | rycerz na wieku, 12 st. |
| `sarkofag_otwarty` | 462 × 2 | 3 | pusty, czarny w środku; wieko z rycerzem zsunięte na posadzkę |
| `sarkofag_straznika` | 1 334 × 2 | 4 | 17,5 st., słupki, uchylone wieko z zimnym światłem, łańcuchy |
| `ciernie` | 306 × 3 | 1 | czarne pnącza z posadzki po balustradzie do niszy króla |
| `podest` | 1 311 × 1 | 5 | 4 stopnie, podest 4,1, cokół posągu z krukami, gruz, spadła połowa wieka |
| `luk_absydy`, `zebro_absydy` | 774 × 1, 112 × 6 | 4, 2 | wielki łuk z herbem i krukami; laski i żebra absydy |
| `sarkofag_krolowej` | 696 × 1 | 5 | obie rozchylone połówki, puste w środku |
| `posag`, `posag_glowa` | 2 455, 4 056 | 3, 5 | królowa z berłem; głowa z koroną z gałęzi |
| `mgla` | 392 × 1 | 2 | dwa pasma i ławice na stopniach + dwa stożki snopa |
| `swiece` | 100 × 37 | 2 | rządek 6 świec |
| `choragiew`, `portal` | 83 × 6, 302 × 1 | 2, 3 | chorągiew rodu przy filarze; brama wejścia z krukiem |

**Przęsła** (kąt od północy, + = wschód): 48 i −136 zawalona balustrada · −48 i 92 rozbity król · 70 i −92 otwarty pusty
sarkofag · −70, 92 i −136 ciernie · ±114 Strażnicy. Z wejścia widać cztery różne naraz: −70, −48, 48, 70.

## Punkty walki (gra x, z)
- Sarkofagi Strażników: środek (±76, 23,8), obrys obejmuje **(±78, 25)**; zerwane łańcuchy od strony areny, kółka na wys. 4,4.
- Absyda (0, −128): podest 4,1; sarkofag środek (0, −117,5), posąg (0, −136).
- `build.py` „KONTRAKT OK”: w promieniu 74 nic wyższego niż 0,1; pas |x| < 14 pusty; nad areną (r < 74) nic poniżej 28.

## Kolory i materiały Roblox
| Slot | Kolor | Materiał |
|---|---|---|
| kamien / kamien_j / kamien_c | #50525E / #6C7080 / #343640 | Slate |
| cien (wnętrza, przekrój pęknięć), ciern | #17171C, #25232B | Basalt, Slate |
| marmur / marmur_c (królowa, jej sarkofag, berło) | #A3A2A6 / #787E8E | Marble |
| krol | #9A9CA8 | Limestone |
| mozaika_a / _b, inkrust | #202026 / #25252C, #28282F | Basalt / Basalt, Slate |
| zelazo, srebro | #565660, #AEB4C2 | CorrodedMetal, Metal |
| tkanina (jedyny fiolet, przygaszony) | #2C2536 | Fabric, DoubleSided |
| wosk, plomien | #CDBD9A, #FFB35C | SmoothPlastic, **Neon** |
| blask (wnętrze sarkofagów, szczelina twarzy, kamień korony) | #A9C8E8 | **Neon** |
| mgla / snop | #B4C6DA / #BCD0EA | SmoothPlastic 0,88 / Neon 0,97 przezroczystości, CastShadow off |

Neon w promieniu 60 od środka: brak. Teren: ściany ok. #40424C, strop ok. #3A3C46, posadzka #141419.

## Światła (9, limit 10; gra x, y, z)
- Świece PointLight #FFB066: (±20, 7, −96) zasięg 26, Brightness ok. 0,7; (±60,9, 19, −64,9) i (±76, 19, 20,7) zasięg 36, ok. 1,2.
- Zimne PointLight #A9C8E8 (0, 11, −108) zasięg 30 (z pęknięcia); #8FB0E0 (0, 34, −149) zasięg 40 (tło posągu).
- Księżyc: SpotLight #C4D8F6 z (−11, 56, −111) na (0, 33, −132), kąt 88°, zasięg 60, Brightness ok. 5, cienie włączone.
- **Połowę jasności daje otoczenie.** W renderze to płaskie chłodne światło (#949DB4) i słabe światło z kopuły. W grze:
  `Ambient` presetu `dungeonTomb` podnieść w stronę ok. #4A5062 i dobrać tak, by przęsła miały 35–45/255 (liczba do
  sprawdzenia w silniku, nie zmierzona).

## Kolizja
- Pudełka: filary (3,5 × 28 × 3,5), sarkofagi (także zsunięte wieko), cokół posągu, połówki sarkofagu, słupy wielkiego łuku
  i portalu, balustrada (ściana 3,5, **także w zawalonym przęśle**), stopnie (klin albo teren `dais`).
- Bez kolizji: posadzka, medalion, żebra, łuki, zwornik, mgła, świece, chorągwie, łańcuchy, królowie, nisze, ciernie, gruz.

## Co zmienić w kodzie
**`CaveDress/Tomb.luau`, zastępuje:** `TombSarcophagus_*` z arkadami, `GhostBasket_*`, `TombChandelier`,
`MorvaneSarcophagus` razem z posągiem i banerami, `GalleryMourner_*`. **Zostaje:** napis „Morvane z rodu Vael” (na podest pod
spadłe wieko, ok. (−8, 4,2, −120)), cząsteczki `mist` (przy pęknięciu i na galerii), `dustBeam` (do snopa), krople `drips`.

**`Data/CaveShapes.byMap.dungeon_duskwood`, propozycja kształtu terenu (kontrakt areny bez zmian):**
- `terrace` galerii: `gaps = { { 57, 123 }, { 255, 285 } }` zamiast `{ 50, 130 }, { 245, 295 }`.
- absyda: r 30 zamiast 26, środek (0, −124), h 62 zamiast 36, świetlik (`skyhole`) r 9 w tym samym punkcie.
- strop podniesiony łagodnie do 61 przed wielkim łukiem: pełna wysokość |x| < 28 i z < −80, schodzi do zera przy |x| 44 i z −54.
- `ring` w posadzce: pasy i szprychy usunąć, cała posadzka Basalt, na arenie dokładnie płasko na y 0.
- dais bez zmian (r 14, h 4): chowa się w stopniach.

## Zgodność z fabułą i zakazami
Herb: cierń w kręgu (bor.md A5). Zgodnie z krytyką królowa trzyma kamienne berło z koroną cierni zamiast złamanego drzewca
włóczni; bor.md E2 przewidywał w tym miejscu drzewce Ciernia Vaela, więc to odstępstwo do potwierdzenia. Korona to
gałęzie ze srebra. Brak krzyży, krwi, czaszek i mieczy.

## Ryzyka
- 289 części w scenie to blisko limitu 300: nowe dekoracje tylko kosztem świec (2 części na rządek).
- Mgła i snop w Roblox nie mają miękkich krawędzi: miękkość dołożą cząsteczki i `Beam`.
- Kształt terenu trzeba sprawdzić w silniku: tło w renderach liczy kopułę wzorem z `CaveTerrain`, resztę upraszcza.

Kadry: 1 wejście, 2 kamera walki, 3 półlot, 4 absyda, 5 twarz, 6 Strażnik (te same kamery co v1). Pionowy kąt w 1–2: 59° (gra 70°).

## W grze (R06)
Wersja v2 bez zmian. Przy zaklęciu z sarkofagu świeci rycerz na wieku (slot `krol`) i światło pod wiekiem (`blask`). Napis „Morvane z rodu
Vael” leży za sarkofagiem (-8, 4,2, -126,5), bo w (-8, -120) zakryłby go sarkofag. Do gry: `tools/kit/boss_halls.py`.
