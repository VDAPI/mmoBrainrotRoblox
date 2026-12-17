# swiat.chaty-trolli v2: wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Co to jest (v2)
Wioska Trolli na Bagnie (Trolle Bagno, Mroczny Bór, lvl ~32–40), powiększona po ocenie v1 („super ale troche
powieksz”; ogólnie: obozy za małe). Styl v1 bez zmian: toporne chaty na palach w skali trolla (drzwi ok. 10 st.),
ściany z pali i bali, łaty skór, darniowe dachy z daszkiem dymnym, ciepły ogień w środku, chłodne grzyby jako akcent.

Zmiany względem v1:
- **Zasięg ok. 2×**: X −53…52, Y −56…44 (Blender), czyli ok. **105 × 100 st.** razem z kładką od brzegu
  (sama zabudowa ok. 105 × 88). v1: 78 × 65.
- **7 chat zamiast 3**: A długi dom wodza (północ), B wysoka okrągła nad błotną łachą (zachód, można pod nią przejść),
  C nad wodą (wschód), oraz nowe D (płn.-zach.), E (płn.-wsch.), F (płd.-zach.) i G (płd.-wsch., mały skład).
- **Sieć kładek z odgałęzieniami**: kładka wejściowa od brzegu z dwiema odnogami nad wodą (do F i do G), pętla zachodnia
  F → łacha pod B → schody B na plac, B → D → rampa na plac, pętla wschodnia: ganek A → E → C → rampa na plac.
  Do każdej chaty da się dojść co najmniej dwiema drogami (oprócz G).
- **Duży plac błotny** (wyspa ok. 52 × 34 st., v1 ok. 29 × 21) z wolnym miejscem do chodzenia między kotłem, ławami
  i chatami: tu mają łazić potwory.
- **Większa strefa kotła i trofeów**: 6 ław (v1: 4) na większym kręgu, szubienica trofeów z czaszką z porożem
  i wiązkami poroży (same kości zwierząt), 4 pale z czaszkami zwierząt wyznaczające plac, totem z głazów
  i drugie ognisko z wielką rybą na rożnie. Bez krwi i bez prawdziwych symboli religijnych.
- Szkielet olbrzymiego zwierza przeniesiony na wschodni brzeg placu (żebra w bagnie między placem a chatą G).

## Pliki
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py --glb --samples 24 --out v02`; `--lights` wypisuje pozycje
  świateł i dymu w osiach Roblox), montaż: `python3 montage.py v02`.
- `v02.glb`: NIE wgrany do `do_wgrania`, czeka na ocenę. Rendery `v02_1..3.png`, montaż `v02_montaz.png`
  → `/mnt/project-files/zespol/swiat/R08/chaty-trolli/v02_montaz.png`.
- v01 zostaje w katalogu jako punkt odniesienia.

## Wymiary i budżet (zmierzone)
- 30 763 trójkątów (limit v2 ok. 30 000), 291 meshy, płaskie kolory (bez tekstur).
- Zasięg X −53…52, Y −56…44, wysokość od −4 (pale w bagnie) do 36 (daszek dymny B).
- Poziom wody = 0 (woda terenu Roblox). Plac: góra 1.2. Podłogi: A 6, B 9 (prześwit pod B ok. 6.5 st.), C 6, D 6.5,
  E 7, F 5.5, G 5.

## Do Roblox (dla `dyrektor-tech` / `teren-kompozytor`)
- Nazwy `<Część>_<Kolor>__<MaterialRoblox>`. Części z `_K` mają CanCollide true: Chata_A..G_K, *_Pale_K,
  Chata_A_Podloga_K, Kladka_*_K (Wejscie, F, G, FB, A, C, AE, EC, B, BD, D), Wyspa_K, Kociol_K, Lawy_K, Totem_K,
  Kosci_K, Suszarnia_*_K, Chata_B_Drewno_K, Trofea_K, Pal_trofeum_K, Rozen_K. Reszta ma CanCollide false.
  Dla kładek i ramp: CollisionFidelity Box/Hull wystarczy. Dla dachów: brak kolizji.
- Neon: Ogien #FFB050, Plomien #FF6A14, Zar #FF5A1A, Wnetrze #E8853A, Grzyb #48DCC4.
- Światła do dodania w Studio (Roblox X, Y, Z względem pivotu modelu; zero skryptów):
  - Kocioł: PointLight #FF9A50 Range 40, Brightness 2 w (−2, 9.7, 4); dwa słabsze Range 30 w (5.5, 5.2, 11)
    i (−9.5, 5.2, −2). Rożen: Range 24 w (13, 4.2, −0.5).
  - Drzwi (ciepły PointLight Range 22 w środku): A (0, 10.5, −23.7), B (−30.2, 13.5, −4.4), C (32.5, 10.5, 3.4),
    D (−26.2, 11, −27.7), E (28.4, 11.5, −25.8), F (−36.6, 10, 24.6), G (32.8, 9.5, 34.8).
  - Okienka Range 10: A (7.9, 13, −21.5), B (−34.1, 16, −16.2), C (38.7, 13, 13.3), D (−21.5, 13.5, −37.1),
    E (38.5, 14, −21.2), F (−36.8, 12.5, 14.8), G (39.4, 12, 41.3).
  - 14 pochodni: Range 18, Brightness 1.5, nad każdym koszem (`Pochodnie_*`).
  - Chłodne PointLight #73FFEB Range 12 przy grzybach: (−11.8, 2.7, 14.6), (−16.6, 2.7, 12.2), (−34.5, 2.7, −8),
    (16, 1.7, −22).
  - Dym (ParticleEmitter Smoke, szaroniebieski, wolny): A (−4, 31.6, −30), B (−38, 34.8, −6), C (40, 29.8, 3),
    D (−30, 28.8, −33), E (34, 30.8, −30), F (−42, 26.8, 22), G (38, 24.8, 33). Kłęby na renderach są tylko do renderu.
- Wejście od południa: kładka zaczyna się na brzegu przy Z ≈ +55 (Roblox), czyli Y = −55 w Blenderze.
- Woda, brzeg, sosny, martwe drzewa, lilie, trzciny, góry i postacie 5 st. są tylko w renderze.

## Zachowanie (propozycja dla `programista` / `balansista`, §10)
- Plac to arena: 2–3 trolle krążą między kotłem, rożnem i szubienicą trofeów, reszta śpi w drzwiach chat
  i budzi się na hałas. Wódz (A) wychodzi na ganek. Po kładkach-pętlach trolle mogą obejść gracza z dwóch stron.
- Pod chatą B jest ukryte przejście do schowka (stos drewna); G to skład (dobre miejsce na skrzynię z łupem).

## Proponowane wpisy
- `docs/zespol/swiat/R08/karty.json`: karta `swiat.chaty-trolli` v2, obraz `R08/chaty-trolli/v02_montaz.png`.
- `docs/zespol/GUST.md`: „Obozy/wioski potworów: zasięg ok. 100 st. i więcej, z wolnym placem do chodzenia;
  kładki rozgałęzione w pętle, nie jedna ścieżka” (z oceny v1: „super ale troche powieksz”).
