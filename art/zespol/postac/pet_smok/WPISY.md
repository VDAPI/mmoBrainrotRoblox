# postac.pet_smok v3: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_dragon`. Id, nazwa, cena, bonusy i zasięg w walce bez zmian. Pliki:
`/mnt/project-files/zespol/postac/R15/pet_smok/` (rendery `v3_*`, dla porównania `v2_*` i `v1_*`, w `do_wgrania/` GLB i instrukcja importu).

1. **Kod i model wchodzą razem.** Szkielet ma te same 39 kości i rodziców, ale inne miejsca kości i oczu. `Data/PetRigs`
   (oś powiek, `blink`) pasuje tylko do nowego modelu: ze starym powieki zamykałyby się krzywo.
   - `src/shared/Data/PetRigs.luau`: wpis `pet_dragon` (`lids`, `blink`; `scale` 1.75 zostaje).
   - `src/shared/Logic/PetFrame.luau`: `SPREAD = 1.36`, podgląd w garderobie mieści płasko rozłożone skrzydła. Działa tylko
     na długie zwierzęta szersze niż wyższe; wszystkie testy podglądu pozostałych zwierzaków przechodzą.
   - `tools/anim/rigs/pet_dragon.json`: zrzut nowego szkieletu (czytają go testy i `qa_motion.luau`).
2. **GLB do repo:** `do_wgrania/pet_dragon.glb` w miejsce `art/pets/pet_dragon.glb` (nie ma go na tej gałęzi).
3. **Import w Studio:** `do_wgrania/CO-WGRAC-smok.txt`. `sort_imports.luau` sam zastąpi stary model o tej samej nazwie.
4. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_dragon` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
6. **Dymek z nozdrzy (v2):** `Data/PetRigs` pole `breath` przy `pet_dragon` (co 6 s, 6 cząstek, 3 na telefonie i przy niskiej
   jakości, nic dalej niż 60 studów), emiter robi `Util/CosmeticLook`, wypuszcza go `client/Vfx/PetBreath.luau` z
   `PetController`, a w podglądach (garderoba, okno zwierzaka) z `Anim/PetActor` jako kwadraty. Bez nowych grafik.
   Do `docs/JAK-DODAC.md` (hasło zwierzaki, obok `PetRigs`): „oddech zwierzaka: pole `breath` w `Data/PetRigs`”.
7. v3 zmienia tylko siatkę i malowanie (głowa, łuski na łapach, rozdarcia skrzydeł). Szkielet, powieki, `PetRigs` i zrzut
   szkieletu są takie same jak w v2: względem v2 nie ma zmian w Luau.
8. Localization, Definitions, Config, balans: brak zmian.

Odtworzenie: `python tools/pets/build.py dragon --no-preview --out DIR` (wariant B: `DRAGON_VARIANT=b`), zrzut
`DIR/pet_dragon.json` do `tools/anim/rigs/`, `lune run tools/pets/qa_motion.luau pet_dragon fly 2,2.15,2.3,2.45 >
FR/pet_dragon_fly.json` (tak samo `flyfast` i `run`), `python tools/pets/smok_qa.py --out DIR --frames FR`,
`python tools/pets/plansza_smok.py --glb GLB --frames FR [--old GLB --old-name v2] --mode widoki|zblizenie|szczegoly|ruch|kamera|przed_po|ikona --out PNG`.

## Integracja (R15, 2026-12-24)
Model wchodzi pod nazwą `pet_drake` (GLB ten sam, zmienione tylko nazwy), kosmetyk zostaje `pet_dragon`: do importu gra pokazuje starego Smoczka
z jego wpisem `PetRigs`. Stary GLB i zrzut zostają do tego czasu. Punkty 1–3 wyżej opisują pierwszy zamiar (ta sama nazwa).
