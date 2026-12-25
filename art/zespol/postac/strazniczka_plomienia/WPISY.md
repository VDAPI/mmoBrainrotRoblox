# postac.strazniczka_plomienia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_strazniczka_plomienia.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`),
pliki w `/mnt/project-files/zespol/postac/K02/strazniczka_plomienia/`.
Źródło: `tools/postac/stroje/strazniczka_plomienia.py --variant v2`, `strazniczka_plomienia_malowanie.py`,
`strazniczka_plomienia_wlosy.py`. Część geometrii i malowania jest importowana z `gwiezdna_suknia*`, `uczen_akademii*` i
`zelazny_lord_kit.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: płaszcz spada wolno od karku do ziemi. v1b: płaszcz przewiązany pasem, dół cięty w języki, płomienie odgięte do tyłu.
- Wybrany v1a: pas w v1b przecina przejście karmin, rdza, bursztyn (czyli podpis) i zbliża sylwetkę do Gwiezdnej Sukni.
- Obrazy `v1a_*` i `v1b_*` zrobiono na końcu, ze wszystkimi poprawkami, więc `v1a` pokazuje ten sam kształt co `v2`.
- v2: płomienie większe i niżej osadzone, spokojniejsze barwy, płomyki diademu tylko z przodu (bez aureoli), kadzielnica przed
  dłonią, spódnica zamknięta z tyłu, boki pasa bez prześwitów, 0 punktów stroju w ciele.

## Import (Roblox)
- Sylwetka kobieca: `roblox_k.py` z tego GLB (skinowane na ciele B; bez `cage_skip` i bez wycinania „box”). GLB zawiera części
  poglądowe `Body_*`: nie importować.
- Wspólny atlas 1024 + normal 1024 + MR 512. Trójkąty: `L1_Spodnie` 520, `L2_Suknia` 1996, `L3_Spodnica` 2000,
  `L4_Plaszcz` 2336, `L5_Czary` 846, `L5_Napiersnik` 672, `L5_Pas` 1620, `L6_Buty` 1184, `L7_Diadem` 397. Razem 11 571 (limit 11 700).
- Sztywne: `L5_Czary` na `UpperTorso`, `L7_Diadem` na `Head`. Reszta warstwowa.
- Warstwa luźna (`loose`): `L4_Plaszcz`. Kości `Cape1`..`Cape3` idą na `UpperTorso`; na tych samych kościach jest tył
  `L3_Spodnica`, więc przepiąć trzeba obie warstwy, inaczej spódnica odejdzie od płaszcza.
- Bez ClothSway płaszcz jest sztywną płachtą: w biegu może w niego wejść noga wykopana do tyłu.

## Włosy i broń
- Obejrzane z 12 fryzurami `hair_k_*` (`v2_wlosy.png`, liczby w `v2_wlosy.json`). Czysto na strój: crown, highpony, bob,
  lowpony, chignon, pixie; waves dotyka czar śladowo. Obręcz diademu celowo chowa się końcami we włosach.
- Koliduje: `hair_k_curls` (loki wchodzą w czary i kołnierz). Przecięcia widoczne z bliska: `hair_k_halfup`, `hair_k_fringe`,
  `hair_k_sidebraid`, `hair_k_twinbraids`.
- Kostur na plecach i miecz w dłoni mieszczą się w spoczynku (ostatnie dwa pola `v2_wlosy.png`). Uniesiony w biegu płaszcz może
  dotknąć kostura.

## Barwienia
- `v2_maska.png` (biały = kolor główny): płaszcz. Płaszcz jest gradientem, więc barwnik ma mnożyć jasność, nie zastępować jej:
  `atlas * (1 - m) + szarosc(atlas) / szarosc(#A2442F) * nowy * m`.

## Świecenie
- Brak (bez Neon i PointLight): płomienie są z kutego brązu.

## Inne
- Localization: pl „Strażniczka Płomienia”, en „Keeper of the Flame”. Klasa: Kapłan, strój kobiecy. Cena do ustalenia.
- `docs/zespol/postac/KARTA.md`: `postac.strazniczka_plomienia` | modelarz-postaci | `tools/postac/stroje/strazniczka_plomienia.py`;
  `zespol/postac/strazniczka_plomienia-v1` | v2 | podpis: plisowany płaszcz od karminu do bursztynu na brązowych czarach z kutymi
  płomieniami | do krytyka.
