# postac.pet_sowa v3: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_owl` („Sowa”). Id, nazwa, cena, bonusy, zasięg w walce i nazwa modelu bez zmian.

1. **Kod gry: brak zmian.** Te same 20 kości i rodzice, ta sama oś i kąt powiek (0.99, 0.139, 125 stopni), `scale` 1.5, więc
   wpis `pet_owl` w `Data/PetRigs` pasuje do starego i nowego modelu. Miejsca stawów są nowe (ptak ma inne proporcje).
2. `art/pets/pet_owl.glb` i `tools/anim/rigs/pet_owl.json` są podmienione na gałęzi.
3. **Import w Studio:** `do_wgrania/CO-WGRAC-sowa.txt`. Do importu działa stara Sowa.
4. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_owl` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
6. Localization, Definitions, Config, balans: brak zmian.

Zmiany v3 wobec v2 (kości i rodzice identyczne z v2): pędzle uszu rozchylone o 12 stopni, szersze u nasady, jasne z tyłu; szersze
barki i pierś; gęstszy kark z piórami różnej długości; bez obrączki na nodze; odznaka na plecach większa o 40%; kremowy pas przez grzbiet.
Nocna Sowa po przebudowie jest bajt w bajt taka sama (wierzchołki, wagi, tekstury).

Uwaga: `tools/pets/spec_owl.py` dziedziczy po `spec_nightowl.py` (siatka pióra, skórowanie). Zmiana tych funkcji w Nocnej Sowie
zmienia też Sowę.

Odtworzenie: `python tools/pets/build.py owl --no-preview --out DIR`,
`lune run tools/pets/qa_motion.luau pet_owl fly 1,1.13,1.26,1.39 > FR/pet_owl_fly.json` (tak samo `flyfast`),
`python tools/pets/sowa_qa.py --pet owl --out DIR --frames FR`,
`python tools/pets/plansza_puchacz.py --glb GLB --frames FR --mode widoki|ruch|zblizenie|kamera|przed_po|ikona --out PNG`.
