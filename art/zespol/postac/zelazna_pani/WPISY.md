# postac.zelazna_pani: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_zelazna_pani.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/zelazna_pani.py --variant v3`, `zelazna_pani_paint.py` (malowanie), `zelazna_pani_kit.py`
(sylwetka kobiety, głowa, włosy). Część geometrii i malowania importowana z `pan_choragwi.py`, `wladca_nocy*.py`,
`uczen_akademii*.py`, `wedrowiec.py`, `zelazny_lord_*.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: pełny wachlarz równych płatków dookoła karku. v1b: „brama”, dwa skrzydła płatków i niski środek.
- Wybrano v1b: z kamery gracza daje literę V po obu stronach głowy, a v1a czyta się jak zwykła szara obręcz; niski środek
  przepuszcza upięcia i kitkę.
- v2: skrzydła szersze o ok. 0,2 studa, mosiężny brzeg każdego płatka (stal zlewała się z brukiem), niższy środek na włosy,
  spokojniejszy welwet, większa wieża, luz dla karwaszy.
- v3 (po krytyku): środek kołnierza szerszy o 0,37 studa, dwa najwyższe płatki obrócone o 16 stopni do kamery; talia (dół napierśnika
  i pas węższe o 8-10 %, naramienniki o 14 %); dłonie nie dotykają pasa, folg ani taszek; diadem leży na włosach; wieża ciemniejsza,
  haftowana, z koroną na blankach; peleryna zgina się jednym łukiem, dół w łuk.
- Kod zawiera tylko ostatnią wersję; v1a, v1b i v2 są w historii gita.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spod` 910, `L2_Plyta` 2360, `L3_Spodnica` 1528, `L4_Peleryna` 1436, `L5_Kolnierz` 1312, `L6_Nogi` 2180, `L7_Ozdoby` 1178, `L8_Diadem` 510. Razem 11414 (limit 11700).
- Warstwa luźna (`loose`): `L4_Peleryna` (kości `Cape1`..`Cape3` na `UpperTorso`, wagi w długich przejściach). Rendery biegu: łącznie 47 stopni (v2: 62); w grze
  wychył ogranicza `Config` `Cloth`.
- Sztywne (`rigid`): `L5_Kolnierz` (tylko `UpperTorso`), `L8_Diadem` (tylko `Head`).
- `L7_Ozdoby` obejmuje pas, klucze, pieczęć, sztylet, tarczkę na lewym karwaszu i łańcuch.
- Broń: miecz dwuręczny 4,6 studa na plecach leży na pelerynie i mija skrzydła kołnierza (`v3_wlosy.png`, dolny rząd). Dłonie wolne.

## Fryzury kobiece (sprawdzone wszystkie 12, `v3_wlosy.png`)
- Bez widocznych przecięć: `hair_k_crown`, `hair_k_bob`, `hair_k_chignon`, `hair_k_pixie`, `hair_k_lowpony`, `hair_k_highpony`, `hair_k_halfup`
  (włosy spływają środkiem na pelerynę, styki z niskimi płatkami są pod włosami), `hair_k_fringe` (tak samo), `hair_k_sidebraid`,
  `hair_k_twinbraids` (warkocze wychodzą z przodu przed klamry).
- Zamiana na upięcie (`hair_k_chignon` albo `hair_k_crown`) przy tym stroju: `hair_k_waves` (brzeg fal wchodzi
  w wysoki płatek) i `hair_k_curls` (opaska kołnierza prześwituje między lokami).
- Uwaga do kodu: `HeadB.OUTFIT_STYLES` (`never`) dziś tylko ukrywa fryzurę, a pod diademem byłoby widać łysą głowę; potrzebna reguła
  zamiany, np. `zelazna_pani = { swap = { hair_k_waves = "hair_k_chignon", hair_k_curls = "hair_k_crown" } }`.
- Diadem jest częścią stroju i leży na włosach; nie ukrywać fryzur.

## Barwienia
- `v3_maska.png` (biały = kolor główny): welwet peleryny, pikowane rękawy, wypustka spódnicy. Herb, stal, mosiądz, skóra bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #4B1420) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Żelazna Pani”, en „Iron Lady”. Klasa Wojownik, kobieta, para dla `zelazny_lord`.
- `docs/zespol/postac/KARTA.md`: `postac.zelazna_pani` | modelarz-postaci | `tools/postac/stroje/zelazna_pani.py`;
  `zespol/postac/zelazna_pani-v1` | v3 | podpis: kołnierz-brama z kutych płatków z mosiężnym brzegiem, peleryna w kolorze
  zakrzepłego wina z wieżą pod koroną Lorda | do krytyka.
- Znane styki na kobiecie: szyna spódnicy pod boczną taszką (3-8 par, zakryte), w biegu folga z nogawicą i nagolenica z tyłem spódnicy
  (po 8 par). Dłonie i karwasze w spoczynku: 0 par. W ciało nic nie wchodzi.
- Obrazy `v1a_*` i `v1b_*` to próby kierunku, sprzed ostatnich poprawek wspólnych części.
