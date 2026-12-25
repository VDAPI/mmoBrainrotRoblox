# Wpisy do plików wspólnych: swiat.latarnia-cypla v02 (2026-12-25)

Nowy projekt latarni na tym samym cyplu co v01: ten sam początek układu, zwrot, wysokość gruntu, przyjście drogi, oś wieży, chata, głowa
schodów morskich, półka i pomost. Pliki `v01*` zostają obok, a opis i skrypt v01 są w historii gita (commit ca7a1ab3).

## Co opowiada miejsce
Mieszka tu latarnik, który żyje z morza i pilnuje światła.
- **Wejście:** droga wspina się wykopem na cypel. Dziewięć szerokich stopni między głazami, a nad nimi brama z dwóch szczęk wieloryba,
  z linami i szklanymi pływakami u stóp.
- **Ścieżka:** nierówne płyty na wydeptanej ziemi, z latarniami na niskich kamiennych słupkach. Prowadzi na plac wybrukowany w pierścienie
  wielkiej soczewki, dalej po schodach na taras i do drzwi. Odgałęzienia: brama podwórza, skład oliwy, schody morskie.
- **Wieża:** szeroka granitowa baszta z prawdziwych bloków, wokół niej kamienne schody na balkon, po którym da się chodzić. Wyżej jasny
  wapienny trzon z jednym łupkowym pasem, galeria na kroksztynach i otwarta laterna: świecąca soczewka z mosiężnymi pierścieniami pod
  miedzianą kopułą, na iglicy ryba pokazująca wiatr.
- **Chata:** bielone ściany, prawdziwe łupki, okrągłe okna w szczytach, sztormiak na kołku. Przy szczycie od strony placu warsztat lamp:
  zapasowa soczewka, lampy na stole, bańki na oliwę.
- **Podwórze:** suchy mur, łódź do góry dnem na kozłach i kociołek smoły, pieniek, grządki jarmużu, kosze na homary, sieć na ramie.
- **Skład oliwy:** niski, sklepiony domek z płomieniem na tarczy, beczki z kurkami i wózek.
- **Dzwon sygnałowy** w niskim kamiennym łuku na tarasie. Na zachodzie tarasu róg mgłowy i ławka.

## Grunt: teren gry zamiast murawy modelu
Model nie ma już własnej trawy. `gz(x, y)` w `build.py` to wysokość gruntu, a `has_ground(x, y)` mówi, gdzie model go kształtuje.
`tools/kit/world_models.py` zapisuje to jako `relief`, więc trawa terenu dochodzi do skał, murów i ścieżek i nie ma krawędzi arkusza ani
czarnych płaszczyzn. Brzeg cypla to skalny próg schodzący w ziemię, a na obu końcach od lądu ginie w głazach.
`teren.json` to próbki terenu mapy bez modelu (co 4 study, układ modelu), tylko do renderów.

## Pliki
- `build.py` (`--ver v02 --shots 1234 --samples 24 --pct 100`, `--no-render`; kadry 5–f są kontrolne), `v02.glb`, `v02_1..4.png`,
  `montage.py`, `v02_montaz.png`.
- 31 940 trójkątów, 11 obiektów `latarnia_<element>`, znacznik `world_cape_lighthouse_01__ref`. W grze 64 siatki, największa 3,7 tys.
  Ukryte ściany usuwa `drop_buried`. Żadna część nie wisi luzem (szczeliny ponad 0,12: 0).
- Obrys x −65,8…71, y −64…78, wysokość od −28,3 (dno) do 91,2 (ryba). Linia wody z −13.

## Punkty (Blender)
Droga (1,4, −64, −2,5), brama (1,4, −46,5), plac (4, −4) r 10, brama podwórza (−13,4, −14,5), schody na taras (4, 7,4 → 18,7),
taras +6 (v01: +4) r 18,5, wieża (4, 36), drzwi (4, 26, +6), schody na balkon od (11, 27), balkon +21, dzwon (15,6, 24,4, +6),
światło (4, 36, 74), skład oliwy (25,4, −0,8), głowa schodów morskich (31,5, −28,5), pomost i łowiska bez zmian.

## Miary (`tools/world_room.py`)
| | v01 | v02 |
| --- | --- | --- |
| największe wolne koło | 16,3 | 15,0 (plac) |
| wejście, szerokość | 14 | 12 |

Miejsce jest znakiem regionu (`landmark`): bez obozu, Elity i postaci, więc progi 24/18 go nie dotyczą.

## Do gry (commit „wiring”)
- `Data/WorldModels/init.luau`: usunięte pady trawy i ziemi na krawędziach murawy v01. Zostały trzy pady dna morza pod iglicami.
- `Data/WorldModels/Dressing.luau`: usunięty zestaw ozdób (skrzynia przemytników, muszla, wręgi), bo podwórze ma własne rzeczy. Liczby w testach:
  25 miejsc, 80 elementów.
- Kolizje: teren pod nogami, próg skalny, taras z rampą schodów, baszta, 14 ramp wokół niej, balkon z murkiem, bryły podwórza. 13 świateł.
- Snop światła obracający się nad morzem to nadal pomysł na efekt gry, nie część modelu.
- Bez krzyży, masztów z rejami, szubienic, krwi i czaszek. Okna bez szprosów, laterna tylko z pionowymi słupkami.
