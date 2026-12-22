# postac.mieszczanin: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_mieszczanin.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/mieszczanin.py --variant v2`; zestaw geometrii i malowania jest importowany z
`uczen_akademii*` (bez kopii, bez zmian w tamtych plikach).
Pomysł: zamożny sukiennik. Strój wspólny dla wszystkich klas, bez znaków klasy.

## Wybór wariantu
- v1a: gładki ceglasty beret z piórem, petrolowa kamizelka, lniany fartuch wiązany w dużą kokardę.
- v1b: turkusowy beret z rozcięciami, tytoniowa kamizelka, skórzany fartuch, dwie bele sukna w poprzek lędźwi.
- Wybrana v1a: kokarda jest czytelna z tyłu w 1x, a bele leżą tam, gdzie broń na plecach, i zlewają się z brązem.
- v2 = v1a + obwisły na lewo beret z fałdami, dwa duże pręgowane pióra przerzucone przez wierzch, przypinka cechu z
  przodu, większa kokarda, brokat na kamizelce, podszycia z wagami wierzchu (nie przebijają przy biegu).
  Odrzucone po drodze: rozcięcia na czerwonym berecie (wyglądał jak muchomor), dwukolorowe kliny (parasol).

## Import (Roblox)
- Warstwy ubrania (wspólny atlas 1024 + normal 1024 + MR 512; R: sheen pominąć, G: roughness, B: metalness):
  `L1_Spodnia`, `L2_Kamizelka`, `L3_Fartuch`, `L4_Pas`, `L5_Ozdoby`, `L6_Buty`.
- `L7_Beret` (z siatką, piórami i przypinką, 1386 tr.) to sztywna ozdoba głowy: Accessory na `HatAttachment`, wagi
  tylko `Head`.
- Włosy: beret CHOWA włosy (`hood = true` jak zawój i czepiec). Pod beretem jest ciemna siatka ze złotego sznurka, która
  zakrywa uszy i kark, więc głowa nie wygląda na łysą. Twarz odsłonięta; ozdoby twarzy pasują, ozdoby głowy nie.
- Kokarda, nożyce w pochwie i sakiewka są w warstwach (`L3`, `L4`), nie jako osobne części, żeby nie rozjeżdżały się
  przy suwakach ciała (`v2_suwaki.png`, szerokość 1,1 / głębokość 1,2; render to przybliżenie: skala siatki).
- GLB bez głowy-szablonu (repo publiczne).

## Barwienia
- `v2_maska.png`: R = sukno kamizelki (i paski w tym kolorze), G = sukno beretu, sakiewki i lamówek.
- 4 barwienia namalowane w całości, podgląd `v2_barwienia.png`: petrol (domyślne, `v2_atlas.png`), `v2_atlas_sliwka.png`,
  `v2_atlas_oliwka.png`, `v2_atlas_tyton.png`. Kolory sukna i beretu: tabela `DYES` w źródle.

## Świecenie
- Brak (bez Neon, bez PointLight).

## Inne
- Nazwa robocza: pl „Mieszczanin”, en „Burgher”; dla każdej klasy.
- Do `docs/zespol/postac/KARTA.md`: `postac.mieszczanin` | modelarz-postaci | `tools/postac/stroje/mieszczanin.py`;
  `zespol/postac/mieszczanin-v1` | v2 | – | do krytyka.
