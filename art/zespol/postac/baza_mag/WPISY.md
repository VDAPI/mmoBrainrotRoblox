# postac.baza_mag „Adept”: wpisy do plików wspólnych (przy integracji)

Wersja do integracji: v2 (`v2_baza_mag.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`).
Źródło: `tools/postac/stroje/baza_mag.py --variant v2`; malowanie, geometria i rendery importowane z
`uczen_akademii*.py` (bez kopii zestawu), więc zmiana tamtych plików zmienia też ten strój. Plansza „obok”:
`tools/postac/stroje/baza_mag_obok.py`.

## Wybór kierunku
- v1a: szarfa przez lewy bark (prawe biodro, pierś, bark, plecy), pod pasem koniec z runami do łydek; kołnierz z wcięciem.
- v1b: szarfa owinięta w pasie, węzeł i dwa końce z tyłu; kołnierz pełny.
- Wybrany v1a: z kamery gracza błękit idzie od karku do łydek jedną plamą i widać go też z przodu na piersi. W v1b góra
  pleców jest samą winną płaszczyzną, a błękit z przodu ginie za rękawami. Koniec poniżej pasa zostaje widoczny także
  pod długimi włosami.
- v2 = v1a + niższy i szerszy kołnierz (twarz i włosy, dalej od Popielnego Arcymaga), szarfa zebrana na barku i w pasie
  zamiast równej wstęgi, przygaszony błękit i fiolet mankietów, końce szarfy na siatce i wagach spódnicy (szata nie
  przebija jej w kroku), 0 przebić ciała. Rendery v1 zrobiono przed poprawkami szarfy; warianty v1a / v1b uruchomione
  dziś mają już poprawioną geometrię i kolory.

## Import (Roblox)
- 6 obiektów w GLB skinowanych do ciała B v3, jeden materiał na warstwę, wspólny atlas 1024 + normal 1024 + MR 512
  (G: roughness, B: metalness, R pominąć). `L1_Spodnia` 912, `L2_Szata` 3296, `L3_Kolnierz` 2106 (kołnierz, wyłogi,
  skrzydełka barków, mankiety), `L4_Szarfa` 1160, `L5_Pas` 1316, `L6_Buty` 748. Razem 9538.
- `L4_Szarfa` nie ma wewnętrznych ścianek (leży na szacie); nie włączać jej bez `L2_Szata`.
- Księga, fiolki i pasek są przypięte do nóg i tułowia sztywno; bez osobnych kości. Końce szarfy idą za spódnicą. Jeśli
  mają się kołysać jak peleryny, potrzebna osobna kość (jak HoodTail Pielgrzyma).
- Kołnierz sięga z 2,21 (ok. 0,25 nad brodą), 0,2–0,35 od głowy: miejsce na włosy sprawdzone tylko wymiarem, nie na
  fryzurach Roblox.
- GLB bez głowy-szablonu. Klatek (cage) nie ma; robi je `roblox_b.py` przy integracji.

## Teksty
- Nazwa robocza: pl „Adept”, en „Adept”. Podstawowy strój Maga zamiast `kit_mage` (`Data/ClassLooks` → Mage).
- Światło: brak Neonu i PointLight.
