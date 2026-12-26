# postac.pet_kot v3: kroki integracji

Model: `art/pets/pet_cat.glb` (ten sam `pet_cat`, nazwa „Kotek”, cena, bonusy, `scale = 1.4`, te same nazwy 36 kości).

1. **Kod jest już na tej gałęzi** (łatki z v2 nie nakładać): `Data/PetRigs` (`cat()`, `FIRST_CAT`, pole `before`,
   `PetRigs.fit`), `Data/QuadStyles` (styl `housecat`), `Logic/PetMotion.new` (bierze rig z `PetRigs.fit`),
   `tests/petrigs.spec`, zrzuty szkieletów `tools/anim/rigs/pet_cat.json` (nowy) i `pet_cat_first.json` (stary).
2. **Import może przyjść później niż kod.** Gdy w `Assets.Pets` leży jeszcze stary kot, `PetRigs.fit` poznaje go po
   szkielecie (koniec ogona niżej niż 2 wysokości bioder) i daje mu dawny rig i styl `canine`: rusza się dokładnie jak
   dziś. Po wgraniu nowego modelu nowy ruch włącza się sam. Po imporcie `FIRST_CAT`, `before` i zrzut można usunąć.
3. **Import:** `do_wgrania/pet_cat.glb` przez Import 3D (Rig Type Custom) do `ReplicatedStorage.Assets.Pets`, w miejsce
   starego `pet_cat` (ma zostać jeden).
4. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_cat` w atlasie sklepu, razem z importem.
5. **Wiki:** `wikidump --check` aktualny; po imporcie `npm run renders` w `wiki/`.
6. Localization, Definitions, Config, balans: bez zmian.
7. **DECYZJE (propozycja wpisu):** pet_cat v3 (wiedźmi kot) ma styl ruchu `housecat`; stary model pod tą samą nazwą
   zachowuje dawny ruch przez `PetRigs.fit`, dopóki nie zostanie podmieniony.

Odtworzenie: `python tools/pets/build.py cat --out DIR`, pomiary `tools/pets/kot_qa.py`, plansze `tools/pets/plansza_kot.py`
(klatki z `tools/pets/qa_motion.luau pet_cat ...`, prędkość = studs/s podzielone przez 1,4).
