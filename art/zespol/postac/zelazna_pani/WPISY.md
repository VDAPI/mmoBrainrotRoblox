# postac.zelazna_pani: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_zelazna_pani.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/zelazna_pani.py --variant v2`, `zelazna_pani_paint.py` (malowanie), `zelazna_pani_kit.py`
(sylwetka kobiety, głowa, włosy). Część geometrii i malowania importowana z `pan_choragwi.py`, `wladca_nocy*.py`,
`uczen_akademii*.py`, `wedrowiec.py`, `zelazny_lord_*.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: pełny wachlarz równych płatków dookoła karku. v1b: „brama”, dwa skrzydła płatków i niski środek.
- Wybrano v1b: z kamery gracza daje literę V po obu stronach głowy, a v1a czyta się jak zwykła szara obręcz; niski środek
  przepuszcza upięcia i kitkę.
- v2: skrzydła szersze o ok. 0,2 studa, mosiężny brzeg każdego płatka (stal zlewała się z brukiem), niższy środek na włosy,
  spokojniejszy welwet, większa wieża, luz dla karwaszy.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spod` 910, `L2_Plyta` 2360, `L3_Spodnica` 1528, `L4_Peleryna` 1436, `L5_Kolnierz` 1456, `L6_Nogi` 2180, `L7_Ozdoby` 1178, `L8_Diadem` 490. Razem 11538 (limit 11700).
- Warstwa luźna (`loose`): `L4_Peleryna` (kości `Cape1`..`Cape3` na `UpperTorso`).
- Sztywne (`rigid`): `L5_Kolnierz` (tylko `UpperTorso`), `L8_Diadem` (tylko `Head`).
- `L7_Ozdoby` obejmuje pas, klucze, pieczęć, sztylet, tarczkę na lewym karwaszu i łańcuch.
- Broń: miecz dwuręczny 4,6 studa na plecach leży na pelerynie i mija skrzydła kołnierza (`v2_wlosy.png`, dolny rząd). Dłonie wolne.

## Fryzury kobiece
- Działają: `hair_k_crown` (0 przecięć), `hair_k_bob` (10 trójkątów końcówek w płatku, niewidoczne), `hair_k_highpony`
  (kitka przechodzi nad niskim środkiem, 36 trójkątów w środkowych płatkach).
- Kolidują z kołnierzem: `hair_k_waves` (374 trójkątów w płatkach, włosy zakrywają pół kołnierza) i `hair_k_halfup` (188; z tyłu
  wygląda na włosy przełożone przez kołnierz, z boku kosmyki przecinają płatki). Propozycja: zablokować „fale” do tego stroju
  (`OUTFIT_STYLES` w `HeadB`), półupięcie do decyzji.
- Diadem jest częścią stroju i leży na włosach; nie ukrywać fryzur.

## Barwienia
- `v2_maska.png` (biały = kolor główny): welwet peleryny, pikowane rękawy, wypustka spódnicy. Herb, stal, mosiądz, skóra bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #4B1420) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Żelazna Pani”, en „Iron Lady”. Klasa Wojownik, kobieta, para dla `zelazny_lord`.
- `docs/zespol/postac/KARTA.md`: `postac.zelazna_pani` | modelarz-postaci | `tools/postac/stroje/zelazna_pani.py`;
  `zespol/postac/zelazna_pani-v1` | v2 | podpis: kołnierz-brama z kutych płatków z mosiężnym brzegiem, peleryna w kolorze
  zakrzepłego wina z wieżą pod koroną Lorda | do krytyka.
- Znane styki na kobiecie w spoczynku: rękawice i karwasze dotykają folg, pasa i bocznej taszki (na k3 ręce wiszą bliżej bioder). W ciało nic nie
  wchodzi; sprawdzić w animacji postoju w Studio.
- Obrazy `v1a_*` i `v1b_*` to próby kierunku, sprzed ostatnich poprawek wspólnych części.
