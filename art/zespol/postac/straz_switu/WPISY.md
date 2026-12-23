# postac.straz_switu: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v3** (`tools/postac/stroje/straz_switu.py --variant v3` + `straz_switu_kit.py`; zestaw geometrii,
malarz i rendery z `pielgrzym*`, splot kolczugi z `zelazny_lord_paint`). Ciało: `tools/postac/cialo_b.py` v3. Rendery i
GLB: `/mnt/project-files/zespol/postac/R11/straz_switu/`.

## Strój
Przerobiony stary skin `outfit_cleric_dawnguard` (Kapłan, 600 Odłamków). Id i źródło kosmetyku zostają, nazwy też
(PL „Straż Świtu”, EN „Dawnguard”). Podpis: dwa skrzydełka z orlich piór na barkach (rozpiętość 4,2 studa), w złotej
oprawie z gwiaździstą zapinką, kilka piór złamanych i związanych rzemykiem. Ze starego stroju
zostają: skrzydełka, złoty napierśnik i naramienniki, biała tunika, ochrowy pas z ośmioramienną gwiazdą, lampka.

## Warianty
- **v1a** wachlarz piór z grzbietu naramiennika: sylwetka starego skina, szeroko widoczna zza pleców. Wybrany.
- **v1b** pióra na uniesionym złotym ramieniu + fartuch z folg: skrzydło wąskie, w oddali czyta się jak różki, a folgi
  zasłaniają białą tunikę. Odpadł.
- **v2** = v1a z haftem na tunice i dołem odsuniętym od nóg; ciemne końce piór zlewały się z brukiem.
- **v3** = większe, jasne skrzydła z ciemnym brzegiem, jaśniejsze stare złoto, węższe odstawanie pasa.

## Import (Roblox)
- 7 warstw: L1_Spodnia, L2_Tunika, L3_Kolczuga, L4_Zbroja, **L5_Skrzydla**, L6_Pas, L7_Buty. Jeden atlas 1024 + normal 1024 +
  MR 512 (G szorstkość, B metal). Bez świecenia i bez kości ruchomych.
- **L5_Skrzydla: cała warstwa sztywna** (`rigid`), wszystkie wagi `UpperTorso`; wychodzi ok. 1 stud poza klatkę.
- Lampka, sznur i sakiewka (L6_Pas) mają wagi biodro + udo; jeśli wyjdą poza klatkę: `extract.box`.
- Głowa odkryta, fryzury widoczne w całości. Skrzydła stoją 0,14 studa od głowy powiększonej do 1,2 i nie sięgają dalej do tyłu
  niż y 0,36, więc nie wchodzą w broń na plecach. Bardzo szerokie fryzury (ponad 1,6 studa) dotkną piór.
- Szwy tuniki są striangulowane w GLB; nie łączyć trójkątów w czworokąty.

## Pióra
74 osobne pióra (18 lotek, 32 pokrywowe, 24 małe); złamane i związane: jedna lotka na lewym barku, dwie na prawym.

## Barwienia (`v3_maska.png`, 1024)
R = biała wełna (tunika, rękawy), G = ochrowy pas, czarne = bez zmian. Baza: #BFB49F i #9D7033. Lamówki i haft leżą w tych samych
polach, więc przyciemniają się razem z tkaniną.

## Rejestry
- `Data/Cosmetics`: `outfit_cleric_dawnguard` dostaje `{ bodyB = "straz_switu" }`, cena 1200 -> 600.
- `OUTFITS` w `tools/postac/roblox_b.py`: `glb`, `maps`, `layers` jak wyżej, `rigid = {L5_Skrzydla}`.
- Localization: bez nowych kluczy. Ikona `kosmetyki/outfit_cleric_dawnguard` do ponownego renderu.
- Neon / PointLight: brak.

## Uwaga o wariantach
v1a, v1b i v2 renderowano z wcześniejszych stanów skryptu; dziś `--variant v1a|v1b|v2` daje te same bryły skrzydeł z
poprawkami v3 (kolor złota, dół tuniki).

## v4 (szlif przy integracji R11, 2026-12-23; wariant domyślny, v3 odtwarza `--variant v3`)
- Naplecznik: łuski niżej i listwa z nitami nad pasem zamiast gładkiej dolnej części z wgnieceniami.
- Dół tuniki i pasy odsunięte od nóg, tylna frędzla krótsza i odchylona: 0 punktów w nogach w biegu (było 4). Łata #8F7F5E.
- Skrzydła bez zmian, w grze sztywna część na UpperTorso. Włosy: wszystkie. Maska: `v4_maska.png`. 11 480 trójkątów.
