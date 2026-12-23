# postac.gwiezdny_mag: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_gwiezdny_mag.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/gwiezdny_mag.py --variant v2`, `gwiezdny_mag_haft.py`, `gwiezdny_mag_kit.py` (część geometrii
i malowania importowana z `uczen_akademii*`, `wedrowiec.py`, `zelazny_lord_paint.py`: ich zmiana zmienia ten strój).
Zastępuje skórkę `outfit_lc_wizard_star` (id bez zmian).

## Wybór wariantu
- v1a (czub złamany i opadający na bok, tył ronda podwinięty, kołnierz w gwiezdne rogi) wybrany zamiast v1b (główka
  zgnieciona w harmonijkę, czub zawinięty do przodu, rondo podpięte z prawej, okrągły kołnierz). Czub v1b nie jest widoczny
  zza pleców, a niski tył ronda wchodzi w broń.
- v2: główka wyższa, czub dalej od ronda, większe gwiazdy, rondo podwinięte też z tyłu po lewej (miejsce na kostur), zero
  przebić ciała, mniej przecięć warstw.

## Import (Roblox)
- Kości R15 (bez dodatkowych), wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*`
  (bez głowy): nie importować.
- Warstwowe: `L1_Spodnia` 936 tr., `L2_Szata` 3520, `L3_Kolnierz` 1882, `L5_Pas` 1764, `L6_Buty` 892.
  Razem z kapeluszem 10479 (limit 12000). Peleryny brak.
- **`L7_Kapelusz` (1485, limit 1500) jest sztywną ozdobą głowy**: Accessory na `HatAttachment`, wagi tylko `Head`.
- **Włosy**: kapelusz chowa wszystko nad rondem. Widoczne zostają krótkie włosy na bokach i karku, do ok. 0,06 studa od
  głowy; długie i odstające fryzury ukryć. Ukryć inne ozdoby głowy; ozdoby twarzy mogą zostać.
- Warstwa luźna (`loose` w `tools/postac/roblox_b.py`): `L2_Szata` (poły rozcięte z przodu idą każda ze swoją nogą).
- `L5_Pas`: astrolabium, zwój i sakiewka mają stałe wagi w miejscu zawieszenia.
- Broń na plecach: kostur, topór i buzdygan nie dotykają kapelusza ani zwoju, gdy oś broni leży co najmniej 0,94 studa za
  środkiem ciała (spoczynek). Bliżej kostur wejdzie w rondo. W biegu poła szaty odchyla się do 1,4 studa, więc dół kostura
  może ją przeciąć. Podgląd: `v2_wlosy_bron.png`.
- `v2_suwaki.png` to rozciągnięcie siatki w Blenderze, nie klatka Roblox: sprawdzić w Studio.

## Barwienia
- `v2_maska.png` (biały = kolor główny): granatowa wełna szaty, rękawów i kołnierza oraz filc kapelusza. Haft, łaty,
  szarfa, tunika i skóra bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #2D344F) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa w katalogu bez zmian: pl „Gwiezdny Mag”, en „Star Mage”.
- Cena: brief podaje 600, a wpis w `src/shared/Data/Cosmetics.luau` ma liczbę 1300. Do rozstrzygnięcia przy integracji.
- `docs/zespol/postac/KARTA.md`: `postac.gwiezdny_mag` | modelarz-postaci | `tools/postac/stroje/gwiezdny_mag.py`;
  `zespol/postac/gwiezdny_mag-v1` | v2 | – | do krytyka.

## v3 (szlif przy integracji R12, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Szew i gwiazdy z tyłu kapelusza mierzone po powierzchni (nie rozciągają się), fałdy z siatki na tunice i 3 z tyłu szaty, sakiewka
  i astrolabium 0,06 od szaty, wełna #2B345C i filc #293156, tylne rondo 0,1 wyżej. 0 przebić ciała, 10 479 trójkątów (jak v2).
- Włosy: `hood`, `hair = "low"` (tylko pod rondem na nowej głowie). Maska: `v3_maska.png`; baza barwienia #2B345C.
- Cena 600 (decyzja z briefu).
