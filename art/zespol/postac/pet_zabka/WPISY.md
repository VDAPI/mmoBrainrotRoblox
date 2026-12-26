# postac.pet_zabka v3 „Bagienny głaz”: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_frog`. Id, nazwa, cena, bonusy i **nazwa modelu** bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_zabka/` (`v3_*`; `v1a_v1b.png` i `v2_*` to historia; w `do_wgrania/` GLB, mapy i instrukcja).

1. **Kod gry: brak zmian.** Te same 22 kości, rodzice, osie powiek i końce łap z `Data/PetRigs` (`lids`, `ground`, `scale` 1.2).
   Nogi stoją o 0,036 (w pliku x1,22) szerzej, bo ciało jest szersze; kąty nóg bez zmian, więc skok jest ten sam.
   Palce tylnych łap krótsze: przy wybiciu wchodzą w ziemię najwyżej 0,03 studa (v2: 0,07).
2. `art/pets/pet_frog.glb` i `tools/anim/rigs/pet_frog.json` są podmienione na gałęzi (testy `petrigs`, `petframe` przechodzą).
3. **Import w Studio:** `do_wgrania/CO-WGRAC-zaba.txt`. Do importu działa stary model.
4. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_frog` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons`, `npm run data` w `wiki/`.
6. Localization, Definitions, Config, balans: brak zmian.
7. Do DECYZJE: żaba bez korony (właściciel, 2026-12-11: „no crown”; obowiązuje). Korona z sitowia z v2 usunięta. Podpis to
   grzbiet: gruby mech, dwa turkusowe grzyby, paproć i otwarta lilia na liściu na prawym barku. Plan `DODATKI.md`
   (`pet_drobne`, p. 3) mówi jeszcze o koronie z sitowia: do poprawienia przy scaleniu.
8. `tools/pets/wolf_qa.py`: jedna linia, zwierzak bez futra nie wywraca pomiarów.

**Rozmiar w grze:** 1,64 x 1,15 x 1,43 studa (szer., wys. z grzybem, dł. z paprocią); 7626 trójkątów; stara 1,53 x 0,85 x 1,21. Szerokość pliku nie może
przekroczyć ok. 1,40, bo `petframe` wymaga, by zwierzak wypełniał podgląd.

**Pomiary:** 296 z 1300 trójkątów mechu leży pod skórą celowo (spód brzegu sięga w skórę, stąd brak szpary); w ruchu bez zmian (do 299).

**Budowa:** tylne nogi to osobne zamknięte bryły (udo, podudzie, stopa) stykające się kulami w stawach: przy rozprostowaniu
o 150 stopni skóra się nie rozciąga i nie ma dziur. Mech = osobna siatka z pola odległości ciała, idzie za skórą pod nim.

Odtworzenie: `python tools/pets/build.py frog --no-preview --out DIR`,
`lune run tools/pets/qa_motion.luau pet_frog hop 2,2.05,...,2.4 > FR/pet_frog_hop.json` (tak samo `run`, `stand`; kopie `*_qa.json`),
`python tools/pets/zabka_qa.py --out DIR --frames FR`, `python tools/pets/plansza_zabka.py --glb GLB --frames FR --mode ... --out PNG`.
