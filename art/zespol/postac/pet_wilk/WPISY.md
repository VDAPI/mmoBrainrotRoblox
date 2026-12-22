# postac.pet_wilk v3: kroki integracji

Modele: `art/pets/pet_wolf_ice.glb` (dla `pet_s1_icewolf`) i `art/pets/pet_wolf_dusk.glb` (dla `pet_s2_duskwolf`).
Id kosmetyków, ceny, źródła, bonusy i poziomy bez zmian. Kod zmian: `integracja.patch` w tym folderze.

1. **Import (właściciel albo operator-studio):** oba GLB przez Import 3D do `ReplicatedStorage.Assets.Pets`, nazwy modeli
   `pet_wolf_ice` i `pet_wolf_dusk`. Każdy ma 1 mesh, 36 kości, 3 znaczniki (`__ref`, `__up`, `__fwd`) i 3 mapy
   1024 (kolor, normal, roughness+metal w jednej). Sprawdzić, czy po imporcie jest SurfaceAppearance z normalem.
2. **Kod:** `git apply art/zespol/postac/pet_wilk/integracja.patch`. Zmienia:
   - `Data/PetModels`: `MODEL` obu id na nowe modele; `FALLBACK` na `pet_hound`, więc przed importem nic nie znika.
   - `Data/PetRigs`: dwa wpisy `quad` / `canine` z własnym siadem (`sit.by`, ogon, łapy) i osiami powiek.
   - `tests/petrigs.spec`: oba wilki w teście siadu. Zrzuty szkieletu (`tools/anim/rigs/pet_wolf_*.json`) są już na gałęzi.
3. **Skala:** wilk jest zrobiony od razu na 2,3 studa. Jeśli `postac.pet_podglad` doda pole `scale` w `PetRigs`, wilki mają
   dostać 1, a nie mnożnik ×1,5 dla psowatych.
4. **Odstęp od gracza:** wilk ma 3,4 studa długości, dzisiejszy pies 1,9. `PetController.FOLLOW_OFFSET` (2,6 / 2,4) sprawdzić
   w Studio z peleryną; jeśli się stykają, odsunąć tylko wilki.
5. **Ikony:** `v3_ikona_pet_wolf_ice.png`, `v3_ikona_pet_wolf_dusk.png` (512 px, przezroczyste) do atlasu sklepu.
6. **Wiki:** po integracji `npm run renders` i `npm run data` w `wiki/`.
7. Localization, Definitions, Config, liczby balansu: brak zmian.

Odtworzenie: `python tools/pets/wolf_qa.py --out DIR --frames DIR` (modele + `pomiary.json`),
`python tools/pets/plansza_wilk.py --mode widoki|zblizenie|kamera|przed_po|ikona ...` (plansze). Potrzebne: bpy, scipy,
scikit-image.
