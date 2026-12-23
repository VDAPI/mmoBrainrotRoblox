# Wpisy: bossy.sala-vaelgrath v1 (Leże Vaelgratha, finał gry)

Nic w `src/` nie zmieniałem. Niżej to, co trzeba zrobić przy wstawianiu do gry.

## Co to jest
Walka toczy się **wewnątrz szkieletu pradawnego smoka**, wielokrotnie większego od Vaelgratha, wmarzniętego w lodowiec.
Kręgosłup biegnie grzbietem sklepienia z południa na północ, żebra schodzą po wschodniej i zachodniej ścianie jak łuki
katedry (ostatnia para urwana), szyja skręca na zachód, omija dziurę w kopule i kończy się kolosalną czaszką na północy.
W rozwartej szczęce leży gniazdo Vaelgratha: kruszony lód, stare kości, złoto i 5 lodowych jaj, w słupie zorzy z dziury.
Pod szczęką zamarznięta kaskada ze skarbem u stóp. Między żebrami bryły przezroczystego lodu: skarb, zbroje królów,
ciemne sylwetki dawnych śmiałków. Cztery kosze trzymane przez trzy smocze szpony są jedynym ciepłym światłem.

## Układ
Początek modelu = środek walki = gra (0, 0, -10). Blender (x, y, z) → gra (x, z, −y − 10), obrót o osi pionowej bez zmian znaku.
GLB jest już w układzie Y w górę: wystarczy postawić całość w (0, 0, -10). Obiekty `_01`, `_02`… to ta sama siatka
wstawiona wiele razy; pozycje, obroty i skale są w GLB i w `INST` w `build.py`.

| Obiekt | Trójkąty × sztuk | Gdzie (gra: x, z) |
|---|---|---|
| `czaszka` (z zębami) | 4108 × 1 | x ±55, z -108…-162, y 25–86 |
| `rogi` | 724 × 1 | x ±66, z -90…-150, y 38–82 |
| `zuchwa` (z zębami) | 2278 × 1 | x ±51, z -92…-156, y 8–47 |
| `gniazdo` | 881 × 1 | (0, -108), wierzch y 18 (smok może tam siedzieć i startować) |
| `jajo` | 61 × 5 | w gnieździe |
| `kaskada` (lód i skarb) | 2083 × 1 | (0, -90…-108), y 0–21 |
| `lodowiec` (bryły trzymające czaszkę, sople) | 530 × 1 | przy czaszce |
| `kreg` | 106 × 15 | oś x 0, z 63…-40, potem łuk do (-69, -84); y 38–68 |
| `zebro` | 404 × 10 | pary przy z 47, 25.5, 4, -17.5, -39; stopy x ±85…±100 |
| `zebro_zlamane` | 236 × 2 | z -61 |
| `skarb_a` (skrzynia, korona, stos złota) | 647 × 4 | r 91, kąty 24.6, 155.4, 194.6, -28.6 |
| `skarb_b` (pusta królewska zbroja) | 543 × 3 | r 87–94, kąty 41, 139, 208.6 |
| `smialek_a`, `smialek_b` | 552 × 2, 544 × 2 | r 95, kąty -2, 169 i 182, -14.8 |
| `smialek_zakon` (sekret W24) | 436 × 1 | r 95, kąt 11 (wschód, ok. (93, -28)) |
| `kolce_a`, `kolce_b` | 138 × 8, 90 × 16 | korona r 82–104, bez sektora południowego |
| `tafla` (posadzka) | 503 × 1 | r 74, grubość 0,08 |
| `krag` (roztopiona skała) | 26 × 4 | pod koszami, promień dokładnie 9 (= `WARM_RADIUS`), y 0,1 |
| `kosz` | 914 × 4 | (±32, -32), (±32, 28), promień 2,95, wysokość 9,0 z płomieniem |

(kąt: 0 = wschód, 90 = północ, liczony od środka walki)

**Razem 20 siatek, 30 852 trójkątów po wstawieniu** (15 888 w imporcie), największa siatka 4108. Dokładne liczby: `v1_stats.txt`.
Siatki mają po 1–8 slotów kolorów (razem ok. 85). Jeśli import dzieli siatkę na kolory, to tyle będzie części MeshPart.

## Kolory i materiały Roblox
(Jajo `#3F93AE`.) Pełna lista z HEX i materiałem: słownik `PAL` w `build.py`. Najważniejsze: kość `#A9A08C` / `#5F5B54` Limestone, zęby `#CFC6AE`
SmoothPlastic, wnęki czaszki `#20252D` Slate, szron `#B4C9D8` Snow, rogi `#6E675C` Slate, lód `#3F6E8C` / `#7FB2CC` Ice,
czysty lód `#4C86A6` Glass (Transparency ok. 0.8, CastShadow off), złoto `#C99B3F` / `#7D5C26` Metal, sylwetki `#141C26` SmoothPlastic,
posadzka `#0D1A26` / `#11222F` / `#0A141E` Ice, pęknięcia `#47697E` Ice, żelazo `#1E1E22` CorrodedMetal.
**Neon tylko w koszach**: `ogien` #FF7410, `ogien_j` #FFA63C, `zar` #FF5A18. Jajo to Glass z lekkim blaskiem, nie Neon.

## Światła (10 PointLight / SpotLight)
4 kosze (gra (±32, 8.6, -32) i (±32, 8.6, 28), #FF9A4A, zasięg ok. 40); zorza SpotLight z dziury (0, 90, -110) w dół, #C2F0EC, najmocniejsza;
wnętrze paszczy (0, 32, -128) #4FC8D8; oczodoły (±27, 62, -144) #58E8E8, zasięg 16; skarb NE i NW (±62, 17, -37) #BFE4F4, zasięg 30.
Zimne wypełnienie w renderach to zadanie Ambient i Atmosphere, nie kolejnych świateł. Zostają efekty `snowBeam`, `dustBeam` (nad gniazdem), `embers`, `steam`, `mist`, `drips`.

## Kolizja
- Bez kolizji: `tafla`, `krag`, `kreg`, `jajo`, `rogi`, `lodowiec`, `czaszka`. Kolizję w kole walki mają tylko kosze (walec r 2.6, wys. 5, bez płomieni).
- `zebro`: dolna część jako prosta bryła (Hull osobnego słupa 6 × 6 × 20). `kaskada`, `zuchwa`: Box, żeby nie dało się wejść na półkę. Bryły lodu i kolce: Hull.
- Sprawdzone skryptem: poza koszami, kręgami i posadzką nic nie stoi bliżej niż r 80, a w promieniu 80 nic nie wisi niżej niż 45.

## Teren (propozycja do `CaveShapes.dungeon_frostpeak`)
Wymagane, bo dzisiejsza kopuła jest za niska na szkielet:
1. arena: `h` 56 → **66** (żebra i kręgosłup do połowy w lodzie sklepienia).
2. nowa absyda na czaszkę: `extra({ x = 0, z = -108, r = 63, h = 90, role = "arena", decor = "dragon", floor = "Ice" })`.
3. półka +12 zostaje (r 96, sektor 330→210), ma objąć też absydę. `skyhole` (0, -110) r 11 zostaje.
4. ciemniejsza podłoga nie jest konieczna: `tafla` przykrywa jasny lód w całym kole walki. `ring` ze szprychami można usunąć.
Kolce absydy i ściany trzymać w promieniu ≥ 105 między kątami -50 i 230, żeby bryły lodu nie utonęły w terenie.

## Co zastępuje w `CaveDress/DragonLair.luau`
- Zastępuje: `BrazierBowl_*` (misa, kości i mokry krąg), ognisko z `World/Layouts/dungeon_frostpeak` jako wygląd (pozycje bez zmian), `IceSpike_*`,
  `VictimBones`, `FrozenHoard_*`, `Predecessors_*` (`Grotto.window`), `DragonNest`.
- Zostaje: `VaultIcicles`, cząsteczki, błękitny brzeg kręgów w fazie 3 (rysuje go skrypt bossa na promieniu 9, tuż nad `krag`).
- Sekret W24 przeniesiony: rycerz zakonu z płatkiem i cierniem na tarczy oraz złamaną włócznią to `smialek_zakon` na wschodzie.

## Odtworzenie
`python3 build.py --ver v1` (rendery PNG → JPG), potem `python3 montage.py v1`. Podgląd: `--res 50 --samples 14 --cam x,y,z,tx,ty,tz,ogniskowa`,
sama rzeźba: `--clay --only skull`. Kolekcja `TLO` (jaskinia, śnieg, słup światła, sylwetki) nie jest eksportowana.
