# postac.pet_nocna_sowa v3: kroki integracji

> Zintegrowane 2026-12-23 (`docs/SESJE.md`, postac R09). Patche i plansze zostały na gałęzi `zespol/postac/pet_nocna_sowa-v1`.

Model: `art/pets/pet_nightowl.glb` dla kosmetyku `pet_s2_nightowl` (Wilcza Noc, poz. 33). Id, cena, źródło, bonusy i
poziomy bez zmian. Kod: dwa patche w tym folderze, nakłada się JEDEN z nich (oba sprawdzone na `origin/main` b489911ff).

1. **Import (właściciel albo operator-studio):** GLB przez Import 3D do `ReplicatedStorage.Assets.Pets`, nazwa modelu
   `pet_nightowl`. Ma 1 mesh, 20 kości (nazwy jak w `pet_owl`), 3 znaczniki (`__ref`, `__up`, `__fwd`) i 3 mapy 1024
   (kolor, normal, roughness+metal w jednej). Sprawdzić, czy po imporcie jest SurfaceAppearance z normalem.
2. **Kod:**
   - po wilku i szczeniętach: `git apply .../pet_szczenie/integracja_z_wilkiem.patch`, potem
     `git apply art/zespol/postac/pet_nocna_sowa/integracja.patch` (wchodzi też po osobnych patchach wilka i szczeniąt);
   - bez nich, na czysty `main`: `git apply art/zespol/postac/pet_nocna_sowa/integracja_czysty_main.patch`.
   Zmieniają:
   - `Data/PetModels`: `pet_s2_nightowl` na `pet_nightowl`, `FALLBACK` na `pet_owl` (przed importem nic nie znika).
   - `Data/PetRigs`: wpis `pet_nightowl` (`kind = "owl"`, `scale = 1.5` jak zwykła Sowa, więc ten sam odstęp od gracza;
     własne osie powiek i `blink = 104` stopnie, bo powieka w spoczynku lekko przymyka oko).
   - `tests/petrigs.spec`: nowa sowa w tabeli wielkości i w teście machania skrzydłami.
   Zrzut szkieletu `tools/anim/rigs/pet_nightowl.json` jest już na gałęzi.
3. **Testy:** na `main` + wilk + szczenięta + sowa (z `tools/anim/rigs/pet_{wolf,pup}_*.json` z gałęzi szczeniąt)
   `lune run tests/run.luau pet`: 206 zdanych. `tools/pets/{build,creature,petkit}.py` są takie same jak u wilka i szczeniąt;
   `qa_motion.luau` szczeniąt ma 4. argument (prędkość): przy scalaniu zostaje ich wersja.
4. **Siad:** w grze sowa zawsze leci (`Logic/PetMotion`), złożone skrzydła są tylko na planszach i ikonie.
5. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) do atlasu sklepu.
6. **Wiki:** po integracji `npm run renders` i `npm run data` w `wiki/`.
7. Localization, Definitions, Config, liczby balansu: brak zmian.

Odtworzenie: `lune run tools/pets/qa_motion.luau pet_nightowl fly 1,1.1,1.2,1.3 > DIR/pet_nightowl_fly.json` (i `flyfast`; po
nałożeniu patcha), `python tools/pets/sowa_qa.py --out DIR --frames DIR` (model + `pomiary.json`),
`python tools/pets/plansza_sowa.py --glb GLB --frames DIR --mode widoki|zblizenie|kamera|przed_po|ikona ...`.
Potrzebne: bpy, scipy, scikit-image. Wariant B: `NIGHTOWL_VARIANT=b`.
