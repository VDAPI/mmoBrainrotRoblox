# postac.pet_ogar v3: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_hound`. Id, cena, bonusy, zasięg, nazwa modelu i `scale` 1.5 bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_ogar/` (`v3_*`, w `do_wgrania/` GLB, mapy i instrukcja).

1. **Już na gałęzi (z `origin/main` wciągniętym):** nazwa pl „Ogar”, dane wiki, `art/pets/pet_hound.glb`,
   `tools/anim/rigs/pet_hound.json` (stary model: `pet_hound_first.json`) oraz kod ruchu:
   - `Data/PetRigs`: `earFly` (uszy lecą w biegu), nowy siad i ogon, `before` z progiem `above`; `Logic/PetMotion.earFly`;
   - `Data/QuadStyles`: styl `hound` (chód psa z nisko niesionym ogonem);
   - `Data/PetModels.FALLBACK`: bez wpisów wilków i szczeniąt, żeby nie nosiły szelek z rogiem; bez własnego modelu mają
     wygląd generowany (wilk we własnych kolorach);
   - testy w `petrigs.spec` i `petmesh.spec`.
2. **Stary model przed importem:** `PetRigs.fit` poznaje go po ogonie w górze i zostawia mu dawny ruch (uszy też lecą).
3. **Import w Studio:** `do_wgrania/CO-WGRAC-ogar.txt`.
4. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_hound` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders` i `npm run icons` w `wiki/`.
6. DECYZJE: „2026-12-26 pet_hound: nazwa Ogar zamiast Chart, bo model to pies gończy z węchem, nie chart. Ogon niesiony nisko
   (styl `hound`), bo uniesiony zasłaniał grzbiet w kamerze gracza. Wilki i szczenięta przepustek nie mają już zastępnika
   `pet_hound`: do importu własnych modeli noszą wygląd generowany.”

Odtworzenie: `python tools/pets/build.py hound --no-preview --out DIR`,
`lune run tools/pets/qa_motion.luau pet_hound walk 2,2.2,2.4,2.6 0.95` (`trot` 1.9, `run` 10.7, `sit 5,6,8`, `stand` także jako `blink`),
`python tools/pets/ogar_qa.py --out DIR --frames FR`, `python tools/pets/plansza_ogar.py --glb GLB --frames FR --mode ... --out PNG`.
