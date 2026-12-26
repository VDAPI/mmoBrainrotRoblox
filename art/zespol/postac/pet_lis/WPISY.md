# postac.pet_lis v3: kroki integracji

Nowy model dla istniejącego kosmetyku `pet_fox` („Lisek”). Id, nazwa, cena, bonusy, zasięg w walce i **nazwa modelu** bez zmian.
Pliki: `/mnt/project-files/zespol/postac/R23/pet_lis/` (`v1_warianty.png`, `v3_*`, `v3_v2_obok.png`, w `do_wgrania/` GLB, mapy i instrukcja).

1. **Kod gry: brak zmian.** Szkielet ma te same 36 kości, rodziców i miejsca stawów (przesunięte tylko uszy, szczęka i gałki
   oczu, oś powiek ta sama), więc wpis `pet_fox` w `Data/PetRigs` (`scale` 1.5, siad, ogon, `lids`) pasuje do starego i nowego
   modelu. Nie trzeba nowej nazwy ani `FALLBACK`: do importu działa stary Lisek.
2. `art/pets/pet_fox.glb` i `tools/anim/rigs/pet_fox.json` są już podmienione na gałęzi (testy `petrigs` przechodzą).
3. **Import w Studio:** `do_wgrania/CO-WGRAC-lis.txt`; `sort_imports.luau` zastąpi stary model o tej samej nazwie.
4. **Ikona:** `v3_ikona.png` (512 px, przezroczysta) w miejsce `kosmetyki/pet_fox` w atlasie sklepu (`Data/UiArt`).
5. **Wiki:** `npm run renders`, `npm run icons` i `npm run data` w `wiki/`.
6. Uwaga: Śnieżny Lis ma `FALLBACK` na `pet_fox`, więc bez własnego modelu w Assets nosiłby juki listonosza.
7. Localization, Definitions, Config, balans: brak zmian.

**Rozmiar.** Obie liczby są dobre, w innych jednostkach: `pomiary` podają plik GLB (0,753 x 1,294 x 2,596), gra mnoży go przez
`scale` 1.5 z `Data/PetRigs`: **w grze 1,13 x 1,94 x 3,89 studa** (szer., wys., dł. z kitą). `scale` zostaje bez zmian; dłuższa kita nie
mieści się w teście `petrigs` (długość do 2,6 w pliku).

**v3 wobec v2** (wszystko w `FoxBody`, więc przechodzi na Śnieżnego Lisa): `EYE_FLAT` (płaska gałka i powieka, ciemna kreska tylko
pod okiem: `lash`), kępki w pachwinie i rude udo od środka zamiast szarobiałej kuli, `TIP_TUFTS` (sześć środkowych kępek końcówki kity
w szpic; ciało kity zwęża się i kończy wcześniej: `TAIL_R`, `TAIL_END`) i `TIP_GAP` (ciemniejsze szczeliny; Śnieżny Lis: własny chłodny odcień),
`TAIL_UNDER` (krótsze kępki pod kitą: w siadzie najniżej -0,012 zamiast -0,084 w pliku, czyli -0,02 zamiast -0,13 studa w grze).

## Śnieżny Lis na tym samym ciele (następny krok)
`tools/pets/spec_fox.py` ma dwie klasy: `FoxBody` (ciało, futro, kita, malowanie, bez rynsztunku) i `Fox(FoxBody)` (listonosz).
`spec_snowfox.py`: `class SnowFox(FoxBody)`, `ID = 'pet_snowfox'` i:
- kolory: `BASE`, `BACK`, `LIGHT`, `PALE`, `DARK` (łapy, uszy), `TIP`, `TAIL_TIP`, `LINE`, `INNER`, `SHADE`, `IRIS`; białe łapy =
  `DARK` jasny, białe uszy z tyłu = `EAR_BACK = 0`, smugi od oczu słabsze = `MASK`;
- kryza: `RUFF = True` (trzy rzędy kępek wokół szyi); krótsze uszy i pysk: `EAR_TIP`, `EAR_R`, `NOSE` (oś powiek zależy tylko
  od `GAZE`, zostawić); grubsza kita: `TAIL_R`, `TAIL_ROWS`;
- `gear()`: szalik jak `Fox.kerchief` (`tube` + `cloth` albo `band`), zapinka z `hoop` / `buckle` z materiałem `METAL` (malowanie
  `self.brass`), `under(y, a)` i `neck_free(a)` zdejmują kępki spod rynsztunku, `paint_gear` maluje.
Obecny `spec_snowfox.py` (stary model) dziedziczy teraz wprost po `Quad`; jego wygląd się nie zmienił.
Kryza z `RUFF` i futro bez rynsztunku to zmierzone 6674 trójkąty: zostaje ok. 1300 na szalik i zapinkę (więcej po obniżeniu `TRIS`).

Odtworzenie: `python tools/pets/build.py fox --no-preview --out DIR` (wariant a: `FOX_VARIANT=a`),
`lune run tools/pets/qa_motion.luau pet_fox trot 2,2.08,2.16 > FR/pet_fox_trot.json` (tak samo `walk` z 4. argumentem 1.2, `run`,
`sit 5,6,8`, `stand` także jako `blink`), `python tools/pets/lis_qa.py --out DIR --frames FR` (kopie `*_qa.json`),
`python tools/pets/plansza_lis.py --glb GLB --frames FR --mode widoki|ruch|zblizenie|kamera|przed_po|ikona --out PNG`.
