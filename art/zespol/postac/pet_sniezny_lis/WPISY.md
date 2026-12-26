# postac.pet_sniezny_lis v2: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_s1_snowfox` („Śnieżny Lis”, model `pet_snowfox`). Id, nazwa, cena, bonusy i **nazwa modelu** bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_sniezny_lis/` (`v1_warianty.png`, `v2_*`, w `do_wgrania/` GLB, mapy i instrukcja).

1. **Kod gry: brak zmian.** 36 kości, rodzice i miejsca stawów jak dotąd (przesunięte tylko uszy, szczęka i gałki oczu, oś powiek ta sama),
   więc wpis `pet_snowfox` w `Data/PetRigs` (`scale` 1.5, siad, ogon, `lids`) pasuje do starego i nowego modelu.
2. `art/pets/pet_snowfox.glb` i `tools/anim/rigs/pet_snowfox.json` są już podmienione na gałęzi.
3. **Import w Studio:** `do_wgrania/CO-WGRAC-sniezny-lis.txt`; `sort_imports.luau` zastąpi stary model o tej samej nazwie.
4. **Ikona:** `v2_ikona.png` (512 px, przezroczysta) w miejsce ikony `pet_s1_snowfox` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
6. Localization, Definitions, Config, balans: brak zmian.

**Rozmiar** w grze (plik razy 1,5): 1,34 x 1,78 x 3,86 studa (szer. z kryzą i końcem szalika, wys., dł. z kitą). Trójkąty: 7756.

**Narzędzia:** `spec_snowfox.py` = `SnowFox(FoxBody)`; w `spec_fox.py` rzędy kryzy wydzielone do metody `ruff()` (działa tylko przy `RUFF = True`),
Lisek zbudowany po tej zmianie ma te same wierzchołki co w `art/pets/pet_fox.glb`. `lis_qa.py`: `LIS_QA=snowfox`. `plansza_lis.py`: podpisy i kadry
szalika przy `--model pet_snowfox`. Koniec szalika nie ma własnej kości (kontrakt szkieletu): idzie za grzbietem, nie faluje sam.

Odtworzenie: `python tools/pets/build.py snowfox --no-preview --out DIR` (drugi pomysł z v1: `SNOWFOX_VARIANT=b`), klatki z `qa_motion.luau` jak u Liska.
