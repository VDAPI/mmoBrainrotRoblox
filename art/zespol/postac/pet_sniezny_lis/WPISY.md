# postac.pet_sniezny_lis v4: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_s1_snowfox` („Śnieżny Lis”, model `pet_snowfox`). Id, nazwa, cena, bonusy i **nazwa modelu** bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_sniezny_lis/` (`v4_*`, starsze `v1_*`–`v3_*`, w `do_wgrania/` GLB, mapy i instrukcja).

1. **Kod gry: brak zmian.** 36 kości, rodzice i miejsca stawów jak dotąd (przesunięte tylko uszy, szczęka i gałki oczu, oś powiek ta sama),
   więc wpis `pet_snowfox` w `Data/PetRigs` (`scale` 1.5, siad, ogon, `lids`) pasuje do starego i nowego modelu.
2. `art/pets/pet_snowfox.glb` i `tools/anim/rigs/pet_snowfox.json` są już podmienione na gałęzi.
3. **Import w Studio:** `do_wgrania/CO-WGRAC-sniezny-lis.txt`; `sort_imports.luau` zastąpi stary model o tej samej nazwie.
4. **Ikona:** `v4_ikona.png` (512 px, przezroczysta) w miejsce ikony `pet_s1_snowfox` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
6. Localization, Definitions, Config, balans: brak zmian.

**Rozmiar** w grze (plik razy 1,5): 1,28 x 1,78 x 3,90 studa (szer. z kryzą i końcem szalika, wys., dł. z kitą). Trójkąty: 7427.

**v4 wobec v3** (tylko `spec_snowfox.py`, Lisek bez zmian): ostatnia trzecia kity w wąskich, gęstych kępkach (szer. 0,135-0,2 zamiast 0,27-0,33),
które kładą się na grubszym końcu ogona (`TAIL_ROWS`, `TAIL_R`, `TIP_TUFTS`), przerwy i nasady jaśniejsze; koniec szalika szerszy o 30% (`END_W`),
jeden kremowy pas z niebieskim po obu stronach (`BANDS`); grzbiet i nasada kity 17% w stronę chłodnego błękitu (`COOL`, `COOL_K`), koniec kity biały.
`plansza_lis.py --mode snieg`: kamera gracza na śniegu, 1:1 i wycinki x4 (`v4_snieg_kamera_gracza.png`).

**v3 wobec v2** (wszystko w `spec_snowfox.py`, Lisek bez zmian): szalik jaśniejszy, na wolnym końcu dwa kremowe pasy po 0,15 studa zamiast
wzoru, frędzle prawie białe (`WOOL`, `BANDS`); koniec leży na grzbiecie i opada na lewy bok (`LIE`, `lying`; 0,02-0,034 studa nad skórą w ruchu),
kępki pod nim wycięte (`blade`); kita: 44 szerokie kępki w rzędach zamiast 66, koniec biały; cienie futra -35% (`CALM`), normalne kępek
zbliżone do skóry (`SOFT`: GLB ma własne normalne, import w Studio ma ich nie przeliczać); kępki na policzkach i z tyłu łap; pętla przy szyi
(wewnętrzna połowa wałka celowo w sierści: `plyty_przebite` 83/448 w pomiarach); skóra przy oczach rozłożona osobno w UV (`own_uv`).

**Narzędzia:** `spec_snowfox.py` = `SnowFox(FoxBody)`; w `spec_fox.py` rzędy kryzy wydzielone do metody `ruff()` (działa tylko przy `RUFF = True`),
Lisek zbudowany ponownie przy v3 ma te same położenia wierzchołków i trójkąty co w `art/pets/pet_fox.glb`. `lis_qa.py`: `LIS_QA=snowfox`. `plansza_lis.py`: podpisy i kadry
szalika przy `--model pet_snowfox`. Koniec szalika nie ma własnej kości (kontrakt szkieletu): idzie za grzbietem, nie faluje sam.

Odtworzenie: `python tools/pets/build.py snowfox --no-preview --out DIR` (drugi pomysł z v1: `SNOWFOX_VARIANT=b`), klatki z `qa_motion.luau` jak u Liska.
