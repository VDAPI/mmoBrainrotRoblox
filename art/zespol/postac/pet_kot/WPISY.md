# postac.pet_kot v2: kroki integracji

Model: `art/pets/pet_cat.glb` (ten sam `pet_cat`, nazwa „Kotek”, cena, bonusy, `scale = 1.4`, te same nazwy 36 kości).

1. **Kod:** `git apply art/zespol/postac/pet_kot/integracja.patch`. Zmienia:
   - `Data/PetRigs`: `pet_cat = cat()` (stopy trzymane na ziemi jak u wilka, siad prosty, ogon układany na ziemi w znak
     zapytania, nowy koniec ogona); powieki i skala bez zmian;
   - `Data/QuadStyles`: styl `housecat` (barki nisko, grzbiet w łuk, miękki krok, fidgety: rozglądanie i przeciąganie z `felid`);
   - `tools/anim/rigs/pet_cat.json` (zrzut nowego szkieletu, czytają go `petrigs.spec` i `petframe.spec`).
2. **Import razem z kodem:** `do_wgrania/pet_cat.glb` przez Import 3D (Rig Type Custom) do `ReplicatedStorage.Assets.Pets`, w
   miejsce starego `pet_cat` (ma zostać jeden). Starego modelu z nowym kodem nie sprawdzałem; w siadzie na pewno będzie miał źle ułożony ogon
   (inna krzywa), dlatego lepiej wgrać oba naraz.
3. **Ikona:** `v2_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_cat` w atlasie sklepu.
4. **Wiki:** po integracji `npm run renders` w `wiki/`.
5. Localization, Definitions, Config, balans: bez zmian.

Odtworzenie: `python tools/pets/build.py cat --out DIR`, pomiary `tools/pets/kot_qa.py`, plansze `tools/pets/plansza_kot.py`
(klatki z `tools/pets/qa_motion.luau pet_cat ...`, prędkość = studs/s podzielone przez 1,4). Odrzucony wariant: `CAT_VARIANT=b`.
