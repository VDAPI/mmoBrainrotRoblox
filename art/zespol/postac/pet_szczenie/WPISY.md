# postac.pet_szczenie v4: kroki integracji

> Zintegrowane 2026-12-23 (`docs/SESJE.md`, postac R09). Patche i plansze zostały na gałęzi `zespol/postac/pet_szczenie-v1`.

Modele: `art/pets/pet_pup_snow.glb` (dla `pet_s1_snowpup`) i `art/pets/pet_pup_wolf.glb` (dla `pet_s2_wolfpup`).
Id kosmetyków, ceny, źródła, bonusy i poziomy bez zmian.

1. **Kod wymaga wilka** (`postac.pet_wilk` v4: styl ruchu `wolf`, wpis `wolf()` w `PetRigs`). Do wyboru:
   - wilk już scalony: `git apply art/zespol/postac/pet_szczenie/integracja.patch`;
   - wilka jeszcze nie ma: `git apply art/zespol/postac/pet_szczenie/integracja_z_wilkiem.patch` (wilk + szczenię naraz; wtedy
     patcha wilka już nie nakładać). Sprawdzone na `main` b489911ff (sam `integracja.patch` nakłada się dopiero po patchu wilka: korzysta z `wolf()`).
   Zmienia: `Data/PetModels` (`MODEL` obu id, `FALLBACK` na `pet_hound`: przed importem nic nie znika), `Data/PetRigs`
   (`pup()` = wilk z własnymi palcami, siadem, ogonem i powiekami, `scale = 1`), `tests/petrigs.spec`.
   Zrzuty szkieletu (`tools/anim/rigs/pet_pup_*.json`) są na gałęzi; `pet_wolf_*.json` i pliki `tools/pets` wilka to kopie 1:1 z
   jego gałęzi (jedyna różnica: `qa_motion.luau` ma 4. argument, prędkość).
2. **Import (właściciel albo operator-studio):** oba GLB przez Import 3D do `ReplicatedStorage.Assets.Pets`, nazwy modeli
   `pet_pup_snow` i `pet_pup_wolf`. Każdy: 1 mesh, 36 kości, 3 znaczniki (`__ref`, `__up`, `__fwd`), 3 mapy 1024 (kolor, normal,
   roughness+metal). Sprawdzić, czy powstał SurfaceAppearance z normalem.
3. **Skala:** gotowa (`scale = 1`), szczenię ma od razu 1,7 studa (2,4 długości; patyk Szczenięcia Wilka 1,4 szerokości).
4. **Ikony:** `v4_ikona_pet_pup_snow.png`, `v4_ikona_pet_pup_wolf.png` (512 px, przezroczyste) do atlasu sklepu.
5. **Wiki:** po integracji `npm run renders` i `npm run data` w `wiki/`.
6. Localization, Definitions, Config, liczby balansu: brak zmian.

Odtworzenie: `python tools/pets/szczenie_qa.py --out DIR --frames DIR` (modele + `pomiary.json`), klatki ruchu
`lune run tools/pets/qa_motion.luau pet_pup_snow jog 2,2.1,2.2 1.9` (po nałożeniu patcha), plansze
`python tools/pets/plansza_szczenie.py --mode widoki|bieg|zblizenie|kamera|przed_po|ikona`, grubość nóg w ruchu
`python tools/pets/szczenie_noga.py DIR`. Odrzucony wariant: `PUP_VARIANT=b`.
