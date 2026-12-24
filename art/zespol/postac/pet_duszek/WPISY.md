# postac.pet_duszek v4: kroki integracji

Nowy model `pet_wraith` dla istniejącego kosmetyku `pet_wisp` (Kryształowy Duszek). Id, nazwa, cena, bonusy i zasięg w walce bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R16/pet_duszek/` (rendery `v1_*`–`v4_*`, w `do_wgrania/` GLB i instrukcja importu).
Main jest scalony z gałęzią (Smoczek: `breath` i `glowAt` stoją obok siebie w typie `Rig`).

1. **Stary i nowy model żyją obok siebie, jak u Smoczka.** `Data/PetModels`: `MODEL.pet_wisp = "pet_wraith"`,
   `FALLBACK.pet_wraith = "pet_wisp"`. Do importu gra pokazuje starego Duszka z jego własnym wpisem, ruchem i przezroczystością.
   - `Data/PetRigs`: `pet_wisp` przywrócony co do liczby, nowy wpis `pet_wraith` (rodzaj `wraith`, `glowAt`, `glowRange = 7`, bez `transparency`).
     Po co: szkielet ma te same nazwy kości w innych miejscach, więc wspólny wpis krzywiłby stary model.
   - `Logic/PetMotion`: `wispStep` jak na main, nowy ruch w `wraithStep`; `Util/CosmeticLook`: `glowAt` i `glowRange` z wpisu.
   - `tools/anim/rigs/`: `pet_wisp.json` (stary), `pet_wraith.json` (nowy). `tests/petrigs.spec`: oba duszki.
2. **Decyzja: Duszek jest kryjący** (brief chciał przezroczystości 0,12). Płótno leży w warstwach, a przezroczysty
   MeshPart w Roblox miesza kolejność własnych ścian. Powrót: jedna linia `transparency = 0.12` we wpisie `pet_wraith`.
   **Decyzja: jedyne światło stoi za tylnym końcem serca** (v2: przed przednim), bo gracz widzi peta głównie od tyłu.
   Koszt: nocą z przodu serce świeci tylko farbą. Powrót: `glowAt = { 0, 0.47, -0.4 }`.
3. **GLB jest w repo:** `art/pets/pet_wraith.glb` (ten sam co w `do_wgrania/`), stary `pet_wisp.glb` zostaje do importu.
4. **Import w Studio:** `do_wgrania/CO-WGRAC-duszek.txt`, cel `ReplicatedStorage.Assets.Pets.pet_wraith`; starego `pet_wisp` nie trzeba ruszać.
   Po imporcie można usunąć stary model, wpis `pet_wisp` w `PetRigs`, `wispStep` i `FALLBACK`.
5. **Ikona:** `v4_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_wisp` w atlasie sklepu (`Data/UiArt`).
6. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
7. **Do dopisania przy integracji:** `docs/DECYZJE.md` (punkty 1 i 2), `docs/PROGRESS.md` (model czeka na import), `docs/SESJE.md`,
   `docs/ASSETS.md` (wiersz `art/pets`: `pet_wraith`; `pet_wisp` = pierwszy), `docs/zespol/postac/KARTA.md`.
8. Localization, Definitions, Config, balans: brak zmian.

Odtworzenie: `python tools/pets/build.py wisp --no-preview --out DIR` (wariant B: `WISP_VARIANT=b`), zrzut `DIR/pet_wraith.json`
do `tools/anim/rigs/`, `lune run tools/pets/qa_motion.luau pet_wraith fly 2,2.7,3.4,4.1 > FR/pet_wraith_fly.json` (tak samo
`flyfast` i `run`), `python tools/pets/duszek_qa.py --out DIR --frames FR [--dense FR2]`, `python tools/pets/plansza_duszek.py --glb GLB
--frames FR --mode widoki|zblizenie|ruch|kamera|przed_po|ikona|warianty --out PNG`.
