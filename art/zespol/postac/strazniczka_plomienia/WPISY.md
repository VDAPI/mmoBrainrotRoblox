# postac.strazniczka_plomienia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_strazniczka_plomienia.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`),
pliki w `/mnt/project-files/zespol/postac/K02/strazniczka_plomienia/`.
Źródło: `tools/postac/stroje/strazniczka_plomienia.py --variant v3`, `strazniczka_plomienia_malowanie.py`,
`strazniczka_plomienia_wlosy.py`. Część geometrii i malowania jest importowana z `gwiezdna_suknia*`, `uczen_akademii*` i
`zelazny_lord_kit.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: płaszcz spada wolno od karku do ziemi. v1b: płaszcz przewiązany pasem, dół cięty w języki, płomienie odgięte do tyłu.
- Wybrany v1a: pas w v1b przecina przejście karmin, rdza, bursztyn (czyli podpis) i zbliża sylwetkę do Gwiezdnej Sukni.
- Obrazy `v1a_*` i `v1b_*` zrobiono na końcu, ze wszystkimi poprawkami, więc `v1a` pokazuje ten sam kształt co `v2`.
- v2: płomienie większe i niżej osadzone, spokojniejsze barwy, płomyki diademu tylko z przodu (bez aureoli), kadzielnica przed
  dłonią, spódnica zamknięta z tyłu, boki pasa bez prześwitów, 0 punktów stroju w ciele.
- v3 (po ocenie 4,0): kołnierz z jedną granią i jasnym brzegiem na promień zamiast „zmiętej folii”, kute płomienie ciemne u nasady
  i jasne na końcach, brzegi spódnicy i płaszcza odsunięte od butów w biegu (dół płaszcza jedną falą), czary 0,07 dalej na
  zewnątrz, węższy pas, żeberka stanika zbiegające się do talii i haftowany pas od kołnierza do klamry, szczypce z węglem
  zamiast krzesiwa, bez łańcucha na karku i bez ciemnych kropek. Kod buduje teraz v3; v2 jest w historii (`a4f128556`).

## Import (Roblox)
- Sylwetka kobieca: `roblox_k.py` z tego GLB (skinowane na ciele B; bez `cage_skip` i bez wycinania „box”). GLB zawiera części
  poglądowe `Body_*`: nie importować.
- Wspólny atlas 1024 + normal 1024 + MR 512. Trójkąty: `L1_Spodnie` 520, `L2_Suknia` 1996, `L3_Spodnica` 2000,
  `L4_Plaszcz` 2336, `L5_Czary` 774, `L5_Napiersnik` 672, `L5_Pas` 1564, `L6_Buty` 1184, `L7_Diadem` 397. Razem 11 443 (limit 11 700).
- Sztywne: `L5_Czary` na `UpperTorso`, `L7_Diadem` na `Head`. Reszta warstwowa.
- Warstwa luźna (`loose`): `L4_Plaszcz`. Kości `Cape1`..`Cape3` idą na `UpperTorso` (`r15()` w `roblox_b.py`); na tych samych
  kościach jest tył `L3_Spodnica`.

## Kołysanie płaszcza i tyłu spódnicy (ClothSway): czego brakuje
Dziś **nie ma ustawienia, które rozkołysze warstwę ubrania**. `ClothController` obraca tylko `Weld` z tagiem `VaelthornCloth`, a
warstwy (`WrapLayer`) nie mają takiego łączenia: zakładane są w pierwszej pętli `placeOutfitB` (`AvatarBuild.luau`), a `swing`
czyta dopiero pętla części z `def.pieces` / `def.rigid`. `loose` w `roblox_b.py` zmienia tylko klatkę nóg i nic nie kołysze.
W grze płaszcz i tył spódnicy stoją więc razem z tułowiem, a rendery biegu (37 st. w tył + zgięcia 11 i -20) pokazują ruch,
którego gra jeszcze nie ma.

Pary przecięć buta z zewnętrzną stroną tkaniny (v3, ciało B, liczone ze skinningu w Blenderze, nie w Studio), gorszy z dwóch kroków biegu, przy samym obrocie wokół `Cape1`:

| Obrót w tył | but × płaszcz, bieg | but × spódnica, bieg | chód (płaszcz / spódnica) |
|---|---|---|---|
| 0 st. (gra dziś) | 40 | 42 | 65 / 57 |
| 18 st. (`amp` 1) | 71 | 64 | 0 / 0 |
| 29 st. | 40 | 58 | 0 / 0 |
| 37 st. | 0 | 27 | 0 / 0 |
| 37 / 11 / -20 st. (rendery) | 0 | 0 | 0 / 0 |

Co ustawić, żeby jedno wychylenie prowadziło obie rzeczy:
1. `tools/postac/roblox_b.py`, `OUTFITS["strazniczka_plomienia"]`: płaszcz jako część sztywna, nie warstwa: usunąć `L4_Plaszcz`
   z `layers` i `loose`, dodać do `rigid`. Tył spódnicy (ścianki z przewagą `Cape1`..`Cape3`) wyciąć z `L3_Spodnica` przez
   `extract` na tych samych kościach; przód zostaje warstwą.
2. Tam samo `"swing": {"Cape1": {"with": ["Cape2", "Cape3"], "amp": 2.0, "most": 0.65}}`. Zawias = głowa `Cape1`, Blender
   (0; 0,45; 0,40). `amp` 2,0 × `Config.Cloth.pitch` 0,32 = 0,64 rad (37 st.) przy 22 studach/s; `most` 0,65 rad to granica.
3. Obie części muszą dostać w `Data/OutfitsB` (i `OutfitsK` dla kobiety) **ten sam `hinge`, `amp` i część `UpperTorso`**.
   `ClothController.add` grupuje po części, stronie i zawiasie (do 0,01), więc wspólny zawias = jedna grupa, jedna faza, jeden
   kąt. Różny zawias to osobne, losowe fazy i rozjazd spódnicy z płaszczem.
4. To daje jedną sztywną płytę (ostatni wiersz tabeli bez zgięć: zostaje 27 par but × spódnica). Zgięcia i odpychanie od nóg
   wymagają kodu: `swingWeld` musi ustawiać `Hem`, `Inner`, `Span` oraz `Segment` i `Fold` (jak w `placeKit`), a typ
   `OutfitsB.Swing` i `swing_lua` pole `folds` (z = -0,45 i -1,25, głowy `Cape2` i `Cape3`). Bez nich `refresh` daje
   `segs = nil` i `ClothSway.chain` nie działa.

Punkty 1–3 nie są sprawdzone w Studio. Koszt: część sztywna nie dopasuje się do suwaków ciała jak warstwa (tylko skala
`UpperTorso`), a na szwie wycięcia przód i tył spódnicy mogą się rozejść. Prostsza droga na import: zostawić warstwy i
przyjąć, że w grze but czasem przetnie dół płaszcza.

## Włosy i broń
- Obejrzane z 12 fryzurami `hair_k_*` (`v3_wlosy.png`, liczby w `v3_wlosy.json`). Czar nie dotyka już żadna fryzura poza lokami.
  Obręcz diademu celowo chowa się końcami we włosach.
- **Do podmiany: `hair_k_curls`** (loki wchodzą w czary i kołnierz). Do tego stroju podstawić `hair_k_waves` albo `hair_k_lowpony`.
- Kosmyki leżą na kołnierzu i lekko w niego wchodzą: `hair_k_halfup`, `hair_k_sidebraid`, `hair_k_twinbraids`. Widać tylko z bliska.
- Kostur na plecach i miecz w dłoni mieszczą się w spoczynku (ostatnie dwa pola `v3_wlosy.png`). Uniesiony w biegu płaszcz może
  dotknąć kostura.

## Barwienia
- `v3_maska.png` (biały = kolor główny): płaszcz. Płaszcz jest gradientem, więc barwnik ma mnożyć jasność, nie zastępować jej:
  `atlas * (1 - m) + szarosc(atlas) / szarosc(#A2442F) * nowy * m`.

## Świecenie
- Brak (bez Neon i PointLight): płomienie są z kutego brązu.

## Inne
- Localization: pl „Strażniczka Płomienia”, en „Keeper of the Flame”. Klasa: Kapłan, strój kobiecy. Cena do ustalenia.
- `docs/zespol/postac/KARTA.md`: `postac.strazniczka_plomienia` | modelarz-postaci | `tools/postac/stroje/strazniczka_plomienia.py`;
  `zespol/postac/strazniczka_plomienia-v1` | v3 | podpis: plisowany płaszcz od karminu do bursztynu na brązowych czarach z kutymi
  płomieniami | do krytyka.
