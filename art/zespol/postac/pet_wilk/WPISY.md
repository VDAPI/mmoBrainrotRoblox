# postac.pet_wilk v4: kroki integracji

> Zintegrowane 2026-12-23 (`docs/SESJE.md`, postac R09). Patche i plansze zostały na gałęzi `zespol/postac/pet_wilk-v1`.

Modele: `art/pets/pet_wolf_ice.glb` (dla `pet_s1_icewolf`) i `art/pets/pet_wolf_dusk.glb` (dla `pet_s2_duskwolf`).
Id kosmetyków, ceny, źródła, bonusy i poziomy bez zmian. Kod zmian: `integracja.patch` w tym folderze.

1. **Import (właściciel albo operator-studio):** oba GLB przez Import 3D do `ReplicatedStorage.Assets.Pets`, nazwy modeli
   `pet_wolf_ice` i `pet_wolf_dusk`. Każdy ma 1 mesh, 36 kości, 3 znaczniki (`__ref`, `__up`, `__fwd`) i 3 mapy
   1024 (kolor, normal, roughness+metal w jednej). Sprawdzić, czy po imporcie jest SurfaceAppearance z normalem.
2. **Kod:** `git apply art/zespol/postac/pet_wilk/integracja.patch` (sprawdzone na `main` 8d67670b6). Zmienia:
   - `Data/PetModels`: `MODEL` obu id na nowe modele; `FALLBACK` na `pet_hound`, więc przed importem nic nie znika.
   - `Data/QuadStyles`: nowy styl `wolf` = `canine` z łapami trzymanymi na ziemi (`plant`, `level`), ogon wyżej w biegu.
     Styl `canine` (lis, pies, kot, wilki-potwory) bez zmian.
   - `Data/PetRigs`: dwa wpisy `quad` / `wolf`, `scale = 1`, własna mapa przednich nóg, siad i osie powiek.
   - `tests/petrigs.spec`: wilki w teście siadu i poślizgu łap. Zrzuty szkieletu (`tools/anim/rigs/pet_wolf_*.json`) są
     już na gałęzi.
3. **Skala:** zrobiona (`scale = 1`): wilk ma od razu 2,3 studa.
4. **Odstęp od gracza:** wilk ma 3,4 studa długości, dzisiejszy pies 1,9. `PetController.FOLLOW_OFFSET` (2,6 / 2,4) sprawdzić
   w Studio z peleryną; jeśli się stykają, odsunąć tylko wilki.
5. **Ikony:** `v4_ikona_pet_wolf_ice.png`, `v4_ikona_pet_wolf_dusk.png` (512 px, przezroczyste) do atlasu sklepu.
6. **Wiki:** po integracji `npm run renders` i `npm run data` w `wiki/`.
7. Localization, Definitions, Config, liczby balansu: brak zmian.

Odtworzenie: `python tools/pets/wolf_qa.py --out DIR --frames DIR` (modele + `pomiary.json`),
`python tools/pets/plansza_wilk.py --mode widoki|bieg|zblizenie|kamera|przed_po|ikona ...` (plansze). Potrzebne: bpy, scipy,
scikit-image; klatki ruchu (`qa_motion.luau`) liczyć po nałożeniu `integracja.patch`.
