# postac.wedrowiec_zmierzchu: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v2** (`tools/postac/stroje/wedrowiec_zmierzchu.py --variant v2`, `wedrowiec_zmierzchu_kit.py`,
`wedrowiec_zmierzchu_paint.py`; część geometrii i malowania importowana z `uczen_akademii*`, `wedrowiec.py`,
`zelazny_lord_paint.py`). Ciało: `tools/postac/cialo_b.py` v3. Rendery i GLB:
`/mnt/project-files/zespol/postac/R13/wedrowiec_zmierzchu/`.
Przerobiony stary skin `outfit_lc_wanderer_indigo` (każda klasa, 500 Odłamków). Id, źródło i nazwy zostają.

## Wybór wariantu
- **v1a** niski szeroki kapelusz ze złamanym rondem, mata na łopatkach, węzeł pasa pośrodku. Wybrany.
- **v1b** głęboki kapelusz-dzwon, mata przy prawym biodrze, jedna pętla, pas z boku. Odpadł: zza pleców kapelusz czyta się
  jak hełm albo ul, a mata chowa się za rękawem.
- **v2** = v1a dopracowany. Dziś `--variant v1a` daje te same bryły co v2.

## Import (Roblox)
- 9 warstw, jeden atlas 1024 + normal 1024 + MR 512 (G szorstkość, metalu brak). Bez świecenia. GLB zawiera części ciała
  poglądowego `Body_*`: nie importować.
- `rigid`: **`L8_Kapelusz`** (Accessory na `HatAttachment`, wagi tylko `Head`), **`L6_Mata`** (wagi tylko `UpperTorso`).
- **`L5_Konce`: jeden ogon na kościach `PasTail` -> `PasTailEnd`** (rodzic `LowerTorso`), jak ogon kaptura Pielgrzyma:
  `swing` z `with`, zawias w węźle (0; 0,56; 0,42). Podgląd: chód 15 i 10 stopni, bieg 62 i -30. Pas ma własne fale i skręt
  w siatce, więc sztywna jedna część też się nie prostuje.
- Warstwy luźne (`loose`): `L2_Szata` (poły idą każda ze swoją nogą), `L3_Kamizela` (poły pod pasem i klapy na barkach).
- `L9_Drobiazgi`: pojemnik, tykwa i sandały mają stałe wagi w miejscu zawieszenia (biodro + udo).

## Włosy i broń
- Kapelusz chowa czubek głowy. Zostają boki i kark poniżej ronda. Bez przecięć: short, ponytail, warrior; prawie: fringe (2 ściany).
  Pozostałe fryzury przecinają kapelusz, a long, straight, mane i braid także matę: ukryć albo zamienić na krótkie, tak jak przy
  innych kapeluszach. Ukryć inne ozdoby głowy.
- Broń na plecach leży na macie: oś co najmniej 1,00 studa za środkiem ciała. Wtedy kostur, topór i buzdygan nie dotykają ronda
  (rondo jest po lewej z tyłu ułamane właśnie tam, gdzie przechodzi kostur). Bliżej broń wejdzie w matę. W biegu dół kostura
  może przeciąć końce pasa.

## Barwienia (`v2_maska.png`, 1024)
Białe = indygo (szata, rękawy, kamizela; baza #3B435A), czarne = bez zmian. Słomka, czerwony pas i białe wzory zostają.

## Rejestry
- `Data/Cosmetics`: `outfit_lc_wanderer_indigo` dostaje `{ bodyB = "wedrowiec_zmierzchu" }`, cena 500.
- `OUTFITS` w `tools/postac/roblox_b.py`: `glb`, `maps`, `layers` (`L1_Spodnia`, `L2_Szata`, `L3_Kamizela`, `L4_Szarfa`,
  `L5_Konce`, `L6_Mata`, `L7_Nogi`, `L8_Kapelusz`, `L9_Drobiazgi`), `rigid`, `swing` jak wyżej.
- Localization: bez nowych kluczy. Ikona `kosmetyki/outfit_lc_wanderer_indigo` do ponownego renderu.
- `KARTA.md`: `postac.wedrowiec_zmierzchu` | modelarz-postaci | `tools/postac/stroje/wedrowiec_zmierzchu*.py`;
  `zespol/postac/wedrowiec_zmierzchu-v1` | v2 | – | do krytyka.

## v3 (szlif przy integracji R14, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Kapelusz odchylony do tyłu o 6 stopni, przód ronda dodatkowo wyżej o 0,08: na wysokości oczu widać całe oczy, z kamery gry (35 stopni)
  dolną część twarzy. Podpinka leży na policzku. Słoma #B09A66, szwy słabsze o 30%, plamy o 40%.
- Poły szaty miększe, spodnia warstwa 0,075 pod nimi w spoczynku; w biegu nadal się przecinają (533 pary w całym stroju, v2: 643).
- Ronda ubyło tam, gdzie przechodzi kostur: 0,161 od broni (v2: 0,078). Na samym stroju broń leży z definicji (odstęp 0,02 od maty).
- Owijki łydek o 0,02–0,03 szersze: góra stopy wychodziła przez nie jasnym paskiem.
- 10 317 trójkątów. 1 punkt szaty poza klatką, 0,009. Włosy: `hood`, `hair = "low"`, `HeadB.OUTFIT_STYLES` zostawia short, ponytail, warrior.
