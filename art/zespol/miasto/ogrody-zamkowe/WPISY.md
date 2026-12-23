# Ogrody zamkowe (miasto.ogrody-zamkowe, R22 nr 2) v1, v2 i v3: wpisy dla integracji

Źródło: `python3 build.py 1|2|3` (GLB + pomiar), `python3 scene.py 1|2|3 1,2,3` (rendery Cycles), `python3 karta.py 1|2|3`.
Kontrola ścian odwróconych tyłem: `BACK=1 python3 scene.py 1 z:zegar 100 6 /tmp/z` (złe ściany świecą na czerwono).
Pliki: `vN_<model>.glb` (każdy model osobno, środek w 0,0,0) i `vN.glb` (wszystkie sześć obok siebie, węzły `ozk_<model>`).

## Wersje
- **v1**: siedzący kamienny lew z łapą na tarczy, zegar płaski na rzeźbionym balasku, krzew kula na pniu i spirala w ośmiokątnych
  donicach.
- **v2**: jeleń z brązu ze śniedzią na kamiennym cokole, zegar pochylony w kamiennym łożu, krzew z dwóch kul i stożek schodkowy
  w kwadratowych donicach.
- **v3** (do wzięcia): zestaw v2 po uwagach krytyka, te same obrysy i kolizje. Winorośl pełna przy tyczkach i wyraźnie węższa między
  nimi, nierówne pędy, tępe grona; rabata z ciemniejszym kamieniem i szałwią; jeleń niemal cały w śniedzi (goły brąz pod brzuchem,
  na gardle i końcach poroża), poroże +30%, dolne nogi +28%; stożek z krótkim, szerszym czubkiem; zacieki pod wargą donic.
- Winorośl i rabata ziół są takie same w v1 i v2. Rodzin nie trzeba trzymać razem: można wziąć np. lwa z v1 i zegar z v2.

## Wymiary (study), trójkąty / siatki
Pivot = środek podstawy na ziemi (z = 0), stopa schodzi 0,3 pod ziemię (rabata 0,24). Front = Blender −Y (−Z generatora).

| model | szer. x | gł. y | wys. | tris / siatki | limit |
|---|---|---|---|---|---|
| v1 krzew_a (kula) | 2,1 | 2,2 | 4,0 | 196 / 3 | 200 / 3 |
| v1 krzew_b (spirala) | 2,0 | 2,0 | 5,0 | 197 / 3 | 200 / 3 |
| v1 zegar | 2,6 | 2,6 | 3,4 | 455 / 5 | 500 / 5 |
| v1 posag (lew) | 2,6 | 3,0 | 4,8 | 900 / 4 | 900 / 5 |
| v2 krzew_a (dwie kule) | 2,2 | 2,2 | 4,6 | 188 / 3 | 200 / 3 |
| v2 krzew_b (stożek) | 2,2 | 2,2 | 4,8 | 190 / 3 | 200 / 3 |
| v2 zegar | 2,8 | 2,8 | 2,8 | 424 / 5 | 500 / 5 |
| v2 posag (jeleń) | 3,6 | 2,1 | 5,3 | 793 / 5 | 900 / 5 |
| v3 krzew_a (dwie kule) | 2,2 | 2,2 | 4,6 | 191 / 3 | 200 / 3 |
| v3 krzew_b (stożek) | 2,2 | 2,2 | 4,3 | 197 / 3 | 200 / 3 |
| v3 zegar (= v2) | 2,8 | 2,8 | 2,8 | 424 / 5 | 500 / 5 |
| v3 posag (jeleń) | 3,6 | 2,1 | 5,3 | 793 / 5 | 900 / 5 |
| v3 winorosl (moduł) | 6,0 | 1,65 | 3,8 | 347 / 4 | 350 / 4 |
| v3 rabata | 5,1 | 3,1 | 1,6 | 348 / 4 | 350 / 4 |
| winorosl (moduł) | 6,0 | 1,6 | 3,8 | 347 / 4 | 350 / 4 |
| rabata | 5,1 | 3,1 | 1,6 | 348 / 4 | 350 / 4 |

## Kolizja (proste bryły, siatki CanCollide = false)
- krzew a, b: walec albo pudło donicy 2,1 × 2,1 × 1,3; liście bez kolizji.
- zegar: pudło 2,2 × 2,2 × 2,8 (v2 i v3: 2,4 × 2,4 × 2,4).
- posąg v1: pudło 2,4 × 2,8 × 1,75 (cokół) + 1,4 × 2,2 × 2,8 na nim; v2 i v3: 3,2 × 1,8 × 1,45 + 2,2 × 0,8 × 2,0 na nim.
- winorosl: pudło 6 × 0,8 × 3 (rząd nie do przejścia, przejścia między rzędami co 4 zostają 2,4 szerokie).
- rabata: pudło 5 × 3 × 0,5 (da się na nią wejść), zioła bez kolizji.

## Materiały i kolory
Bez tekstur, bez świateł, bez Neonu. Nazwa siatki `ozk_<model>_<część>__<Materiał>`.

| część | materiał | kolor |
|---|---|---|
| kamien / kamien_jasny / kamien_brud | Slate | #86827A / #98938A / #57534D |
| lisc / lisc_ciemny / lisc_jasny | Grass | #4A633F / #34482F / #567148 (jak `city_garden_hedge_01`) |
| kora / tyczki | Wood | #4B3A35 / #5A4838 |
| mech | Grass | #4A5E34 |
| mosiadz / mosiadz_ciemny | Metal | #8F7844 / #4A3B22 |
| braz / patyna | Metal | #5E5138 / #54705F |
| grona / lawenda | SmoothPlastic | #4A3A5A / #6E6390 |
| szalwia / ziola_ciemne | Grass | #7E8C70 / #3E4A2C |
| kamien_ciemny / szalwia_ciemna (tylko rabata v3) | Slate / Grass | #706C65 / #66735A |

## Miejsce w generatorze (`src/shared/Logic/TownGen/Gardens.luau`)
Proponowane nazwy w `Data/Kit.luau`: `city_topiary_ball`, `city_topiary_spiral`, `city_sundial`, `city_garden_statue`, `city_vine_row`, `city_herb_bed`.
- `formal`, pętla `scatter(9, 4)`: para walec + kula → krzew. Krzew a i b na zmianę, obrót z miejsca (bez dodatkowego losowania, żeby
  reszta miasta się nie zmieniła). Donica ma promień 1,1 (stary walec 0,7), więc odstęp od żywopłotu i ławek co najmniej 1,2.
- `formal`, środek (`ox, oz`): gałąź `chance(0.5)` → `zegar`, `else` → `posag`. Posąg frontem do wejścia ogrodu albo wzdłuż osi bez
  ławek: ławki stoją 3,8–4,5 od środka, więc jeleń (3,6 szer.) dłuższym bokiem równolegle do ławek. Zegar v2 / v3 tarczą do ścieżki.
- `vineyard`, `Fill.rows(poly, deg, 4, 2)`: zamiast belki, słupków i kul → n = max(1, round(długość / 6)) modułów `winorosl` osią X
  wzdłuż rzędu, rozciągniętych w X o długość / (6n) (dobrze wygląda 0,85–1,15; rząd krótszy niż 4: pomiń). Końce modułów mają ten sam przekrój, więc się
  łączą. Każdy moduł na wysokości gruntu w swoim środku; na spadku przechylić razem z rzędem jak dawną belkę. Co drugi
  moduł obrócić o 180°, wtedy grona i liście się nie powtarzają.
- `herbs`, `scatter(4, 2)`: skrzynki 2,6 × 2,6 co 4 → `rabata` 5 × 3 potrzebuje siatki co 6,5 × 4,5 i marginesu 3 od płotu;
  najwyżej 8 zamiast 16. Na małych działkach skala do 0,8.
