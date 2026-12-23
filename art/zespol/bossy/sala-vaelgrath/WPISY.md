# Wpisy: bossy.sala-vaelgrath v2 (Leże Vaelgratha, finał gry)

Nic w `src/` nie zmieniałem. Niżej to, co trzeba zrobić przy wstawianiu do gry.

## Co zmienia v2 (uwagi krytyka)
1. **10 lamp**, liczone w skrypcie (`assert`). Reszta to otoczenie: `ambient()` odpowiada `Lighting.Ambient`, a Neon w renderze nie oświetla
   sąsiadów i nie rzuca cienia (jak w Roblox).
2. **Posadzka matowa** (bez połysku), szczeliny węższe o ok. 40 %, ich kontrast z taflą w renderze spadł o ok. 25–30 % (uwaga prosiła o 50 %: resztę da `pekniecie` `#34454F`). Kosze dają słabą plamę w promieniu 9. W kadrach 2 i 3 leżą próbne kręgi ciosów.
3. **Oczodoły** głębokie, ślepe i czarne, w każdym jeden błysk szer. 4 (`oko`, osobny Neon: gra może go rozpalić w fazie 3). Czaszka i żuchwa rzeźbione
   w połowie i odbite, więc symetryczne (bez zębów i rogów, te też są parami); czarny odłamek usunięty.
4. **Kręgi co ≤ 11** i szyja doprowadzona do potylicy: omija dziurę od zachodu, ostatni kręg tkwi w czaszce.
5. **Ściany** o mniejszym nasyceniu (w renderze ok. -23 %, w HEX ok. -40 %) i 8 płaszczyzn lodu ze szczelinami (`sciana`). **Śmiałków 3**, ok. dwa razy więksi, jasni, stopy ok. 5 nad ziemią, przed kolcami.
Sloty kolorów: 83 → 55 w imporcie, w scenie 203 części; żaden powtarzany obiekt nie ma więcej niż 4.

## Co to jest
Walka toczy się **wewnątrz szkieletu pradawnego smoka**, wielokrotnie większego od Vaelgratha, wmarzniętego w lodowiec.
Kręgosłup biegnie grzbietem sklepienia z południa na północ, żebra schodzą po wschodniej i zachodniej ścianie jak łuki
katedry (ostatnia para urwana), szyja skręca na zachód, omija dziurę w kopule i kończy się kolosalną czaszką na północy.
W rozwartej szczęce leży gniazdo Vaelgratha: kruszony lód, stare kości, złoto i 5 lodowych jaj, w słupie zorzy z dziury.
Pod szczęką zamarznięta kaskada ze skarbem u stóp. Między żebrami bryły przezroczystego lodu: skarb, zbroje królów,
trzej jaśni śmiałkowie zamarznięci w pół kroku. Cztery kosze trzymane przez trzy smocze szpony są jedynym ciepłym światłem.

## Układ
Początek modelu = środek walki = gra (0, 0, -10). Blender (x, y, z) → gra (x, z, −y − 10), obrót o osi pionowej bez zmian znaku.
GLB jest już w układzie Y w górę: wystarczy postawić całość w (0, 0, -10). Obiekty `_01`, `_02`… to ta sama siatka
wstawiona wiele razy; pozycje, obroty i skale są w GLB i w `INST` w `build.py`.

| Obiekt | Trójkąty × sztuk | Kolory | Gdzie (gra: x, z) |
|---|---|---|---|
| `czaszka` (z zębami) | 3050 × 1 | 4 | środek (0, -135), y 25–86 |
| `oko` (błysk, Neon) | 8 × 2 | 1 | (±25, -133), y 62 |
| `rogi` | 724 × 1 | 2 | środek (0, -120), y 38–82 |
| `zuchwa` (z zębami) | 2279 × 1 | 3 | środek (0, -124), y 8–46 |
| `gniazdo` | 902 × 1 | 3 | (0, -108), wierzch y 18 (smok może tam siedzieć i startować) |
| `jajo` | 61 × 5 | 1 | w gnieździe |
| `kaskada` (lód i skarb) | 2104 × 1 | 4 | (0, -90…-108), y do 21 |
| `lodowiec` (bryły trzymające czaszkę, sople) | 416 × 1 | 1 | przy czaszce |
| `kreg` | 106 × 25 | 2 | oś x 0 co 10,75 (co drugi przy żebrze), potem szyja co ok. 9,4 (-28, -99) → (0, -146), y do 83 |
| `zebro` | 404 × 10 | 2 | pary przy z 47, 25.5, 4, -17.5, -39; stopy x ±85…±100 |
| `zebro_zlamane` | 236 × 2 | 1 | z -61 |
| `skarb_a` (skrzynia, korona, stos złota) | 668 × 4 | 4 | r 91, kąty 24.6, 155.4, 194.6, -28.6 |
| `skarb_b` (pusta królewska zbroja) | 564 × 3 | 4 | r 93, kąty 169, -4, 208.6 |
| `smialek_a` (szarża z szablą) | 420 × 1 | 3 | (59, -73) |
| `smialek_b` (mag z kosturem) | 396 × 1 | 3 | (-59, -73) |
| `smialek_zakon` (sekret W24) | 462 × 1 | 4 | (84, -28) |
| `sciana` (płaszczyzny lodu) | 88 × 8 | 2 | (±100, -50), (±109, -28), (±112, -7), na półce (±74, -94) |
| `kolce_a`, `kolce_b` | 138 × 8, 90 × 14 | 2, 1 | korona r 82–104, bez sektora południowego |
| `tafla` (posadzka) | 504 × 1 | 3 | r 74, grubość 0,08 |
| `krag` (roztopiona skała) | 26 × 4 | 1 | pod koszami, promień dokładnie 9 (= `WARM_RADIUS`), y 0,1 |
| `kosz` | 914 × 4 | 4 | (±32, -32), (±32, 28), promień 2,95, wysokość 9,0 z płomieniem |

(kąt: 0 = wschód, 90 = północ, liczony od środka walki)

| Razem | Siatki / kopie | Części po rozbiciu na materiały | Trójkąty |
|---|---|---|---|
| Unikalne (import) | 22 siatki | **55** | **14 560** |
| W scenie (z kopiami) | 99 obiektów | **203** (limit 300) | **29 932** (limit 45 000) |

Policzone z `v2.glb` i zgodne z `v2_stats.txt`. Największa siatka 3050. Żadna kopia nie jest lustrzana (MeshPart nie ma ujemnej skali).

## Kolory i materiały Roblox
Pełna lista z HEX i materiałem: słownik `PAL` w `build.py`. Najważniejsze: kość `#A9A08C` / `#5F5B54` Limestone, zęby i szron `#CFC6AE` SmoothPlastic,
wnętrze oczodołów `#0B0E13` Slate, rogi `#6E675C` Slate, lód `#3F6E8C` / `#7FB2CC` Ice, czysty lód `#4C86A6` Glass (Transparency ok. 0.8, CastShadow off),
ściany `#5F7485` Ice i szczeliny `#14202B` Slate, jajo `#3F93AE` Glass, złoto `#C99B3F` / `#7D5C26` Metal, stal `#8C99A4` Metal,
śmiałkowie `#D3DEE6` SmoothPlastic, posadzka `#212D38` / `#273441`, szczeliny posadzki `#435661`, krąg pod koszem `#2A2D31` Slate, żelazo `#2A2A2E` CorrodedMetal.
Posadzka ma być matowa: Ice w Roblox się błyszczy, więc `tafla` proponuję jako **Slate** (albo Ice z Reflectance 0 po próbie w Studio).
**Neon**: `ogien` #FF6A08, `ogien_j` #FF9A2A (kosze) i `oko` #4FE6FF. CastShadow off.

## Światła (dokładnie 10)
| Lampa | Gdzie (gra) | Kolor | Zasięg |
|---|---|---|---|
| 4 kosze, PointLight | (±32, 8.6, -32), (±32, 8.6, 28) | #FF9A4A | 14 (plama na posadzce do r 9, słaba) |
| zorza, SpotLight w dół z dziury | (0, 96, -110), kąt 34° | #C2F0EC | największy; Roblox ma limit 60, więc lampa niżej, przy y ok. 75 |
| paszcza, PointLight | (0, 32, -128) | #4FC8D8 | 30 |
| 2 oczodoły, PointLight | (±25.5, 62, -123) | #58E8E8 | 8, słabe |
| 2 wypełnienia, PointLight | (±40, 42, -68) | #B4D0E8 | 60 |

Otoczenie: chłodny `Ambient` w odcieniu #8FA6C4 na poziomie z renderu (`AMBIENT` w `build.py`), jasność do dobrania w Studio. Zostają efekty `snowBeam`,
`dustBeam` (nad gniazdem), `embers`, `steam`, `mist`, `drips`.

## Kolizja
- Bez kolizji: `tafla`, `krag`, `kreg`, `jajo`, `rogi`, `lodowiec`, `czaszka`, `oko`, `sciana` (za nią jest teren). Kolizję w kole walki mają tylko kosze (walec r 2.6, wys. 5, bez płomieni).
- `zebro`: dolna część jako prosta bryła (Hull osobnego słupa 6 × 6 × 20). `kaskada`, `zuchwa`: Box, żeby nie dało się wejść na półkę. Bryły lodu i kolce: Hull.
- Sprawdzone skryptem: poza koszami, kręgami i posadzką nic nie stoi bliżej niż r 80, a w promieniu 80 nic nie wisi niżej niż 45.

## Teren (propozycja do `CaveShapes.dungeon_frostpeak`)
Wymagane, bo dzisiejsza kopuła jest za niska na szkielet:
1. arena: `h` 56 → **66** (żebra i kręgosłup do połowy w lodzie sklepienia).
2. nowa absyda na czaszkę: `extra({ x = 0, z = -108, r = 63, h = 90, role = "arena", decor = "dragon", floor = "Ice" })`.
3. półka +12 zostaje (r 96, sektor 330→210), ma objąć też absydę. `skyhole` (0, -110) r 11 zostaje.
4. ściany: chłodna szarość zamiast błękitu (w renderach `#24323F` / `#5C7484`), za `sciana` teren cofnięty do r ≥ 113.
5. ciemniejsza podłoga nie jest konieczna: `tafla` przykrywa jasny lód w całym kole walki. `ring` ze szprychami można usunąć.
Kolce absydy i ściany trzymać w promieniu ≥ 105 między kątami -50 i 230, żeby bryły lodu nie utonęły w terenie.

## Co zastępuje w `CaveDress/DragonLair.luau`
- Zastępuje: `BrazierBowl_*` (misa, kości i mokry krąg), ognisko z `World/Layouts/dungeon_frostpeak` jako wygląd (pozycje bez zmian), `IceSpike_*`,
  `VictimBones`, `FrozenHoard_*`, `Predecessors_*` (`Grotto.window`), `DragonNest`.
- Zostaje: `VaultIcicles`, cząsteczki, błękitny brzeg kręgów w fazie 3 (rysuje go skrypt bossa na promieniu 9, tuż nad `krag`).
- Sekret W24 przeniesiony: rycerz zakonu z płatkiem i cierniem na tarczy oraz złamaną włócznią to `smialek_zakon` na wschodzie.

## Odtworzenie
`python3 build.py --ver v2` (rendery PNG → JPG), potem `python3 montage.py v2`. Podgląd: `--res 50 --samples 14 --cam x,y,z,tx,ty,tz,ogniskowa`,
sama rzeźba: `--clay --only skull`. Kolekcja `TLO` (jaskinia, śnieg, słup światła, sylwetki) nie jest eksportowana.
