# postac.dama_dworu: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_dama_dworu.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/dama_dworu.py --variant v2`, `dama_dworu_malowanie.py` (malowanie), `dama_dworu_kit.py`
(sylwetka kobiety, pozy, włosy, broń, para). Części geometrii i malowania importowane ze `szlachcic.py`, `gwiezdna_suknia*.py`,
`wladca_nocy*.py`, `uczen_akademii*.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: pełny okrągły wachlarz koronki, szmaragdowy bret z różą w szampanie. v1b: dwie muszle koronki z niskim środkiem, szampański bret.
- Wybrano v1b: jasny, rozszerzany bret na zielonej sukni jest z kamery gracza najmocniejszym kształtem i nie myli się z zielonymi
  pelerynami, a niski środek przepuszcza upięcia i kitki.
- v2: róża w granacie, większa i wyżej (na biodrach, mniej się rozciąga w kroku), korona nad nią; obszycia, pas z emalii i pereł,
  książeczka, wachlarz, pomander; środek spodniej spódnicy to odwrócona kontrafałda w kolorze sukni (w kroku tworzy bok sukni między nogami).

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spodnia` 1376, `L2_Suknia` 3368, `L3_Rekawy` 1648, `L4_Kolnierz` 1884, `L5_Pas` 1031, `L6_Buty` 1420. Razem 10727 (limit 11700).
- Sztywna (`rigid`): `L4_Kolnierz` (tylko `UpperTorso`).
- Warstw luźnych (`loose`) i kości peleryny brak: suknia, spodnia spódnica i bret idą za udami na jednym wspólnym zestawie wag.

## Fryzury kobiece (sprawdzone wszystkie 12, `v2_wlosy.png`)
- Dobre: `hair_k_chignon`, `hair_k_crown`, `hair_k_bob`, `hair_k_pixie`, `hair_k_lowpony`, `hair_k_highpony`, `hair_k_halfup`
  (pasma schodzą środkiem, zasłaniają broszę), `hair_k_sidebraid`, `hair_k_twinbraids` (nasada warkocza styka się z dołem muszli od tyłu).
- Zamiana na upięcie przy tym stroju: `hair_k_curls` (loki przechodzą przez koronkę), `hair_k_waves` i `hair_k_fringe` (długie proste
  włosy przecinają dół obu muszli).
- Reguła zamiany jak przy `zelazna_pani`, np. `dama_dworu = { swap = { hair_k_curls = "hair_k_crown", hair_k_waves = "hair_k_chignon", hair_k_fringe = "hair_k_chignon" } }`.

## Barwienia
- `v2_maska.png` (biały = kolor główny): szmaragd stanu, sukni, buf, kontrafałdy, listków i lamówek. Róża, szampański jedwab, koronka,
  złoto i skóra bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #285A48) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Dama Dworu”, en „Lady of the Court”. Każda klasa, kobieta, para dla `outfit_b_szlachcic` (zakup jednego daje oba).
- `docs/zespol/postac/KARTA.md`: `postac.dama_dworu` | modelarz-postaci | `tools/postac/stroje/dama_dworu.py`;
  `zespol/postac/dama_dworu-v1` | v2 | podpis: dwie muszle koronki na złotych drutach, szampański bret Watteau z różą rodu pod koroną | do krytyka.
- Broń (`v2_bron.png`, bryły zastępcze): miecz, kostur, buzdygan i łuk leżą na brecie i nie przecinają kołnierza, zasłaniają część róży.
- Siodło: spódnica rozkłada się na boki; tył bretu wchodzi w grzbiet wierzchowca (dolna połowa róży znika), przód leży jak półka nad kolanami.
- Znane słabości: w biegu bret łamie się na środku nad cofniętą nogą i traci część róży; między nogami jest prosta ściana materiału;
  rękawiczki bez palców; ażur koronki jest malowany, nie wycięty.
- Obrazy `v1a_*` i `v1b_*` to próby kierunku, sprzed poprawek v2.
