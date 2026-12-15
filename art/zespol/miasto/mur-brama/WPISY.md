# miasto.mur-brama v1: wpisy do plików wspólnych (do przeniesienia przez programistę / teren-kompozytora)

## Pliki
- `v01_a_odcinek.glb` – odcinek muru prosty, 16 dł. × 6 grub., chodnik na 16, blanki do ~20, daszek nad gankiem.
- `v01_b_schodkowy.glb` – odcinek na zbocze: 16 dł., grunt rośnie o 8 w stronę **+X** (Blender), 3 stopnie chodnika
  16 / 20 / 24; schody między stopniami po stronie miasta.
- `v01_b_schodkowy_lustro.glb` – to samo, grunt rośnie w stronę **−X** (Roblox nie odbija MeshPartów, więc osobny plik
  zamiast skali −1; zewnętrzna strona zostaje po −Z w grze).
- `v01_c_baszta.glb` – baszta okrągła Ø15 (z cokołem ~17), korpus do 22,5, drewniana hurdycja, stożkowy dach z łupka.
- `v01_d_wieza.glb` – wieża czworoboczna 12×12, korpus do 29, blanki, 4 wieżyczki narożne, dach namiotowy z lukarnami.
- `v01_e_brama.glb` – barbakan: 2 wieże D (13 szer.), przejazd 10 w łuku (między wieżami 14), krata podniesiona,
  wrota otwarte, bretesza z herbem, kryty chodnik straży z dachem, sztandary, latarnie; szczyt dachów ~44 + iglice.
- `v01_e2_rampa.glb` – rampa przed bramą: od y = 4,5 (lico bramy, z 0) do y = 26 (z −6,5), 14 szer., murki oporowe,
  4 kosze ognia.
- `build.py` (modele + eksport, `python3 build.py export`), `scene.py` (rendery, `python3 build.py render 1|2|3`),
  `budzet.txt` (trójkąty i wymiary).

## Konwencje modelu (do BLENDER-MAPA.md, zamiast wierszy city_wall_01 / city_tower_01 / city_gate_01)
- Oś: mur wzdłuż **X**, zewnętrzna strona miasta **+Y w Blenderze = −Z w grze** (jak dziś). Poziom gruntu z = 0;
  skała fundamentu schodzi do z ≈ −2,2 (wkopana w teren, żeby na zboczu nie było szpary). Uwaga dla `fit`: dół
  bryły to −2,2, nie 0 – albo gra odejmie 2,2 przy osadzaniu, albo `fit` liczy wysokość od gruntu.
- Proponowane wpisy `Data/Kit.luau` (nazwy plików → nazwy w Kit):

| Slot | Model | Fit | Rozmiar generatora | Uwagi |
|---|---|---|---|---|
| `wall:segment` | `city_wall_02` (= a_odcinek) | szerokość (X) | 16 | rozciągać 0,6–1,6× tylko po X; bryła 16,8 × 9,1 × 23,2 |
| `wall:slope` (nowy) | `city_wallslope_02` / `_02m` (= b / b_lustro) | szerokość | 16 | spadek 8 na odcinek; `_02m` dla zbocza w drugą stronę |
| `wall:tower` | `city_tower_02` (= c_baszta) | szerokość | Ø 15 (z cokołem 17,2) | na załomach; mur wchodzi 5,5 od środka |
| `wall:keep` (nowy) | `city_tower_03` (= d_wieza) | szerokość | 12 (z wieżyczkami 18) | wyższa (dach do ~45); drzwi na ganek po ±X na 16 |
| `wall:gate` | `city_gate_02` (= e_brama) | szerokość | 40 (wieże 7…20 od osi) | przejazd 14 między wieżami, łuk 10 szer., 12 wys.; zmiana z 34 na 40 |
| `wall:ramp` (nowy) | `city_gateramp_01` (= e2_rampa) | długość (Y) | 21,5 | przy bramie stawiana na wprost przejazdu, spadek 6,5 |

- Przy bramie: **krata jest w modelu** (podniesiona, spód na 8,6) i **otwarte wrota** – kratę i pochodnie z gry
  można usunąć; ogień koszy i latarni (PointLight 255,186,110, zasięg 20, Brightness 2.2) zostaje z gry przez
  LightBudget. Miejsca światła (Blender, dla e_brama): latarnie przy wieżach ok. (±9,3; 6,8; 9,5); ogień koszy na rampie
  (±6,5; 7,5; 4,2) i (±6,5; 24,8; −0,7). Okna Neon świecą same.
- Chorągiew nad wewnętrznym wylotem jest w modelu (4×8, pręt, mosiężny romb).

## Materiały
Każda siatka `<część>_<rola>__<MateriałRoblox>`: Slate (kamień 3 odcienie #8E8C88/#5E5C59/#A7A49D, fugi #3F3D3A,
dach #343B47, listwy #252A33, zacieki), Cobblestone (płyty chodnika), Basalt (skały), Grass (mech), Wood/WoodPlanks
(hurdycja, chodnik straży, wrota), SmoothPlastic (metal, złoto herbu), Fabric (sztandar #1E2A44), Neon (#FFB35C: okna,
latarnie, ogień).

## Dla teren-kompozytora (miasto.uklad)
- Mur idzie za terenem: na każdy spadek 8 jeden `b`, na płaskim `a`; na załomach (20–30°) baszta `c` albo wieża `d`.
  Ganek każdego stopnia `b` jest na wysokości sąsiedniego `a` (16 nad gruntem dolnego końca / 24 górnego).
- Teren pod basztami wyrównany w promieniu ~8, dalej może opadać na zewnątrz (fundament przykrywa do 2 studów).
