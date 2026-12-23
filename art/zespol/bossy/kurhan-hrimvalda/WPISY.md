# Wpisy do plików wspólnych: bossy.kurhan-hrimvalda v1

Nic w `src/` nie zmieniałem. Niżej to, co trzeba zrobić przy wstawianiu do gry. Opis miejsca i zasięgi walki: `BRIEF.md`.

## Model
- `v1.glb`: Y w górę, 1 j. = 1 stud, **31 446 trójkątów** z kopiami (unikalnych 11 744), **268 części**, **19 siatek**, największa 1 700. Bez tekstur.
  Obrys x −187…140, y −183…209 (Blender), wys. 190. Powtarzane rzeczy to jedna siatka z wieloma kopiami (`v1_stats.txt`), wgrać raz.
- Nazwa: `world_hrimvald_barrow_01`, `role = "landmark"`. Nie ma w nim gruntu, bossa ani graczy z renderów.
- Budowa: `lune run teren.luau > teren.csv; python3 build.py; python3 montage.py v1`.

## Rozmieszczenie
- **`at = { x = 498, z = 346 }`, `rot = 108`**, podłoga `ground.y = 32`. Przesunięcie o (8, −14) od dzisiejszego środka, bo przy (490, 360)
  trony od południa stałyby na drodze znad jeziora. Gra x = 498 + 0,309 bx + 0,951 by, z = 346 + 0,951 bx − 0,309 by.
- `Data/WorldBoss.spots[1]`: x 498, z 346 (r 70 i free zostają). Od środka do osi drogi 149 st., do narożnika patrolowej 139. Sprawdzić miejsca
  zależne od starego punktu: `Data/Ambience` (chór), karta mapy, wiki, testy `worldboss.spec` i `frostpeak.spec` (S149b).
- **Główne wejście** patrzy w osi drogi znad jeziora (kierunek gry (−0,951, 0,309)), szer. w świetle 33 st. między hołdownikami; dwa boczne pod ±83° od kurhanu
  (północne od Świątyni, południowe do narożnika drogi patrolowej), szer. 16 st. między misami.
- `antechamber` (d 20, r 16) jest dziś liczony wzdłuż −Z. Trzeba dodać kierunek: środek (412, 374), czyli 90 st. od środka w stronę głównego wejścia;
  zmienić też `WorldBoss.pvpSafe` i test.
- `WorldBossArena.build` przestaje stawiać klocki (kamienie, ściany, łuk, sztandary, płyty). `clear`: kręgi (Blender x, y, r) (0, 0, 150), (0, −145, 60),
  (0, 150, 85).

| Tron | Kąt od kurhanu | Skala | Gra (x, z) |
|---|---|---|---|
| tron_a | 57° / 109° / −147° | 1,12 / 1,0 / 0,93 | (583, 415), (496, 455), (393, 318) |
| tron_b | −57° / 147° | 1,14 / 0,93 | (526, 241), (429, 431) |
| tron_zlamany | −109° | 1,04 | (432, 259), szczyt leży za nim na śniegu |

## Teren (`teren_v1.csv`: siatka 5 st., Blender x −160…160, y −200…230, wysokości nad y 32)
- **Arena**: płasko w r 80 na −0,4 (posadzka modelu ma spód −0,15 i wierzch 0,08; teren musi zostać pod nią).
- Równo na 32 w r 112, dalej przejście do dzisiejszego gruntu w r 142; aleja (0, −145) r 56, przejście do 84 (ścina koniec Grani Południowej).
- **Wał** 5–15 st. za tronami (r 108–152), przecięty przy trzech wejściach i przy drogach.
- **Kurhan**: wzgórze ok. 54 st. za frontem, środek (0, 142), półosie ok. 78 × 68. W komorze (|x| < 31, y 96–137) terenu nie ma: teren zaczyna się za nią,
  a reszta komory to model. Komora ma 40 st. głębokości i jest otwarta, można do niej wejść.
- Najprościej jako `relief`; materiał Snow, na stokach Rock (reguły mapy). Pod posadzką Glacier albo Slate, żeby szczeliny nie bieliły się.

## Kolizje
- Pudełka albo wypukłe bryły: trony (podnóżek, siedzisko z podłokietnikami, oparcie), `fronton`, `tron_krola`, `oparcie`, `strazniczy`, `wieko_l`, `wieko_p`, `misa` (walec r 5),
  `holdownik_*` (jedno pudełko 8 × 9 × 10 × skala), `glazy`, `kry` (po jednym stożku lub pudełku).
- `komora`: ściany osobno, wejście musi zostać otwarte. `zator`: tylko odłamki na ziemi bez kolizji, zęby w łuku też bez.
- Bez kolizji: `korona`, `posadzka`, `pekniecia`, śnieg, sople, płomienie. Dwie szpary przy tronach obok głównego wejścia (±128°) zatykają `kry`: dać tam jedną
  pełną ścianę 6 × 12 na każdą, żeby nikt się nie zaklinował.
- Zmierzone na siatkach: w r 78 nic ponad 0,11; żadna bryła nie leży bliżej niż 9 st. od osi dróg.

## Kolory i materiały
`kam` #66728A, `kam_c` #434D62, `kam_j` #8290A8, `wneka` #10151F (Slate); `lod` #8CC4DE, `lod_c` #3E83AD (Ice); `snieg` #DCE5F0 (Snow); `zbroja` #5D7088 (Metal), `zbroja_c` #36435C (Slate);
`zloto` #D9A441, `zloto_c` #8A6428 (Metal); `plyta` #303A49, `plyta_b` #3B4758, `fuga` #1B222D (Slate); `zelazo` #1E1E22 (CorrodedMetal);
Neon: `blask` #5CCBFF (znaki tronu króla i kryształy w komorze), `ogien` #FF7A18, `ogien_j` #FFC25C. Złoto i ogień to jedyne ciepłe barwy.
Posadzka jest ciemna i matowa, `pekniecia` to zwykły lód bez świecenia: kręgi ciosów są na niej najjaśniejsze.

## Lampy (10, PointLight)
| Blender (x, y, z) | Gra (x, y, z) | Kolor | Zasięg | Jasność |
|---|---|---|---|---|
| (±30, −87, 17) misy głównego wejścia | (406, 49, 344), (425, 49, 401) | #FFA04A | 48 | 2,4 |
| (−115, 28, 15), (−119, 1, 15) wejście północne | (489, 47, 228), (462, 47, 233) | #FFA04A | 40 | 2,2 |
| (119, 1, 15), (115, 28, 15) wejście południowe | (536, 47, 459), (560, 47, 447) | #FFA04A | 40 | 2,2 |
| (0, 124, 22) w komorze | (616, 54, 308) | #58C8FF | 60 | 3,0 |
| (0, 90, 24) przed bramą | (584, 56, 318) | #58C8FF | 55 | 1,2 |
| (0, 102, 122) na siedzisku króla | (595, 154, 314) | #7FD6FF | 60 | 2,0 |
| (0, 78, 78) lico tronu króla | (572, 110, 322) | #8FC8FF | 60 | 1,2 |

Pierwsze do wycięcia na słabym sprzęcie: (0, 78, 78), potem (0, 90, 24). `fx`: `fire` na misach, drobny śnieg i zimna mgła z komory.
Pomysły dla walki (osobna decyzja): `blask` rozjaśnia się, gdy boss się budzi; po jego śmierci gaśnie do następnego przebudzenia.

## docs (PROGRESS / SESJE)
- 2026-12-23 bossy: Kurhan Hrimvalda v1 (31 446 trójkątów, 19 siatek, 268 części, krąg siedmiu pustych tronów, 190 st.), jeszcze nie w grze.
