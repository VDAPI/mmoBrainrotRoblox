# postac.mieszczanin: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_mieszczanin.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/mieszczanin.py --variant v3`; zestaw geometrii i malowania jest importowany z
`uczen_akademii*` (bez kopii, bez zmian w tamtych plikach).
Pomysł: zamożny sukiennik. Strój wspólny dla wszystkich klas, bez znaków klasy.

## Wybór wariantu
- v1a: gładki ceglasty beret z piórem, petrolowa kamizelka, lniany fartuch wiązany w dużą kokardę.
- v1b: turkusowy beret z rozcięciami, tytoniowa kamizelka, skórzany fartuch, dwie bele sukna w poprzek lędźwi.
- Wybrana v1a: kokarda jest czytelna z tyłu w 1x, a bele leżą tam, gdzie broń na plecach, i zlewają się z brązem.
- v2 = v1a + obwisły na lewo beret z fałdami, dwa duże pręgowane pióra przerzucone przez wierzch, przypinka cechu z
  przodu, większa kokarda, brokat na kamizelce, podszycia z wagami wierzchu (nie przebijają przy biegu).
  Odrzucone po drodze: rozcięcia na czerwonym berecie (wyglądał jak muchomor), dwukolorowe kliny (parasol).
- v3 (po krytyku): fartuch z szarego lnu i niżej (pas z przodu 0,575 -> 0,425 studa, pas skórzany razem z nim), 6 par
  większych guzików, beret krótszy, okrągły, z dwiema fałdami i bez złotego sznura na brzegu (robił z niego kapelusz),
  pióra z kokardki z mosiężną tulejką na prawej stronie beretu, zaokrąglona siatka, skrzydełka barków wpuszczone pod
  kamizelkę, końce kokardy grube na 0,04 i skręcone o 18 stopni, łańcuch z osobnych ogniw, spokojniejsza oliwka.

## Import (Roblox)
- Warstwy ubrania (wspólny atlas 1024 + normal 1024 + MR 512; R: sheen pominąć, G: roughness, B: metalness):
  `L1_Spodnia`, `L2_Kamizelka`, `L3_Fartuch`, `L4_Pas`, `L5_Ozdoby`, `L6_Buty`.
- `L7_Beret` (z siatką, piórami i przypinką, 1448 tr.) to sztywna ozdoba głowy: Accessory na `HatAttachment`, wagi
  tylko `Head`.
- Włosy: beret CHOWA włosy (`hood = true` jak zawój i czepiec). Pod beretem jest ciemna siatka ze złotego sznurka, która
  zakrywa uszy i kark, więc głowa nie wygląda na łysą. Twarz odsłonięta; ozdoby twarzy pasują, ozdoby głowy nie.
- Kokarda, nożyce w pochwie i sakiewka są w warstwach (`L3`, `L4`), nie jako osobne części, żeby nie rozjeżdżały się
  przy suwakach ciała (`v3_suwaki.png`, szerokość 1,1 / głębokość 1,2; render to przybliżenie: skala siatki).
- GLB bez głowy-szablonu (repo publiczne).

## Barwienia
- `v3_maska.png`: R = sukno kamizelki (i paski w tym kolorze), G = sukno beretu, sakiewki i lamówek.
- 4 barwienia namalowane w całości, podgląd `v3_barwienia.png`: petrol (domyślne, `v3_atlas.png`), `v3_atlas_sliwka.png`,
  `v3_atlas_oliwka.png`, `v3_atlas_tyton.png`. Kolory sukna i beretu: tabela `DYES` w źródle.

## Świecenie
- Brak (bez Neon, bez PointLight).

## Inne
- Nazwa robocza: pl „Mieszczanin”, en „Burgher”; dla każdej klasy.
- Do `docs/zespol/postac/KARTA.md`: `postac.mieszczanin` | modelarz-postaci | `tools/postac/stroje/mieszczanin.py`;
  `zespol/postac/mieszczanin-v1` | v3 | – | do krytyka.
