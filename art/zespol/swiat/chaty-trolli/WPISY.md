# swiat.chaty-trolli v1: wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Co to jest
Wioska Trolli na Bagnie (Trolle Bagno, Mroczny Bór, lvl ~32–40). Trzy duże, toporne chaty na palach w skali trolla
(drzwi ok. 10 st.): A to długi dom wodza z poziomych bali z wystającymi czołami, darniowym dachem dwuspadowym
i rogatą czaszką nad drzwiami; B to wysoka okrągła chata nad błotną łachą (można pod nią przejść); C to okrągła
chata nad wodą. Ściany B i C są z pionowych pali, z łatami skór i opaskami z rzemienia; dachy to darniowe stożki
z okapem z trawy i daszkiem nad otworem dymnym. Szerokie kładki i rampy z bali łączą chaty z błotną wyspą,
na której stoi wielki kocioł na kamieniach nad ogniem, a wokół niego ławy z kłód. Do tego dwie suszarnie z wielkimi
rybami, totem z głazów i poroży (wymyślony, bez symboli), żebra i czaszka olbrzymiego zwierza w bagnie (same kości,
bez krwi), dłubanka przy kładce, więcierze, świecące grzyby (chłodny akcent), pochodnie (ciepłe) i ości ryb przy
ognisku.

Inaczej niż chata wiedźmy (R05): tamta to jedna wąska chatka z desek ze stromym gontem. Tu są 3 masywne, niskie
i szerokie chaty z bali i skór z darniowymi dachami, wspólny kocioł i kładki, a wszystko w skali trolla.

## Pliki
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py --glb --samples 32 --out v01`), montaż: `python3 montage.py v01`.
- `v01.glb`: NIE wgrany do `do_wgrania`, czeka na ocenę. Rendery `v01_1..3.png`, montaż `v01_montaz.png`
  → `/mnt/project-files/zespol/swiat/R06/chaty-trolli/chaty-trolli_v01_montaz.png`.

## Wymiary i budżet (zmierzone)
- 18 913 trójkątów (limit 20 000), 161 meshy, płaskie kolory (bez tekstur).
- Zasięg X −38…40, Y −35…30 (ok. 78 × 65 st. z żebrami i okapami), wysokość od −4 (pale w bagnie) do 36 (dym. daszek).
- Poziom wody = 0 (woda terenu Roblox). Wyspa: góra 1.2. Podłogi: A 6, C 6, B 9 (prześwit pod B ok. 6.5 st.).

## Do Roblox (dla `dyrektor-tech` / `teren-kompozytor`)
- Nazwy `<Część>_<Kolor>__<MaterialRoblox>`. Części z `_K` mają CanCollide true: Chata_A/B/C_K, *_Pale_K,
  Chata_A_Podloga_K, Kladka_*_K (wejście, A, C, AC, B), Wyspa_K, Kociol_K, Lawy_K, Totem_K, Kosci_K,
  Suszarnia_*_K, Chata_B_Drewno_K. Reszta ma CanCollide false: dachy, skóry, Wnetrze, Grzyby, Pochodnie, Ognisko,
  Wiersze, Lodz, Trofeum, Skora_rama.
  Dla kładek i ramp: CollisionFidelity Box/Hull wystarczy. Dla dachów: brak kolizji.
- Neon: Ogien #FFB050, Plomien #FF6A14, Zar #FF5A1A, Wnetrze #E8853A, Grzyb #48DCC4.
- Światła do dodania w Studio (pozycje w Roblox X, Y, Z względem pivotu modelu; zero skryptów):
  - Kocioł: PointLight #FF9A50, Range 40, Brightness 2 w (−4, 9.7, 7); dwa słabsze, Range 30, w (3.5, 5.2, 14)
    i (−11.5, 5.2, 1).
  - Drzwi: ciepły PointLight Range 22 w środku każdej chaty: A (6, 10.5, −12.7), B (−19.7, 13.5, −1), C (20.5, 10.5, 4.4);
    okienka Range 10: (13.9, 13, −10.5), (−15.7, 16, −12.7), (26.7, 13, 14.3).
  - 10 pochodni: Range 18, Brightness 1.5, nad każdym koszem (`Pochodnie_*`).
  - 4 chłodne PointLight #73FFEB Range 12 przy grzybach: (−8.8, 2.7, 16.1), (−13.6, 2.7, 13.7), (−21.5, 2.7, −9),
    (12, 1.7, −22).
  - Dym (ParticleEmitter Smoke, szaroniebieski, wolny): (2, 31.6, −19) A, (−25, 34.8, −7) B, (28, 29.8, 4) C.
    Kłęby dymu na renderach są tylko do renderu.
- Wejście jest od południa: kładka wejściowa zaczyna się na brzegu przy Z ≈ +34 (Roblox), czyli przy Y = −34 w Blenderze.
- Woda, brzeg, sosny, martwe drzewa, lilie, trzciny, góry i postać 5 st. są tylko w renderze.

## Zachowanie (propozycja dla `programista` / `balansista`, §10)
- Trolle śpią na ławach przy kotle i w drzwiach chat, a budzą się na hałas. Wódz (A) wychodzi na ganek.
  Pod chatą B jest ukryte przejście do schowka (stos drewna).

## Proponowane wpisy
- `docs/zespol/swiat/R06/karty.json`: karta `swiat.chaty-trolli` v1, obraz `R06/chaty-trolli/chaty-trolli_v01_montaz.png`.
- `docs/zespol/GUST.md` (jeśli v1 przejdzie): „Bagno ma być czytelne: turkusowa, lustrzana woda, nie mętna;
  ciepły ogień w środku sceny, chłodne grzyby tylko jako akcent”.
