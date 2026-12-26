# postac.pet_zabka v4 „Bagienny głaz”: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_frog`. Id, nazwa, cena, bonusy i **nazwa modelu** bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_zabka/` (`v4_*`; `v1a_v1b.png`, `v2_*` i `v3_*` to historia; w `do_wgrania/` GLB, mapy i instrukcja).

1. **Kod gry: brak zmian.** Te same 22 kości, rodzice, osie powiek i końce łap z `Data/PetRigs` (`lids`, `ground`, `scale` 1.2).
   Nogi stoją o 0,036 (w pliku x1,22) szerzej, bo ciało jest szersze; kąty nóg bez zmian, więc skok jest ten sam.
   Oczy wyżej o 0,03 i szerzej o 0,02 (kości `Lid*` w zrzucie szkieletu); osie powiek bez zmian. Palce wchodzą w ziemię
   najwyżej 0,03 studa (0,025 x 1,2).
2. `art/pets/pet_frog.glb` i `tools/anim/rigs/pet_frog.json` są podmienione na gałęzi (testy `petrigs`, `petframe` przechodzą).
3. **Import w Studio:** `do_wgrania/CO-WGRAC-zaba.txt`. Do importu działa stary model.
4. **Ikona:** `v4_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_frog` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons`, `npm run data` w `wiki/`.
6. Localization, Definitions, Config, balans: brak zmian.
7. Do DECYZJE: żaba bez korony (właściciel, 2026-12-11: „no crown”; obowiązuje). Podpis to grzbiet: 3 kanciaste płyty szarego
   kamienia (38% grzbietu widzianego z góry), mech w szczelinach, dwa niskie turkusowe grzyby z lewej, lilia na prawym barku.
   `DODATKI.md` (`pet_drobne`, p. 3) poprawione na tej gałęzi.
8. `tools/pets/wolf_qa.py`: jedna linia, zwierzak bez futra nie wywraca pomiarów.

**Rozmiar w grze:** 1,64 x 0,90 x 1,37 studa (szer., wys. z grzybem, dł.); 7831 trójkątów (limit 8000); v3 1,64 x 1,15 x 1,43.
Szerokość pliku nie może przekroczyć ok. 1,40, bo `petframe` wymaga, by zwierzak wypełniał podgląd.

**Pomiary:** 596 z 1149 trójkątów mechu styka się ze skórą lub leży pod nią celowo (brzeg mechu wciśnięty w skórę); w ruchu bez zmian.

**Budowa:** tylne nogi to osobne zamknięte bryły (udo, podudzie, stopa) stykające się kulami w stawach: przy rozprostowaniu
o 150 stopni skóra się nie rozciąga i nie ma dziur. Mech = osobna siatka z pola odległości ciała, idzie za skórą pod nim
i schodzi na brzegu do zera. Płyty = fazowane bryły wypukłe, każda sztywna, jedzie na skórze pod sobą.

Odtworzenie: `python tools/pets/build.py frog --no-preview --out DIR`,
`lune run tools/pets/qa_motion.luau pet_frog hop 2,2.05,...,2.4 > FR/pet_frog_hop.json` (tak samo `run`, `stand`; kopie `*_qa.json`),
`python tools/pets/zabka_qa.py --out DIR --frames FR`, `python tools/pets/plansza_zabka.py --glb GLB --frames FR --mode ... --out PNG`.
