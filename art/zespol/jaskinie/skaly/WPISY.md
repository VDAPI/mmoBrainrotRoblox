# jaskinie.skaly v1: wpisy

- **Import:** 13 GLB (lista w briefie ma 13 nazw), każdy = 3 siatki `cave_rock_<nazwa>_<skala|ciemna|nalot>__<Materiał>`. Import raz;
  jaskinie różnią się tylko `Color` + `Material` części wg `palety.json` (skala, mech, lod, bazalt, kosc).
- **Początek modelu** = podłoga w środku podstawy (`hang` = strop), a siatka schodzi 2,5–4 st. pod podłogę (`hang` 4 st. w strop).
  Przy wstawianiu trzeba zachować przesunięcie środka MeshPart względem początku.
- **Niczego nie zastępuje:** `place_kryjowka.json` i `place_grota.json` to pokaz zestawu w jednej sali, nie gotowe wnętrza.
  Wpis ma dodatkowe pole `"pal"`; `caveview.py` go nie zna, więc przed podglądem:
  `python art/zespol/jaskinie/skaly/przemaluj.py place place.json /tmp/x/place.json /tmp/x/pal`.
- **Kolizje:** propozycja: kolumny, żebra, łuk, głazy, półka = Hull na części `skala` (łuk: PreciseConvexDecomposition, bo Hull zatka
  przejście), `ciemna` i `nalot` bez kolizji; `rubble` i `hang` bez kolizji.
- **Skale:** kolumna i żebro wysokość 0,6–1,1; łuk szerzej = `[s, s, s]` z s = (szerokość przejścia + 2) / 20. Łuk stoi najlepiej
  z żebrem po każdej stronie (robi to `ustaw.py`).
- **Ryzyka:** ok. 38–41 tys. trójkątów na jedną dużą salę przy tej gęstości; w pozostałych salach trzeba stawiać rzadziej
  (limit jaskini 150 tys.).
