# miasto.sosny v01: wpisy do plików wspólnych (do przeniesienia przez Producenta)

## docs/wyglad/BLENDER-MAPA.md (nowe wiersze; skala w studach, Blender Z w górę = Y w grze)
| Nazwa (propozycja) | Plik | Gdzie | Fit | Rozmiar (szer. × wys.) | Kierunek i kształt |
|---|---|---|---|---|---|
| `common_spruce_01` | v01_a.glb | lasy wokół miasta i na mapach (główny) | wysokość | 12,6 × 35,5 (34 nad ziemią) | losowy obrót; pień od Z −1,5 (1,5 w ziemi), dolne piętro od 4,6 |
| `common_spruce_02` | v01_b.glb | stare drzewa na skrajach polan | wysokość | 19 × 31,5 | losowy obrót; szerszy, przerwa między piętrami |
| `common_spruce_03` | v01_c.glb | młodniki, skraj lasu, przy drogach | wysokość | 6,6 × 13,4 | losowy obrót |
| `common_deadpine_01` | v01_d.glb | akcent, 1 na 30–40 drzew | wysokość | 12,5 × 24,4 | losowy obrót; złamany wierzchołek, 3 kępki suchych igieł |
| `common_spruceclump_01` | v01_e.glb | tańsze lasy (3 drzewa = 1 model) | wysokość | 19,5 × 33,5 | losowy obrót; pnie w (−1,5; 1,2), (6,2; −2,6), (−4,6; −5,4) |

- Siatki: `igly__SmoothPlastic` (a/e #24442F, b #203C2A, c #2B4C35, d suche #47432F) i `pien__Wood` (#29231E, c #2E2219,
  d wybielony #55504A). Jedna barwa na siatkę, płaskie cieniowanie; ciemniejszy spód pięter daje geometria (każde
  piętro ma spodnią powierzchnię skierowaną w dół). Gra może przebarwić `igly` (Color MeshPart) na 3 odcienie z palety.
- Pivot: początek układu = stopa pnia; 1,5 studa pnia jest pod Z 0, więc na zboczu nie widać szpary (`sink` ≈ 0,04).
- Kolizja: bez kolizji w modelu; w grze cienki niewidzialny klocek pnia (lub CanCollide tylko na `pien__Wood`).
- Nie mają `SurfaceAppearance`, więc `tint` z `Data/Kit` (Canopy/Leaves) ich nie dotyczy: wpis w `Kit["tree:pine"]`
  powinien użyć `paint` albo nowej ścieżki koloru dla `igly`.
- Znacznik `<nazwa>__ref` do sortowania importu doda operator-studio (nie ma go w GLB).

## docs/zespol/miasto/KARTA.md (tabela Rzeczy)
| `miasto.sosny` | modelarz-blender | `art/zespol/miasto/sosny/` | v1 | – | do oceny |
