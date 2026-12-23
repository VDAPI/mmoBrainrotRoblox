# postac.gwiezdna_suknia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_gwiezdna_suknia.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/gwiezdna_suknia.py --variant v2`, `gwiezdna_suknia_haft.py` (haft), `gwiezdna_suknia_kit.py`,
`gwiezdna_suknia_wlosy.py` (część geometrii i malowania importowana z `uczen_akademii*`, `wedrowiec.py`,
`zelazny_lord_kit.py`: ich zmiana zmienia ten strój).
Zastępuje skórkę `outfit_lc_rose_starry` (każda klasa, id bez zmian).

## Wybór wariantu
- Obrazy `v1a_*` i `v1b_*` wykonano na końcu ze wszystkimi poprawkami, więc `v1a` pokazuje ten sam kształt co `v2`.
- v1a (symetryczny tren, oba brzegi wywinięte fioletową podszewką i przypięte gwiazdami) wybrany zamiast v1b (tren podpięty
  na prawym biodrze). v1b odsłania z tyłu nogi, ma mniej miejsca na haft u dołu i ściągnięty na skos wzór; z kamery gracza
  podpis (jaśniejący, gwiaździsty dół) jest w nim słabszy.
- v2: krótszy przedni panel (nie wchodzi w but w chodzie), szarfa przylega do pleców, haft bardziej szary i nieregularny,
  bardziej miękki ruch w biegu, dłonie nie wchodzą w tren.

## Import (Roblox)
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Wszystko warstwowe, brak części sztywnych: `L1_Spodnie` 328 tr., `L2_Stanik` 2252, `L3_Spodnica` 1516, `L4_Tren` 2382,
  `L5_Gorset` 2289, `L6_Buty` 1496. Razem 10263 (limit 12000).
- Warstwa luźna (`loose` w `tools/postac/roblox_b.py`): `L4_Tren`. Kości `Cape1`..`Cape3` idą na `UpperTorso` jak w pelerynach.
- Na tych samych kościach są też: tył `L3_Spodnica` (do 51% wagi) oraz kokarda i tył pasa z `L5_Gorset` (do 97%). Przy
  konwersji wszystkie trzy warstwy muszą przepiąć `Cape*` na `UpperTorso`, inaczej pas i kokarda odejdą od trenu.
- Wychylenia trenu sprawdzone w Blenderze (stopnie Cape1 / Cape2 / Cape3): chód 17 / 4 / -8, bieg 37 / 11 / -20, siodło
  31 / 30 / -58, schody w górę 6 / 0 / 0, schody w dół 29 / 27 / -6. Bez ClothSway tren jest sztywną płachtą na tułowiu:
  w biegu może w niego wejść noga wykopana do tyłu, a na schodach w dół koniec trenu może wejść w stopień.
- **Włosy**: 10 z 15 fryzur bez przecięć; bob, long, mane i straight przechodzą przez kryzę i plecy stanika, warkocze
  (twinbraids) tylko śladowo. Wyglądają na opadające za kryzę (`v2_wlosy_bron.png`). Bez ukrywania fryzur.
- Broń na plecach: dolny koniec kostura styka się z trenem już w spoczynku, a w biegu tren może go przeciąć.
- `v2_suwaki.png` to rozciągnięcie siatki w Blenderze, nie klatka Roblox: sprawdzić w Studio.

## Barwienia
- `v2_maska.png` (biały = kolor główny): nocny granat stanika, bufek, spódnicy i trenu. Haft, złoto, krem, gorset i fioletowa
  podszewka bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #2D2F49) * m`.

## Świecenie
- Brak (bez Neon i PointLight); gwiazdy to nić i drut.

## Inne
- Nazwa w katalogu bez zmian: pl „Gwiezdna Suknia”, en „Starry Gown”.
- Cena: brief podaje 600, a wpis w `src/shared/Data/Cosmetics.luau` ma 1300. Do rozstrzygnięcia przy integracji.
- `docs/zespol/postac/KARTA.md`: `postac.gwiezdna_suknia` | modelarz-postaci | `tools/postac/stroje/gwiezdna_suknia.py`;
  `zespol/postac/gwiezdna_suknia-v1` | v2 | – | do krytyka.
