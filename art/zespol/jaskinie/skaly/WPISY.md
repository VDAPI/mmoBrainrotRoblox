# jaskinie.skaly v2: wpisy

- **Import:** 13 GLB, każdy = 3 siatki `cave_rock_<nazwa>_<skala|ciemna|nalot>__<Materiał>`. Import raz; jaskinie różnią się tylko
  `Color` + `Material` części wg `palety.json` (skala, granat, mech, lod, bazalt, kosc).
- **Początek modelu** = podłoga w środku podstawy (`hang` = strop), a siatka schodzi 2,5–4 st. pod podłogę. Przy wstawianiu trzeba
  zachować przesunięcie środka MeshPart względem początku.
- **`hang`:** nad stropem ma zamknięty kołnierz 7 st., u góry szerszy od wiązki (śr. ok. 20–24 st. przy wiązce 18).
  `p.y` = **najwyższy** punkt stropu pod obrysem (promień 9 × skala), nigdy strop w samym środku.
- **`column`:** kapitel (od 32 st. w górę, śr. 17–19) wchodzi 2,5 st. w strop. Skala wysokości:
  **`s_z = (strop − p.y + 2,5) / 40`**, strop = najwyższy punkt stropu w promieniu 9 × s; dozwolone 0,6–1,25. Wyższa sala: bez kolumny.
- **`arch`:** całość ok. 40 × 14,5 × 26 (y −5…+9,5), światło 20 × 17 bez zmian. Front i początek jak w v1; boki szersze o 3 st.,
  plecy głębiej o 4,5 st. Łuk szerzej = `[s, s, s]`, s = (szerokość przejścia + 2) / 20; najlepiej z żebrem po obu stronach.
- **Kolor w `place.json`:** `"paint": { "skala": ["#4C566A", "Slate"], "ciemna": [...], "nalot": [...] }`. Klucz pasuje do końcówki nazwy
  siatki przed `__`; `caveview.py` maluje sam, GLB zostają. `ustaw.py` wpisuje to pole z palety.
- **Niczego nie zastępuje:** `place_kryjowka.json` i `place_grota.json` to pokaz zestawu w jednej sali, nie gotowe wnętrza.
- **Kolizje:** propozycja: kolumny, żebra, głazy, półka = Hull na części `skala`; łuk = PreciseConvexDecomposition (Hull zatka
  przejście); `ciemna`, `nalot`, `rubble` i `hang` bez kolizji.
- **Sprawdzanie:** `build.py` dla każdej bryły rzuca pionowe promienie i wypisuje klocki wiszące (0) oraz rogi nalotu płycej niż 0,4 st.
- **Ryzyka:** 31–35 tys. trójkątów na dużą salę przy gęstości z pokazu; w pozostałych salach rzadziej (limit jaskini 150 tys.).
