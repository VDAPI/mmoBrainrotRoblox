# postac.pet_ogar v2: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_hound`. Id, cena, bonusy, zasięg, nazwa modelu i `scale` 1.5 bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_ogar/` (`v1a_v1b.png`, `v2_*`, w `do_wgrania/` GLB, mapy i instrukcja).

1. **Już na gałęzi:** nazwa pl „Chart” → „Ogar” (en „Hound” zostaje; `cosmetic.pet_hound.short` nie istnieje i nie jest
   potrzebny), dane wiki po `wikidump`, `art/pets/pet_hound.glb`, `tools/anim/rigs/pet_hound.json`.
2. **Uszy w biegu:** `git apply art/zespol/postac/pet_ogar/integracja.patch`: pole `earFly` w `Data/PetRigs` (tylko
   `pet_hound`), funkcja `earFly` w `Logic/PetMotion`, test w `petrigs.spec`. Bez łatki model działa, ale uszy w biegu wiszą
   sztywno przy głowie (rendery ruchu są z łatką). Stary model też ją przyjmie: ma te same kości uszu.
3. Szkielet: te same 36 kości i miejsca stawów; przesunięte tylko uszy, szczęka i gałki oczu (oś powiek ta sama), więc
   siad, ogon i `lids` w `Data/PetRigs` zostają.
4. **Import w Studio:** `do_wgrania/CO-WGRAC-ogar.txt`.
5. **Ikona:** `v2_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_hound` w atlasie sklepu (`Data/UiArt`).
6. **Wiki:** `npm run renders` i `npm run icons` w `wiki/`.
7. Uwaga: 2 wilki i 2 szczenięta z przepustek mają `FALLBACK` na `pet_hound`; bez własnych modeli w Assets nosiłyby szelki z rogiem.
8. „Chart” zostało w starych dokumentach (`docs/PROGRESS.md`, `docs/zespol/pety/R02/LICZBY.md`): historia, nie ruszałem.
   DECYZJE: „2026-12-26 pet_hound: nazwa Ogar zamiast Chart, bo model to pies gończy z węchem, nie chart”.

Odtworzenie: `python tools/pets/build.py hound --no-preview --out DIR` (wariant a: `HOUND_VARIANT=a`),
`lune run tools/pets/qa_motion.luau pet_hound walk 2,2.2,2.4,2.6 0.95` (`trot` 1.9, `run` 10.7, `sit 5,6,8`, `stand` także jako `blink`),
`python tools/pets/ogar_qa.py --out DIR --frames FR`, `python tools/pets/plansza_ogar.py --glb GLB --frames FR --mode ... --out PNG`.
