# postac.baza_mag „Adept”: wpisy do plików wspólnych (przy integracji)

Wersja do integracji: v4 (`v4_baza_mag.glb`, `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`).
Źródło: `tools/postac/stroje/baza_mag.py --variant v4`; malowanie, geometria i rendery importowane z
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

- v3 = v2 po uwagach krytyka: szarfa z przodu wchodzi pod pasek na całej szerokości i wychodzi pod nim tą samą
  szerokością (2 fałdy zebrania); wełna bez czarnych smug (podłoga koloru #3A1417, płytsze i szersze AO, tylko w stylach
  wina); koniec szarfy na własnych kościach; zakładka krótsza o 1/3 z rozcięciem; skrzydełka barków z łukowym brzegiem i 2
  fałdami; kołnierz z tyłu niski (z 1,83–1,88), skrzydła po bokach, bo długie włosy z gry schodzą tam na plecy.
  v2 w tej postaci jest w commicie f45cab7e2 (skrypt robi dziś v1a, v1b, v4).
- v4 = v3 po uwagach krytyka: kołnierz to znowu jeden lejek. Środek tyłu na 55% wysokości skrzydeł (z 2,015), przy
  karku stromo (y 0,535, pod długimi włosami), dalej jednym łukiem do skrzydeł; rogi zaokrąglone; dolna krawędź rzutowana
  na szatę, wyłogi i szarfę i wpuszczona o 0,014, więc nie ma szczeliny, a szarfa wchodzi pod kołnierz. Rozcięcie szaty o
  20% węższe, tunika ku dołowi jaśniejsza, listwa 0,16 zamiast 0,10. Tunika ma własne wagi (`tunic_w`): w v3 spodnie
  przechodziły przez nią w biegu. Szarfa: nasycenie -13%, przetarcia na grzbietach fałd. v3 to commit ab5f43248.

## Import (Roblox)
- 6 obiektów w GLB skinowanych do ciała B v3, jeden materiał na warstwę, wspólny atlas 1024 + normal 1024 + MR 512
  (G: roughness, B: metalness, R pominąć). `L1_Spodnia` 960, `L2_Szata` 3296, `L3_Kolnierz` 2548 (kołnierz, wyłogi,
  skrzydełka barków, mankiety), `L4_Szarfa` 1428, `L5_Pas` 1328, `L6_Buty` 748. Razem 10308.
- **Kości końca szarfy (nie R15, jak `HoodTail` Pielgrzyma)**: `SashTail` (rodzic `LowerTorso`, zawias pod paskiem
  z 0,46) i `SashEnd` (rodzic `SashTail`, zawias z -0,42). Tylny koniec z frędzlami wisi wyłącznie na nich, bez wag nóg.
  Kołysanie do tyłu: chód 18° + 16°, bieg 27° + 38°
  (`SashTail` + `SashEnd`): góra zwisa, koniec podwija się łukiem nad but. Suma w biegu nie może spaść poniżej ok. 64°, bo
  but dotyka frędzli. W `roblox_b.py` jak u Pielgrzyma: `"extract": {"L7_SzarfaKoniec":
  {"from": "L4_Szarfa", "bones": ["SashTail", "SashEnd"]}}`, `rigid` i `"swing": {"SashTail": {"with": ["SashEnd"],
  "amp": 1.6, "most": 0.6}}`. Jako jedna sztywna część (bez zgięcia) but w biegu
  dotyka rogu końca szarfy przy 34°; próba v3 przy 42° była czysta, więc `most` 0,75 i `amp` 2,3 (w v4 nie powtarzana). Bez kołysania noga przejdzie przez szarfę.
- `L4_Szarfa` nie ma wewnętrznych ścianek (leży na szacie); nie włączać jej bez `L2_Szata`.
- Księga, fiolki i pasek są przypięte do nóg i tułowia sztywno; bez osobnych kości. Krótki koniec szarfy z przodu idzie
  za spódnicą.
- Włosy: `tools/postac/stroje/baza_mag_wlosy.py` nakłada 15 fryzur z gry (`tools/faces/hair_kit.py`) 1:1 i liczy przecięcia
  z kołnierzem w spoczynku. 5 krótkich bez przecięć; bob, kok, warkocz, kucyk i zaczesane tylko muskają brzeg (3–64 ścianki). Długie (proste, faliste, grzywa) na środku pleców spadają na kołnierz, a
  po bokach przechodzą przez jego ścianę: włosy z boków głowy są wewnątrz lejka, a z tyłu na zewnątrz, więc przy wysokim
  tyle inaczej się nie da. Na renderach wygląda to jak kosmyk wychodzący spod kołnierza. `hair_sidetail` i
  `hair_twinbraids` przechodzą przez skrzydło jak w v3. Obrót głowy nie był sprawdzany.
- Kostur 5,0 x 0,26 z kulą 0,75 na skos pleców mieści się, gdy oś jest w y ≥ 0,98 (za włosami); koniec szarfy w biegu
  sięga dalej niż kostur.
- GLB bez głowy-szablonu. Klatek (cage) nie ma; robi je `roblox_b.py` przy integracji.

## Teksty
- Nazwa robocza: pl „Adept”, en „Adept”. Podstawowy strój Maga zamiast `kit_mage` (`Data/ClassLooks` → Mage).
- Światło: brak Neonu i PointLight.

## v5 (szlif przy integracji R10, 2026-12-23; wariant domyślny, v4 odtwarza `--variant v4`)
- Tył kołnierza niżej o 0,10 na szerokości włosów (przy 0,135 prześwitywało tło pod głową bez włosów, a lamówka się spłaszczała);
  rogi tuniki zaokrąglone; lamówka rozcięcia jaśniejsza (#6E2A2C, nić #D9C48A). Trójkąty 10 308, przebicia 0.
- `SashEnd` w biegu zostaje 38 stopni: przy 25–28 suma z `SashTail` spada poniżej 64 i but dotyka frędzli. W grze koniec szarfy to jedna
  sztywna część (`most` 0,75 rad).
