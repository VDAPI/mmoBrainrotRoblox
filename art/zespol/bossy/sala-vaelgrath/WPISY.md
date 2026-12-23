# Wpisy: bossy.sala-vaelgrath v3 (Leże Vaelgratha, finał gry)

Nic w `src/` nie zmieniałem. Niżej to, co trzeba zrobić przy wstawianiu do gry.

## Co zmienia v3 (uwagi krytyka do v2)
1. **Rogi** wyrastają zza łuku brwiowego (nasada x ±44, z -145, y 80 w grze), mają kostny kołnierz i idą na boki, do przodu i ostrzem w górę.
2. **Szyja**: pętla mieści się pod ostatnim żebrem i nad brwią, kręgi stałej wielkości (nie maleją), ostatni wchodzi w potylicę (dodana kość).
3. **Kosze** bursztyn `#FFB870`, miękkie źródło; krąg `mokra` chłodny `#22303E`, prawie w tonie posadzki.
4. **Czaszka**: brwi od wewnątrz niżej o ok. 5 i wysunięte, oczodoły w pionie -26 %, pysk +17 %, błysk oka to szpara 6,6 × 0,8, szersza żuchwa, kły
   osadzone w dziąśle, dwie pary sopli przy oczach usunięte.
5. Śmiałkowie `#A9B2B8` i stal `zbroja` `#526476`; kolce osobne sloty -25 % nasycenia; rycerz zakonu przesunięty do kadru wejścia (zamiana miejsc ze
   `skarb_a`); `pekniecie` `#34454F`.

**Teren się zmienił** (niżej): absyda szersza i z płaskim stropem, inaczej ściana przecina rogi.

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
| `czaszka` (z zębami) | 3044 × 1 | 4 | środek (0, -133), y 25–85 |
| `oko` (błysk, Neon) | 8 × 2 | 1 | (±25, -131), y 61,5 |
| `rogi` (z kołnierzami) | 860 × 1 | 3 | środek (0, -120), y 43–89 |
| `zuchwa` (z zębami) | 2279 × 1 | 3 | środek (0, -124), y 8–46 |
| `gniazdo` | 902 × 1 | 3 | (0, -108), wierzch y 18 (smok może tam siedzieć i startować) |
| `jajo` | 61 × 5 | 1 | w gnieździe |
| `kaskada` (lód i skarb) | 2104 × 1 | 4 | (0, -90…-108), y do 21 |
| `lodowiec` (bryły trzymające czaszkę, sople) | 416 × 1 | 1 | przy czaszce |
| `kreg` | 106 × 24 | 2 | oś x 0 co 10,75 (co drugi przy żebrze), potem szyja co ok. 9,4 do (0, -152), y do 84 |
| `zebro` | 404 × 10 | 2 | pary przy z 47, 25.5, 4, -17.5, -39; stopy x ±85…±100 |
| `zebro_zlamane` | 236 × 2 | 1 | z -61 |
| `skarb_a` (skrzynia, korona, stos złota) | 668 × 4 | 4 | r 91, kąty 11.5, 155.4, 194.6, -28.6 |
| `skarb_b` (pusta królewska zbroja) | 564 × 3 | 4 | r 93, kąty 169, -4, 208.6 |
| `smialek_a` (szarża z szablą) | 444 × 1 | 4 | (59, -73) |
| `smialek_b` (mag z kosturem) | 396 × 1 | 4 | (-59, -73) |
| `smialek_zakon` (sekret W24) | 486 × 1 | 5 | (78, -47) |
| `sciana` (płaszczyzny lodu) | 88 × 8 | 2 | (±100, -50), (±109, -28), (±112, -7), na półce (±74, -94) |
| `kolce_a`, `kolce_b` | 138 × 8, 90 × 14 | 2, 1 | korona r 82–104, bez sektora południowego |
| `tafla` (posadzka) | 504 × 1 | 3 | r 74, grubość 0,08 |
| `krag` (roztopiona skała) | 26 × 4 | 1 | pod koszami, promień dokładnie 9 (= `WARM_RADIUS`), y 0,1 |
| `kosz` | 914 × 4 | 4 | (±32, -32), (±32, 28), promień 2,95, wysokość 9,0 z płomieniem |

(kąt: 0 = wschód, 90 = północ, liczony od środka walki)

| Razem | Siatki / kopie | Części po rozbiciu na materiały | Trójkąty |
|---|---|---|---|
| Unikalne (import) | 22 siatki | **59** | **14 674** |
| W scenie (z kopiami) | 98 obiektów | **205** (limit 300) | **29 940** (limit 45 000) |

Policzone z `v3.glb` i zgodne z `v3_stats.txt`. Największa siatka 3044. Żadna kopia nie jest lustrzana (MeshPart nie ma ujemnej skali).

## Kolory i materiały Roblox
Pełna lista z HEX i materiałem: słownik `PAL` w `build.py`. Najważniejsze: kość `#A9A08C` / `#5F5B54` Limestone, zęby i szron `#CFC6AE` SmoothPlastic,
wnętrze oczodołów `#0B0E13` Slate, rogi `#6E675C` Slate, lód `#3F6E8C` / `#7FB2CC` Ice, czysty lód `#4C86A6` Glass (Transparency ok. 0.8, CastShadow off),
ściany `#5F7485` Ice i szczeliny `#14202B` Slate, jajo `#3F93AE` Glass, złoto `#C99B3F` / `#7D5C26` Metal, stal `#8C99A4` Metal,
śmiałkowie `#A9B2B8` SmoothPlastic i zbroja `#526476` Metal, kolce `#52758C` / `#92B6CC` Ice, posadzka `#212D38` / `#273441`, szczeliny posadzki `#34454F`, krąg pod koszem `#22303E` Slate, żelazo `#2A2A2E` CorrodedMetal.
Posadzka ma być matowa: Ice w Roblox się błyszczy, więc `tafla` proponuję jako **Slate** (albo Ice z Reflectance 0 po próbie w Studio).
**Neon**: `ogien` #FF6A08, `ogien_j` #FF9A2A (kosze) i `oko` #4FE6FF. CastShadow off.

## Światła (dokładnie 10)
| Lampa | Gdzie (gra) | Kolor | Zasięg |
|---|---|---|---|
| 4 kosze, PointLight | (±32, 8.6, -32), (±32, 8.6, 28) | #FFB870 | 14 (plama na posadzce do r 9, słaba, bez ostrej krawędzi) |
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
2. nowa absyda na czaszkę: `extra({ x = 0, z = -104, r = 70, h = 92, flat = true, role = "arena", decor = "dragon", floor = "Ice" })`. `flat`, bo kopuła opada przy ścianach
   i chowa rogi oraz szyję.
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
`python3 build.py --ver v3` (rendery PNG → JPG), potem `python3 montage.py v3`. Podgląd: `--res 50 --samples 14 --cam x,y,z,tx,ty,tz,ogniskowa`,
sama rzeźba: `--clay --only skull`. Kolekcja `TLO` (jaskinia, śnieg, słup światła, sylwetki) nie jest eksportowana.

## W grze (bossy-R06)
`python3 eksport.py` robi z `v3.glb` pliki dla `tools/kit/boss_halls.py`: `v3a.glb` (każdy obiekt raz) i `v3a_ustawienie.json`. Różnice od
propozycji wyżej: pochylone kręgi szyi to jeden obiekt `szyja`; słup zorzy `zorza` z tła jest w modelu; absyda (0, -100) r 74 h 92 ze stromą
ścianą; kolizja kosza 2,5 wys.; `VaultIcicles` zastąpione. W grze: 24 obiekty, 178 części, 29 964 trójkąty, 10 lamp.
