# Wpisy do plików wspólnych: bossy.kurhan-hrimvalda v2

Nic w `src/` nie zmieniałem. Niżej to, co trzeba zrobić przy wstawianiu do gry. Opis miejsca i zasięgi walki: `BRIEF.md`.

## Model
- `v2.glb`: Y w górę, 1 j. = 1 stud, **26 258 trójkątów** z kopiami (unikalnych 12 008), **209 części**, **19 siatek**, największa 1 738. Bez tekstur.
  Obrys x −187…141, y −186…209 (Blender), wys. 190. Powtarzane rzeczy to jedna siatka z wieloma kopiami (`v2_stats.txt`), wgrać raz.
- Nazwa: `world_hrimvald_barrow_01`, `role = "landmark"`. Nie ma w nim gruntu, bossa ani graczy z renderów.
- Budowa: `lune run teren.luau > teren.csv; python3 build.py; python3 montage.py v2`.

## Rozmieszczenie
- **`at = { x = 498, z = 346 }`, `rot = 108`**, podłoga `ground.y = 32`. Przesunięcie o (8, −14) od dzisiejszego środka, bo przy (490, 360)
  trony od południa stałyby na drodze znad jeziora. Gra x = 498 + 0,309 bx + 0,951 by, z = 346 + 0,951 bx − 0,309 by.
- `Data/WorldBoss.spots[1]`: x 498, z 346 (r 70 i free zostają). Od środka do osi drogi 149 st., do narożnika patrolowej 139. Sprawdzić miejsca
  zależne od starego punktu: `Data/Ambience` (chór), karta mapy, wiki, testy `worldboss.spec` i `frostpeak.spec` (S149b).
- **Główne wejście** patrzy w osi drogi znad jeziora (kierunek gry (−0,951, 0,309)), szer. w świetle 33 st. między hołdownikami; dwa boczne pod ±83° od kurhanu
  (północne od Świątyni, południowe do narożnika drogi patrolowej), szer. 27 st. w świetle między misami.
- `antechamber` (d 20, r 16) jest dziś liczony wzdłuż −Z. Trzeba dodać kierunek: środek (412, 374), czyli 90 st. od środka w stronę głównego wejścia;
  zmienić też `WorldBoss.pvpSafe` i test.
- `WorldBossArena.build` przestaje stawiać klocki (kamienie, ściany, łuk, sztandary, płyty). `clear`: kręgi (Blender x, y, r) (0, 0, 150), (0, −145, 60),
  (0, 150, 85).

| Tron | Kąt od kurhanu | Skala | Gra (x, z) |
|---|---|---|---|
| tron_a (najwyższe zęby 110 i 129 st.) | 147° / −147° / 109° | 0,88 / 0,88 / 1,03 | (429, 431), (393, 318), (496, 455) |
| tron_b (148 st.) | 53,5° / −53,5° | 1,18 | (590, 411), (534, 239) |
| tron_zlamany | −109° | 1,04 | (432, 259), szczyt leży za nim na śniegu |

Widoczność z drogi znad jeziora (policzona na terenie gry): przy 400–550 st. północną część korony (trony −53,5° i −109°) zasłania Grań Południowa,
cała korona otwiera się od ok. 330 st. (droga x ≈ 176). Bez zmiany grani tak zostaje.

## Teren (`teren_v2.csv`: siatka 5 st., Blender x −160…160, y −200…230, wysokości nad y 32)
- **Arena**: płasko w r 80 na −0,4 (posadzka modelu ma spód −0,15 i wierzch 0,08; teren musi zostać pod nią).
- Równo na 32 w r 112, dalej przejście do dzisiejszego gruntu w r 142; aleja (0, −145) r 56, przejście do 84 (ścina koniec Grani Południowej).
- **Wał** 5–15 st. za tronami (r 108–152), przecięty przy trzech wejściach i przy drogach.
- **Kurhan**: wzgórze ok. 54 st. za frontem, środek (0, 142), półosie ok. 78 × 68. W komorze (|x| < 31, y 96–137) terenu nie ma: teren zaczyna się za nią,
  a reszta komory to model. Komora ma 40 st. głębokości i jest niedostępna: lico bramy zamyka zator z lodu (y 97–107).
- Najprościej jako `relief`; materiał Snow, na stokach Rock (reguły mapy). Pod posadzką Glacier albo Slate, żeby szczeliny nie bieliły się.

## Kolizje
- Pudełka albo wypukłe bryły: trony (podnóżek, siedzisko z podłokietnikami, oparcie), `fronton`, `tron_krola`, `oparcie`, `strazniczy`, `wieko_l`, `wieko_p`, `misa` (walec r 5),
  `holdownik_*` (jedno pudełko 8 × 9 × 10 × skala), `glazy`, `kry` (po jednym stożku lub pudełku).
- Brama: jedna niewidzialna ściana 50 × 4 × 60 w (0, 100, 30), żeby nikt nie przeskoczył zatoru (13–20 st., w szczelinach ok. 10). `komora` i `zator` wtedy bez kolizji.
- Bez kolizji: `korona`, `posadzka`, `pekniecia`, śnieg, sople, płomienie. Dwie szpary przy tronach obok głównego wejścia (±128°) zatykają `kry`: dać tam jedną
  pełną ścianę 6 × 12 na każdą, żeby nikt się nie zaklinował.
- Zmierzone na siatkach: w r 78 nic ponad 0,11; żadna bryła nie leży bliżej niż 10 st. od osi dróg.

## Kolory i materiały
`kam` #66728A, `kam_c` #434D62, `kam_j` #8290A8, `wneka` #10151F (Slate); `lod` #8CC4DE, `lod_c` #3E83AD (Ice); `snieg` #DCE5F0 (Snow); `zbroja` #72869F (Metal), `zbroja_c` #50617F (Slate);
`zloto` #D9A441, `zloto_c` #8A6428 (Metal); `plyta` #303A49, `plyta_b` #3B4758, `fuga` #1B222D (Slate); `zelazo` #1E1E22 (CorrodedMetal);
Neon: `blask` #5CCBFF (tylko kryształy w komorze i kamień na szczycie tronu króla), `ogien` #FF7A18, `ogien_j` #FFC25C. Znaki tronu króla to matowy kamień `kam_c` w ciemnej wnęce `wneka`: na nich widać głowę i koronę bossa. Złoto i ogień to jedyne ciepłe barwy.
Posadzka jest ciemna i matowa, `pekniecia` to zwykły lód bez świecenia: kręgi ciosów są na niej najjaśniejsze.

## Lampy (9, PointLight)
| Blender (x, y, z) | Gra (x, y, z) | Kolor | Zasięg | Jasność |
|---|---|---|---|---|
| (±30, −87, 17) misy głównego wejścia | (406, 49, 344), (425, 49, 401) | #FFA04A | 48 | 2,4 |
| (−119, 34, 15), (−123, −4, 15) wejście północne | (493, 47, 223), (456, 47, 230) | #FFA04A | 40 | 2,2 |
| (123, −4, 15), (119, 34, 15) wejście południowe | (532, 47, 465), (567, 47, 449) | #FFA04A | 40 | 2,2 |
| (0, 124, 22) w komorze | (616, 54, 308) | #58C8FF | 60 | 3,0 |
| (0, 90, 24) przed bramą | (584, 56, 318) | #58C8FF | 55 | 1,2 |
| (0, 118, 150) kamień na szczycie | (610, 182, 310) | #7FD6FF | 40 | 1,2 |

Pierwsze do wycięcia na słabym sprzęcie: (0, 118, 150), potem (0, 90, 24). `fx`: `fire` na misach, drobny śnieg i zimna mgła z komory.
Pomysły dla walki (osobna decyzja): `blask` rozjaśnia się, gdy boss się budzi; po jego śmierci gaśnie do następnego przebudzenia.

## docs (PROGRESS / SESJE)
- 2026-12-23 bossy: Kurhan Hrimvalda v2 (26 258 trójkątów, 19 siatek, 209 części, krąg siedmiu pustych tronów, 190 st.), jeszcze nie w grze.
