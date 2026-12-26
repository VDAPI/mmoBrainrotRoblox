# postac.dama_dworu: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_dama_dworu.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/dama_dworu.py --variant v3`, `dama_dworu_malowanie.py` (malowanie), `dama_dworu_kit.py`
(sylwetka kobiety, pozy, włosy, broń, para). Części geometrii i malowania importowane ze `szlachcic.py`, `gwiezdna_suknia*.py`,
`wladca_nocy*.py`, `uczen_akademii*.py`: ich zmiana zmienia ten strój.

## Wersje
- v1a: pełny okrągły wachlarz koronki, szmaragdowy bret. v1b: dwie muszle koronki z niskim środkiem, szampański bret (wybrany: z kamery
  gracza najmocniejszy kształt, niski środek przepuszcza upięcia i kitki). v2: v1b dopracowany.
- v3 (po krytyku): kontrafałda między nogami jest wymodelowana (9 kolumn, wspólna lamówka dołu, dół w łuku, do 26 % ciemniej w głębi);
  bret przechodzi z uda na udo na prawie całej szerokości, więc unosi się bez załamania; róża 10 % wyżej i 10 % mniejsza; rękawiczki
  z palcami i kciukiem, gładka jasna skórka; otwory koronki ciemne; w siodle przód opada za kolanami.

## Import (Roblox)
- Wpis `OUTFITS` w `tools/postac/roblox_b.py` (kształt i eksport sprawdzone z `origin/main` 2026-12-25; `roblox_b.py` i `roblox_k.py`
  zapisują wszystkie pliki FBX):
```python
    "dama_dworu": {
        "glb": "v3_dama_dworu.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L6_Buty", "L2_Suknia", "L3_Rekawy", "L5_Pas"],
        "fit": "strict",
        "rigid": ["L4_Kolnierz"],
        "hair": "all",
    },
```
- Punkty poza klatką: kobieta (`roblox_k.py`, k3) 0; ciało B 1 punkt rękawów (0,037).
- Warstwy: `L1_Spodnia` 1376, `L2_Suknia` 3560, `L3_Rekawy` 1648, `L4_Kolnierz` 1884, `L5_Pas` 1031, `L6_Buty` 1580. Razem 11079 (limit 11700).
- Sztywna (`rigid`): `L4_Kolnierz` (tylko `UpperTorso`). Luźnych (`loose`) brak.
- Kołysanie (`swing`): brak zawiasów i brak kości peleryny. Suknia, spodnia spódnica i bret idą tylko za kośćmi R15 (biodra, uda, łydki).
- Bez `cage_skip` i bez wycinania „box”. Atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- `src/shared/Data/Cosmetics.luau`: `BODY.outfit_b_dama_dworu = "f"`, `PAIRS.outfit_b_szlachcic = "outfit_b_dama_dworu"` (zakup jednego daje
  oba), wpis `sheetOutfit` z tymi samymi kolorami co `outfit_b_szlachcic` i ostatnim argumentem `"dama_dworu"`.

## Fryzury kobiece (sprawdzone wszystkie 12, `v3_wlosy.png`)
- Dobre: `hair_k_chignon`, `hair_k_crown`, `hair_k_bob`, `hair_k_pixie`, `hair_k_lowpony`, `hair_k_highpony`, `hair_k_halfup`
  (pasma schodzą środkiem, zasłaniają broszę), `hair_k_sidebraid`, `hair_k_twinbraids` (nasada warkocza styka się z dołem muszli od tyłu).
- Zamiana: `hair_k_curls` -> `hair_k_crown` (loki przechodzą przez koronkę), `hair_k_waves` -> `hair_k_chignon`, `hair_k_fringe` -> `hair_k_chignon`
  (długie proste włosy przecinają dół obu muszli).
- `HeadB.OUTFIT_STYLES` ma dziś tylko `only` / `never` (chowa fryzurę, a tu nie ma nakrycia głowy); potrzebna reguła zamiany jak przy `zelazna_pani`:
  `dama_dworu = { swap = { hair_k_curls = "hair_k_crown", hair_k_waves = "hair_k_chignon", hair_k_fringe = "hair_k_chignon" } }`.

## Barwienia
- `v3_maska.png` (biały = kolor główny): szmaragd stanu, sukni, buf, kontrafałdy, listków i lamówek. Róża, szampański jedwab, koronka,
  złoto i skóra bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #285A48) * m`.
- `Data/OutfitDyes.cloth`: `dama_dworu = "#20483A"` (średnia z atlasu pod maską; ostateczną wartość drukuje `barwniki.py`).

## Świecenie
- Brak (bez Neon i PointLight).

## Nazwy
- `cosmetic.outfit_b_dama_dworu`: pl „Dama Dworu”, en „Lady of the Court”.
- `cosmetic.outfit_b_dama_dworu.sign`: pl „Koronkowy kołnierz jak dwie muszle i róża rodu na plecach.”, en „A lace collar like two shells, the house's rose on the back.”
- Każda klasa, kobieta, para dla `outfit_b_szlachcic`.

## Inne
- `docs/zespol/postac/KARTA.md`: `postac.dama_dworu` | modelarz-postaci | `tools/postac/stroje/dama_dworu.py`;
  `zespol/postac/dama_dworu-v1` | v3 | podpis: dwie muszle koronki na złotych drutach, szampański bret Watteau z różą rodu pod koroną | do krytyka.
- Broń (`v3_bron.png`, bryły zastępcze): miecz, kostur, buzdygan i łuk leżą na brecie i nie przecinają kołnierza, zasłaniają część róży.
- Siodło: tył bretu wchodzi w grzbiet wierzchowca (dolna część róży znika).
- Znane słabości: w biegu bret unosi się skosem nad cofniętą nogą (róża cała, ale pochylona); ażur koronki jest malowany, nie wycięty;
  dłoń od tyłu (wąski bok) jest gładka.
- Obrazy `v1a_*` i `v1b_*` to próby kierunku, `v2_*` to wersja sprzed krytyka.
