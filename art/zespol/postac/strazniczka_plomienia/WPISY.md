# postac.strazniczka_plomienia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v4 (`v4_strazniczka_plomienia.glb`, `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`, `v4_maska.png`),
pliki w `/mnt/project-files/zespol/postac/K02/strazniczka_plomienia/`.
Źródło: `tools/postac/stroje/strazniczka_plomienia.py --variant v4`, `strazniczka_plomienia_malowanie.py`,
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
  zamiast krzesiwa, bez łańcucha na karku i bez ciemnych kropek. Kod v3: `fe5f05262`, v2: `a4f128556`.
- v4 (szlif): płaszcz i tył spódnicy tylko na kościach R15 (bez `Cape`), but nie przechodzi przez płaszcz ani spódnicę; dół płaszcza
  w miękkich falach, wyżej o ok. 0,5 studa (z tyłu widać buty), tył spódnicy krótszy o ok. 0,8 (schowany pod płaszczem); jaśniejsze
  nasady płomieni na czarach; mniejsze płomyki na panelu i końcu pasa, UV wyrównane do ruchu; gładsze stopy czar i obręcz diademu.

## Import (Roblox)
- Sylwetka kobieca: `roblox_k.py` z tego GLB (skinowane na ciele B; bez `cage_skip` i bez wycinania „box”). GLB zawiera części
  poglądowe `Body_*`: nie importować.
- Wspólny atlas 1024 + normal 1024 + MR 512. Trójkąty: `L1_Spodnie` 520, `L2_Suknia` 1996, `L3_Spodnica` 2000,
  `L4_Plaszcz` 2336, `L5_Czary` 774, `L5_Napiersnik` 672, `L5_Pas` 1596, `L6_Buty` 1184, `L7_Diadem` 397. Razem 11 475 (limit 11 700).
- Sztywne: `L5_Czary` na `UpperTorso`, `L7_Diadem` na `Head`. Reszta warstwowa, luźny tylko `L4_Plaszcz`.
- Wpis `OUTFITS` w `tools/postac/roblox_b.py` (klucze jak w `gwiezdna_suknia`):
```python
    "strazniczka_plomienia": {
        "glb": "v4_strazniczka_plomienia.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        # the mantle hangs over the belt, the gorget lies on its upper edge
        "layers": ["L1_Spodnie", "L6_Buty", "L2_Suknia", "L3_Spodnica", "L5_Pas", "L4_Plaszcz", "L5_Napiersnik"],
        "loose": ["L4_Plaszcz"],
        "fit": "strict",
        "rigid": ["L5_Czary", "L7_Diadem"],
        "hair": "all",
    },
```
- Wpis sprawdzony na kopii skryptów: `roblox_b.py` i `roblox_k.py` zapisują wszystkie FBX. Punkty poza klatką: ciało B 0; kobieta
  5 (spodnie 1 do 0,031, spódnica 3 do 0,005, płaszcz 1 do 0,001). Nieuruchomione w Studio.

## Ruch tkaniny
- **Zawiasów `swing` brak** i nie trzeba ich dodawać; w GLB nie ma kości `Cape`. Płaszcz i tył spódnicy mają te same wagi:
  `UpperTorso` do pasa, niżej uda i podudzia (`back_w()`), lewa i prawa strona przechodzą w siebie na 0,83 studa wokół środka.
  Nie zamieniać na sam `UpperTorso`: but przeszedłby przez płaszcz.
- Pary przecięć buta (ciało B i kobieta k3; spoczynek, chód, bieg, bieg lustrzany): z płaszczem 0, ze spódnicą 0. Z przednim panelem 4
  w biegu lustrzanym na ciele B, 0 na kobiecie. Podszewka płaszcza styka się ze spódnicą przy przednim brzegu (8–18 par, zakryte).
- Na kobiecie 4 wierzchołki góry spódnicy wchodzą w tułów (w v3: 0), zakryte pasem.
- Liczone ze skinningu w Blenderze na pozach z renderów, nie na animacjach gry.

## Włosy i broń
- Obejrzane z 12 fryzurami `hair_k_*` (`v4_wlosy.png`, liczby w `v4_wlosy.json`). Czar nie dotyka już żadna fryzura poza lokami.
  Obręcz diademu celowo chowa się końcami we włosach.
- **Do podmiany: `hair_k_curls`** (loki wchodzą w czary i kołnierz). Do tego stroju podstawić `hair_k_waves` (inna możliwość: `hair_k_lowpony`).
  Na `main` `HeadB.OUTFIT_STYLES` ma tylko `only` / `never` (fryzura znika, a diadem nie zakrywa głowy), więc potrzebna reguła zamiany
  jak przy `zelazna_pani`: `strazniczka_plomienia = { swap = { hair_k_curls = "hair_k_waves" } }`. Do tego czasu bez wpisu.
- Kosmyki leżą na kołnierzu i lekko w niego wchodzą: `hair_k_halfup`, `hair_k_sidebraid`, `hair_k_twinbraids`. Widać tylko z bliska.
- Kostur na plecach i miecz w dłoni mieszczą się w spoczynku (ostatnie dwa pola `v4_wlosy.png`).

## Barwienia
- `v4_maska.png` (biały = kolor główny): płaszcz. Płaszcz jest gradientem, więc barwnik ma mnożyć jasność, nie zastępować jej:
  `atlas * (1 - m) + szarosc(atlas) / szarosc(#A2442F) * nowy * m`.
- `Data/OutfitDyes.cloth`: `strazniczka_plomienia = "#853E28"` (średnia z atlasu pod maską; ostateczną wartość drukuje `barwniki.py`).

## Świecenie
- Brak (bez Neon i PointLight): płomienie są z kutego brązu.

## Inne
- Localization `cosmetic.outfit_b_strazniczka_plomienia`: pl „Strażniczka Płomienia”, en „Keeper of the Flame”. Klasa: Kapłan, strój kobiecy. Cena do ustalenia.
- `Data/Cosmetics.BODY`: `outfit_b_strazniczka_plomienia = "f"`.
- `docs/zespol/postac/KARTA.md`: `postac.strazniczka_plomienia` | modelarz-postaci | `tools/postac/stroje/strazniczka_plomienia.py`;
  `zespol/postac/strazniczka_plomienia-v1` | v4 | podpis: plisowany płaszcz od karminu do bursztynu na brązowych czarach z kutymi
  płomieniami | do krytyka.
