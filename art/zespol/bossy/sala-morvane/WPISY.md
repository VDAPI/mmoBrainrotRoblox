# bossy.sala-morvane v1: Grobowiec Morvane (`dungeon_duskwood`, lvl 45)

Królewska krypta rodu Vael. Czternaście smukłych filarów niesie wysokie żebra zbiegające się w kamiennym pierścieniu
nad środkiem. Między filarami galeria (+14) z balustradą i kamiennymi królami w niszach, pod nią sarkofagi rycerzy.
**Podpis sali:** absyda na północy, w niej pęknięty na pół, rozchylony sarkofag królowej (30 st. szer.), z pęknięcia
wychodzi zimna mgła, nad nim posąg młodej królowej (35,5 st. bez korony, razem z koroną ok. 40, na cokole 8,6 i podeście
4,1) z twarzą rozciętą jednym zygzakiem, w snopie księżyca. 456 świec to jedyne ciepło.

## Współrzędne i import
- Blender (x, y, z) → gra (x, z, −y − 10): początek modelu = środek walki (0, 0, −10).
- `v1.glb`: każda siatka **raz, w swoim własnym początku** (nie na miejscu w sali). Gdzie stoi: `rozmieszczenie.json`:
  `places` = punkty gry (x, y, z, rotY w stopniach, scale). `center` i `size` = środek i wymiar obrysu siatki w jej
  układzie (Roblox ustawia MeshPart środkiem obrysu): `CFrame.new(x,y,z) * Angles(0, rad(rotY), 0) * CFrame.new(center * scale)`.
- Elementy powtarzane mają lokalne −Z gry = na zewnątrz sali, +Z = do środka (przy rotY 0, czyli na północy).
- **24 siatki, 24 466 trójkątów do importu** (największa 4 968). W scenie z powtórzeniami **79 790**: patrz „Ryzyka”.

| Siatka `morvane_*` | Trójkąty × sztuk | Co to |
|---|---|---|
| `posadzka` | 164 × 8 | wycinek 45° czarnej mozaiki, r 15–74, same górne ściany, do 0,09 |
| `medalion` | 206 × 1 | herb w środku (r 14,7), droga procesji od wejścia i do absydy |
| `filar` | 462 × 14 | filar z wiązką lasek + żebro do pierścienia (r 87, żebro do 52 st.) |
| `luk_scienny` | 160 × 12 | ostry łuk między filarami, nad galerią |
| `zwornik` | 844 × 1 | kamienny pierścień z koroną nad środkiem (dół 48,2) |
| `galeria` | 983 × 12 | przęsło: wnęka na sarkofag, dwie ostrołukowe nisze z urnami, gzyms, balustrada |
| `nisza` | 152 × 12 | ramka za królem na galerii |
| `krol_tarcza`, `krol_berlo` | 830 × 6, 782 × 6 | kamienni królowie (z cokołem 18 st.) |
| `sarkofag_rycerza` | 740 × 10 | rycerz na wieku, 12 st. |
| `sarkofag_straznika` | 2 345 × 2 | Strażnik Krypty: 17,5 st., słupki, uchylone wieko z zimnym światłem, łańcuchy |
| `podest` | 1 297 × 1 | 4 stopnie i podest 4,1; gruz, spadła połowa wieka |
| `luk_absydy` | 1 018 × 1 | wielki łuk z herbem w koronie i dwoma krukami |
| `zebro_absydy` | 152 × 6 | laski i żebra absydy |
| `sarkofag_krolowej_l`, `_p` | 411, 455 | połówki sarkofagu, puste w środku |
| `cokol`, `posag`, `posag_glowa` | 488, 4 968, 4 908 | cokół z krukami, suknia z płaszczem i drzewcem, głowa z koroną z gałęzi |
| `mgla` | 2 004 × 1 | przezroczyste pasma i ławice na stopniach |
| `snop` | 72 × 1 | dwa stożki światła z oculusa |
| `swiece` | 255 × 57 | rządek 8 świec, 4,4 × 2 st. |
| `choragiew` | 364 × 6 | podarta chorągiew rodu, wisi płasko przy filarze (dół od 6,4) |
| `portal` | 406 × 1 | brama wejścia z krukiem na południowej ścianie |

## Punkty walki (gra x, z)
- Sarkofagi Strażników: środek (±76, 23,8), obrys obejmuje punkt **(±78, 25)**; zerwane łańcuchy leżą od strony areny,
  więc kotwica łańcucha bossa pasuje do słupków w narożnikach (kółka na wys. 4,4).
- Absyda (0, −128): podest 4,1; połówki sarkofagu środek (0, −117,5), posąg (0, −136).
- Sprawdzone w `build.py` („KONTRAKT OK”): w promieniu 74 nic wyższego niż 0,1; pas |x| < 14 od wejścia do środka pusty;
  wszystko nad areną (r < 74) powyżej 28.

## Kolory i materiały Roblox
| Slot | Kolor | Materiał |
|---|---|---|
| kamien / kamien_j / kamien_c | #4C4B54 / #6A6871 / #303038 | Slate |
| cien (tła nisz, przekrój pęknięć) | #17171C | Basalt |
| marmur / marmur_c (królowa, jej sarkofag) | #A3A2A6 / #7C7A82 | Marble |
| krol | #8A8890 | Limestone |
| mozaika_a / _b / _c, inkrust | #141418 / #1D1D23 / #282830, #34343D | Basalt / Basalt / Slate, Metal |
| zelazo, srebro, drewno | #565660, #AEB4C2, #3B2A1F | CorrodedMetal, Metal, Wood |
| tkanina / tkanina_c (jedyny fiolet, przygaszony) | #2C2536 / #1D1A26 | Fabric |
| wosk, plomien | #CDBD9A, #FFB35C | SmoothPlastic, **Neon** |
| blask (wnętrze sarkofagów, szczelina twarzy, kamień korony) | #A9C8E8 | **Neon** |
| mgla | #B4C6DA | SmoothPlastic, Transparency 0,88, CastShadow off |
| snop | #BCD0EA | Neon, Transparency 0,97, CastShadow off |

Neon w promieniu 60 od środka: brak. Najbliższe świece r ok. 80.

## Światła (9, limit 10; gra x, y, z)
- Świece PointLight #FFB066: (±15, 9, −98) zasięg 34; (±55, 13, −59,5) i (±68,6, 13, 17,7) zasięg 40, Brightness ok. 1,5.
- Zimne PointLight #A9C8E8 (0, 12, −117,5) zasięg 26 (z pęknięcia); #8FB0E0 (0, 34, −149) zasięg 40 (tło posągu).
- Księżyc: SpotLight #C4D8F6 z (−11, 56, −111) na (0, 33, −132), kąt 88°, zasięg 60, Brightness ok. 6, cienie włączone.
- W renderach otoczenie `dungeonTomb` udaje słabe chłodne wypełnienie z góry. W grze poziom ambientu dobrać po imporcie.

## Kolizja
- Pudełka: filary (3,5 × 28 × 3,5), sarkofagi, cokół posągu, połówki sarkofagu, słupy wielkiego łuku i portalu, balustrada
  (ściana 3,5 nad krawędzią galerii), stopnie (klin albo 4 płyty; wystarczy też sam teren `dais`).
- Bez kolizji: posadzka, medalion, żebra, łuki, zwornik, mgła, snop, świece, chorągwie, łańcuchy, królowie, nisze.

## Co zmienić w kodzie
**`CaveDress/Tomb.luau`, zastępuje:** `TombSarcophagus_*` z arkadami, `GhostBasket_*` (zielony ogień znika: jedyne
ciepło to świece), `TombChandelier` (nad środkiem jest zwornik), `MorvaneSarcophagus` razem z posągiem i banerami,
`GalleryMourner_*`. **Zostaje:** napis „Morvane z rodu Vael” (przenieść na podest pod spadłe wieko, ok. (−8, 4,2, −120)),
cząsteczki `mist` (przy pęknięciu i na galerii), `dustBeam` (przenieść do snopa), krople `drips`.

**`Data/CaveShapes.byMap.dungeon_duskwood`, propozycja kształtu terenu (kontrakt areny bez zmian):**
- `terrace` galerii: `gaps = { { 57, 123 }, { 255, 285 } }` zamiast `{ 50, 130 }, { 245, 295 }`, żeby galeria dochodziła do filarów.
- absyda: r 30 zamiast 26, środek (0, −124), h 62 zamiast 36, świetlik (`skyhole`) r 9 w tym samym punkcie.
- strop podniesiony do 60 w pasie |x| < 28, z od −56 do −114, żeby kopuła nie ucinała wielkiego łuku i korony posągu.
- `ring` w posadzce: pasy i szprychy usunąć, cała posadzka Basalt. Mozaika leży do 0,09 nad terenem, więc teren areny
  musi być dokładnie płaski na y 0.
- dais bez zmian (r 14, h 4): chowa się w stopniach.

## Zgodność z fabułą i zakazami
Herb: cierń w kręgu (bor.md A5). Drzewce złamanej włóczni Cierń Vaela zostaje (bor.md E2), bez jelca i ostrza. Korona to
gałęzie ze srebra, nie wieniec cierniowy. Brak krzyży, krwi, czaszek i mieczy.

## Ryzyka
- 79 790 trójkątów w scenie. Jeśli limit 35 000 z KARTY dotyczy widocznych trójkątów, a nie importu, pierwsze do cięcia:
  `swiece` (14,5 tys.) i `galeria` (11,8 tys.).
- Mgła i snop w Roblox nie mają miękkich krawędzi: siatka daje bryłę, miękkość dołożą cząsteczki i `Beam`.
- Kształt terenu trzeba sprawdzić w silniku: tło w renderach liczy kopułę wzorem z `CaveTerrain`, resztę upraszcza.

Kamera w renderach 1–2: pionowy kąt 59° (gra 70°), więc w grze widać trochę szerzej.
