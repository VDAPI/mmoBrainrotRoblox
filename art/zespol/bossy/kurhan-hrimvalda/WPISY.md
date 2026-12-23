# Wpisy do plików wspólnych: bossy.kurhan-hrimvalda v3

Nic w `src/` nie zmieniałem. Niżej to, co trzeba zrobić przy wstawianiu do gry. Opis miejsca i zasięgi walki: `BRIEF.md`.

## Model
- `v3.glb`: Y w górę, 1 j. = 1 stud, **38 627 trójkątów** z kopiami (unikalnych 15 665), **220 części**, **19 siatek**, największa 2 662. Bez tekstur.
  Obrys x −183…139, y −186…209 (Blender), wys. 216. Powtarzane rzeczy to jedna siatka z wieloma kopiami (`v3_stats.txt`), wgrać raz.
- Nazwa: `world_hrimvald_barrow_01`, `role = "landmark"`. Nie ma w nim gruntu, bossa ani graczy z renderów.
- Budowa: `lune run teren.luau > teren.csv; python3 build.py; python3 montage.py v3`.

## Rozmieszczenie
- **`at = { x = 498, z = 346 }`, `rot = 108`**, podłoga `ground.y = 32`. Przesunięcie o (8, −14) od dzisiejszego środka, bo przy (490, 360)
  trony od południa stałyby na drodze znad jeziora. Gra x = 498 + 0,309 bx + 0,951 by, z = 346 + 0,951 bx − 0,309 by.
- `Data/WorldBoss.spots[1]`: x 498, z 346 (r 70 i free zostają). Od środka do osi drogi 149 st., do narożnika patrolowej 139. Sprawdzić miejsca
  zależne od starego punktu: `Data/Ambience` (chór), karta mapy, wiki, testy `worldboss.spec` i `frostpeak.spec` (S149b).
- **Główne wejście** patrzy w osi drogi znad jeziora (kierunek gry (−0,951, 0,309)), szer. w świetle 40 st. między hołdownikami; dwa boczne pod ±83° od kurhanu
  (północne od Świątyni, południowe do narożnika drogi patrolowej), szer. 25 st. w świetle między misami, za nimi po jednym klęczącym hołdowniku.
- `antechamber` (d 20, r 16) jest dziś liczony wzdłuż −Z. Trzeba dodać kierunek: środek (412, 374), czyli 90 st. od środka w stronę głównego wejścia;
  zmienić też `WorldBoss.pvpSafe` i test.
- `WorldBossArena.build` przestaje stawiać klocki (kamienie, ściany, łuk, sztandary, płyty). `clear`: kręgi (Blender x, y, r) (0, 0, 150), (0, −145, 60),
  (0, 150, 85).

| Tron | Kąt od kurhanu | Skala | Szczyt | Gra (x, z) |
|---|---|---|---|---|
| tron_a przy głównym wejściu | 144° / −144° | 0,74 | 93 | (434, 434), (394, 312) |
| tron_a | 109° | 0,96 | 120 | (496, 455) |
| tron_b | 54° / −54° | 1,08 | 136 | (586, 410), (532, 242) |
| tron_zlamany | −109° | 1,0 | – | (432, 259), szczyt leży za nim na śniegu |
| tron króla (`tron_krola` + `oparcie`) | 0° | 1 | 216 | (608, 310) |

Widoczność: po ścięciu Grani (niżej) z 460 st. drogi znad jeziora widać całą koronę, bez zasłonięcia. Bez ścięcia grań zakrywa jej lewą połowę.

## Teren (`teren_v3.csv`: siatka 5 st., Blender x −240…160, y −460…230, wysokości nad y 32)
- **Arena**: płasko w r 80 na −0,4 (posadzka modelu ma spód −0,15 i wierzch 0,08; teren musi zostać pod nią).
- Równo na 32 w r 112, dalej przejście do dzisiejszego gruntu w r 142; aleja (0, −145) r 56, przejście do 84.
- **Koniec Grani Południowej do ścięcia.** Linia widoku: Blender (−50, −460) → (−136, 60), czyli gra (45, 441) → (513, 198). Na prawo od niej i 12 st. na
  lewo grunt najwyżej ok. 1–2 st. nad 32, dalej stok 1,9 (przy arenie, y > −165, tylko 0,2: to usuwa łatę skały przy tronie −144°).
  W danych (`Data/Terrain/frostpeak` → `ridges`, Grań Południowa): z punktów po {210, 312, 84, 86} wypadają {266, 322, 116, 96}, {322, 318, 76, 92},
  {372, 288, 34, 60} i {404, 268, 10, 46}, a szczyt 116 przesuwa się o 76 st. na zachód po tej samej linii: ok. {190, 316, 116, 96}, potem zejście do 10 przed x 250.
  **Uwaga:** ten szczyt dodano 2026-12-23 jako tło Twierdzy Lodowych Olbrzymów (262, 150). Po zmianie stoi za jej zachodnim skrzydłem, a nie w osi;
  widok Twierdzy z przełęczy trzeba obejrzeć przed wdrożeniem. Dokładny kształt: `teren_v3.csv`, funkcje `sight` i `terrain` w `build.py`.
- **Wał** 5–15 st. za tronami (r 108–152), przecięty przy trzech wejściach i przy drogach.
- **Kurhan**: wzgórze ok. 54 st. za frontem, środek (0, 142), półosie ok. 78 × 68. W komorze (|x| < 44, y 96–137) terenu nie ma: teren zaczyna się za nią,
  a reszta komory to model. Komora ma 40 st. głębokości i jest niedostępna: lico bramy zamyka zator z lodu (y 97–107).
- Najprościej jako `relief`; materiał Snow, na stokach Rock (reguły mapy). Pod posadzką Glacier albo Slate, żeby szczeliny nie bieliły się.

## Kolizje
- Pudełka albo wypukłe bryły: trony (podnóżek, siedzisko z podłokietnikami, oparcie), `fronton`, `tron_krola`, `oparcie`, `strazniczy`, `wieko_l`, `wieko_p`, `misa` (walec r 5),
  `holdownik_*` (jedno pudełko 8 × 9 × 10 × skala), `glazy`, `kry` (po jednym stożku lub pudełku).
- Brama: jedna niewidzialna ściana 78 × 4 × 66 w (0, 100, 30), żeby nikt nie przeskoczył zatoru (13–22 st., w szczelinach ok. 10). `komora` i `zator` wtedy bez kolizji.
- Bez kolizji: `korona`, `posadzka`, `pekniecia`, śnieg, sople, płomienie. Dwie szpary przy tronach obok głównego wejścia (±127°) zatykają `kry`: dać tam jedną
  pełną ścianę 6 × 12 na każdą, żeby nikt się nie zaklinował.
- Zmierzone na siatkach: w r 78 nic ponad 0,11; żadna bryła nie leży bliżej niż 10 st. od osi dróg.

## Kolory i materiały
`kam` #66728A, `kam_c` #434D62, `kam_j` #8290A8, `kam_k` #A9B8CE (tylko najwyższy ząb i rama wnęki króla), `wneka` #10151F (Slate); `lod` #8CC4DE, `lod_c` #3E83AD (Ice); `snieg` #DCE5F0 (Snow); `zbroja` #72869F (Metal), `zbroja_c` #50617F (Slate);
`zloto` #D9A441, `zloto_c` #8A6428 (Metal); `plyta` #303A49, `plyta_b` #3B4758, `fuga` #1B222D (Slate); `zelazo` #1E1E22 (CorrodedMetal);
Neon: `blask` #5CCBFF (kryształy w komorze i kamień na szczycie tronu króla), `blask_c` #2C8FD6 (tylna ściana komory), `ogien` #FF7A18, `ogien_j` #FFC25C. Górna wnęka tronu króla (`wneka`) jest pusta i ciemna: na niej widać głowę i koronę bossa. Brama ma 76 × 66 st., więc blask wychodzi po bokach tułowia i nóg bossa, a kończy się pod barkami. Złoto i ogień to jedyne ciepłe barwy.
Posadzka jest ciemna i matowa, `pekniecia` to zwykły lód bez świecenia: kręgi ciosów są na niej najjaśniejsze.

## Lampy (10, PointLight)
| Blender (x, y, z) | Gra (x, y, z) | Kolor | Zasięg | Jasność |
|---|---|---|---|---|
| (±30, −87, 17) misy głównego wejścia | (406, 49, 344), (425, 49, 401) | #FFA04A | 48 | 2,4 |
| (−108, 31, 15), (−112, −4, 15) wejście północne | (494, 47, 234), (459, 47, 240) | #FFA04A | 40 | 2,2 |
| (112, −4, 15), (108, 31, 15) wejście południowe | (529, 47, 454), (561, 47, 439) | #FFA04A | 40 | 2,2 |
| (0, 122, 30) w komorze | (614, 62, 308) | #58C8FF | 60 | 3,4 |
| (±34, 91, 24) po bokach bramy | (574, 56, 286), (595, 56, 350) | #58C8FF | 50 | 2,6 |
| (0, 116, 168) kamień na szczycie | (608, 200, 310) | #7FD6FF | 45 | 2,0 |

Pierwsze do wycięcia na słabym sprzęcie: (0, 116, 168), potem para (±34, 91, 24). `fx`: `fire` na misach, drobny śnieg i zimna mgła z komory.
Pomysły dla walki (osobna decyzja): `blask` rozjaśnia się, gdy boss się budzi; po jego śmierci gaśnie do następnego przebudzenia.

## docs (PROGRESS / SESJE)
- 2026-12-23 bossy: Kurhan Hrimvalda v3 (38 627 trójkątów, 19 siatek, 220 części, korona z pustych tronów, środkowy ząb 216 st.), jeszcze nie w grze.
