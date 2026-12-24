# postac.pet_duszek v3: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_wisp` (Kryształowy Duszek). Id, nazwa, cena, bonusy i zasięg w walce bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R16/pet_duszek/` (rendery `v1_*`, `v2_*`, `v3_*`, w `do_wgrania/` GLB i instrukcja importu).

1. **Kod i model wchodzą razem.** Te same 17 nazw kości, ale w innych miejscach, a powieki wiszą na `Crown` (kaptur), nie na
   `Body`. `Data/PetRigs` i `Logic/PetMotion` pasują tylko do nowego modelu.
   - `src/shared/Data/PetRigs.luau`: wpis `pet_wisp` (`lids`, `blink`, nowe pole `glowAt`, bez `transparency`), `GLOW.range` 9 → 7.
   - `src/shared/Util/CosmeticLook.luau`: światło i iskry stają w `glowAt`, gdy wpis je podaje.
   - `src/shared/Logic/PetMotion.luau`: `wispStep` od nowa (kaptur się rozgląda, rękawy, strzępy, tren; faza falowania sumowana; od v3 osobny
     stopień biegu `rush` powyżej 8 studów/s: większe pochylenie, strzępy i rękawy dalej do tyłu, tren dłuższy).
   - `tools/anim/rigs/pet_wisp.json`: zrzut nowego szkieletu.
2. **Decyzja: Duszek jest kryjący** (brief chciał przezroczystości 0,12). Płótno leży w warstwach, a przezroczysty
   MeshPart w Roblox miesza kolejność własnych ścian. Powrót: jedna linia `transparency = 0.12` w `PetRigs`.
   **Decyzja: jedyne światło stoi za tylnym końcem serca** (v2: przed przednim), bo gracz widzi peta głównie od tyłu.
   Koszt: nocą z przodu serce świeci tylko farbą. Powrót: `glowAt = { 0, 0.47, -0.4 }`.
3. **GLB do repo:** `do_wgrania/pet_wisp.glb` w miejsce `art/pets/pet_wisp.glb` (nie ma go na tej gałęzi).
4. **Import w Studio:** `do_wgrania/CO-WGRAC-duszek.txt`, cel `ReplicatedStorage.Assets.Pets.pet_wisp`.
5. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_wisp` w atlasie sklepu (`Data/UiArt`).
6. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
7. **Konflikt przy scalaniu:** gałąź `pet_smok-v1` też zmienia `PetRigs` i `CosmeticLook.skinnedPet` (pole
   `breath`): oba pola typu `Rig` zostają, bloki się nie wykluczają.
8. Localization, Definitions, Config, balans: brak zmian.

Odtworzenie: `python tools/pets/build.py wisp --no-preview --out DIR` (wariant B: `WISP_VARIANT=b`), zrzut `DIR/pet_wisp.json`
do `tools/anim/rigs/`, `lune run tools/pets/qa_motion.luau pet_wisp fly 2,2.7,3.4,4.1 > FR/pet_wisp_fly.json` (tak samo
`flyfast` i `run`), `python tools/pets/duszek_qa.py --out DIR --frames FR`, `python tools/pets/plansza_duszek.py --glb GLB
--frames FR --mode widoki|zblizenie|ruch|kamera|przed_po|ikona|warianty --out PNG`.
